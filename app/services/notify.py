"""
Yangi buyurtma va xabarlar haqida operatorga (Telegram, email) va mijozga (email) xabar yuborish.

Har bir kanal ixtiyoriy: tegishli env o'zgaruvchilari bo'sh bo'lsa, shu kanal o'tkazib yuboriladi.
Bu funksiyalar javob qaytarilgandan keyin (BackgroundTasks) ishlaydi va hech qachon xato
ko'tarmaydi - xabarnoma yuborilmasa ham buyurtma bazada saqlanib qoladi.
"""
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

import requests

from app.core.config import settings
from app.models.booking import Booking
from app.models.contact import ContactMessage

logger = logging.getLogger("uvicorn.error")

TELEGRAM_MAX_LENGTH = 4096
TIMEOUT_SECONDS = 15


@dataclass(frozen=True)
class BookingNotice:
    """Buyurtmaning nusxasi: DB sessiyasi yopilgandan keyin ham ishlatish xavfsiz."""
    number: str
    tour_title: str
    tour_date: str
    adults: int
    children: int
    total: str
    full_name: str
    email: str
    phone: str
    notes: str | None
    promo: str | None
    ref_code: str | None
    lang: str


def _one_line(value: str) -> str:
    return " ".join(value.split())


def booking_notice(booking: Booking, tour_title: str, lang: str) -> BookingNotice:
    return BookingNotice(
        number=booking.booking_number,
        tour_title=_one_line(tour_title),
        tour_date=booking.tour_date.isoformat(),
        adults=booking.num_adults,
        children=booking.num_children,
        total=f"{booking.total_price} {booking.currency}",
        full_name=_one_line(booking.full_name),
        email=booking.email,
        phone=booking.phone,
        notes=booking.notes,
        promo=f"{booking.promo_code} (-{booking.discount_percent}%)" if booking.promo_code else None,
        ref_code=booking.ref_code,
        lang=lang,
    )


def _operator_text(n: BookingNotice) -> str:
    lines = [
        f"Yangi buyurtma: {n.number}",
        "",
        f"Tur: {n.tour_title}",
        f"Sana: {n.tour_date}",
        f"Odamlar: {n.adults} katta, {n.children} bola",
        f"Jami: {n.total}",
        "",
        f"Mijoz: {n.full_name}",
        f"Telefon: {n.phone}",
        f"Email: {n.email}",
        f"Sayt tili: {n.lang}",
    ]
    if n.promo:
        lines.append(f"Promo-kod: {n.promo}")
    if n.ref_code:
        lines.append(f"Hamkor havolasi: {n.ref_code}")
    if n.notes:
        lines += ["", f"Izoh: {n.notes}"]
    return "\n".join(lines)


_CUSTOMER_TEXT = {
    "en": (
        "Booking request {number} received",
        "Hello {name},\n\nThank you for your booking request. We will check availability and contact you "
        "to confirm it. No payment has been taken.\n\n"
        "Booking number: {number}\nTour: {tour}\nDate: {date}\nAdults: {adults}, children: {children}\n"
        "Total: {total}\n\nTo change anything, reply to this email or write to us on WhatsApp: {whatsapp}\n\n"
        "Discover Stans",
    ),
    "ru": (
        "Заявка на бронирование {number} получена",
        "Здравствуйте, {name}!\n\nСпасибо за заявку. Мы проверим наличие мест и свяжемся с вами, чтобы "
        "подтвердить бронирование. Оплата не списана.\n\n"
        "Номер заявки: {number}\nТур: {tour}\nДата: {date}\nУчастники: взрослых {adults}, детей {children}\n"
        "Итого: {total}\n\nЕсли нужно что-то изменить, ответьте на это письмо или напишите нам в WhatsApp: "
        "{whatsapp}\n\nDiscover Stans",
    ),
    "uz": (
        "{number} raqamli buyurtmangiz qabul qilindi",
        "Assalomu alaykum, {name}!\n\nBuyurtmangiz uchun rahmat. Bo'sh joylarni tekshirib, tasdiqlash uchun "
        "siz bilan bog'lanamiz. Hozircha to'lov olinmadi.\n\n"
        "Buyurtma raqami: {number}\nTur: {tour}\nSana: {date}\nOdamlar: {adults} katta, {children} bola\n"
        "Jami: {total}\n\nBiror narsani o'zgartirish uchun shu xatga javob bering yoki WhatsApp orqali yozing: "
        "{whatsapp}\n\nDiscover Stans",
    ),
    "de": (
        "Buchungsanfrage {number} erhalten",
        "Guten Tag {name},\n\nvielen Dank für Ihre Buchungsanfrage. Wir prüfen die Verfügbarkeit und melden uns "
        "zur Bestätigung bei Ihnen. Es wurde nichts abgebucht.\n\n"
        "Buchungsnummer: {number}\nTour: {tour}\nDatum: {date}\nReisende: {adults} Erwachsene, {children} Kinder\n"
        "Gesamt: {total}\n\nFür Änderungen antworten Sie auf diese E-Mail oder schreiben Sie uns auf WhatsApp: "
        "{whatsapp}\n\nDiscover Stans",
    ),
    "ja": (
        "ご予約リクエスト {number} を受け付けました",
        "{name} 様\n\nご予約リクエストをいただきありがとうございます。空き状況を確認のうえ、確定のご連絡を"
        "いたします。お支払いはまだ発生していません。\n\n"
        "予約番号: {number}\nツアー: {tour}\n日付: {date}\n人数: 大人 {adults} 名、子ども {children} 名\n"
        "合計: {total}\n\n変更をご希望の場合は、このメールに返信いただくか、WhatsApp までご連絡ください: "
        "{whatsapp}\n\nDiscover Stans",
    ),
}


def _customer_message(n: BookingNotice) -> tuple[str, str]:
    subject, body = _CUSTOMER_TEXT.get(n.lang, _CUSTOMER_TEXT["en"])
    values = dict(
        number=n.number, name=n.full_name, tour=n.tour_title, date=n.tour_date,
        adults=n.adults, children=n.children, total=n.total, whatsapp=settings.CONTACT_WHATSAPP,
    )
    return subject.format(**values), body.format(**values)


def _telegram_chat_ids() -> list[str]:
    """TELEGRAM_CHAT_ID'da bir nechta ID vergul bilan yozilishi mumkin: "6652293553,123456789"."""
    return [chat_id.strip() for chat_id in settings.TELEGRAM_CHAT_ID.split(",") if chat_id.strip()]


def _send_telegram(text: str) -> None:
    chat_ids = _telegram_chat_ids()
    if not (settings.TELEGRAM_BOT_TOKEN and chat_ids):
        logger.warning("Telegram xabarnomasi sozlanmagan (TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID)")
        return
    # Har bir qabul qiluvchiga alohida: bittasiga yuborilmasa ham qolganlariga boraveradi
    for chat_id in chat_ids:
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": text[:TELEGRAM_MAX_LENGTH],
                    "disable_web_page_preview": True,
                },
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            # Istisno matnida bot tokeni bor URL bo'ladi, shuning uchun faqat turini yozamiz.
            logger.error("Telegram xabari yuborilmadi (%s): %s", chat_id, type(exc).__name__)
            continue
        if not response.ok:
            logger.error(
                "Telegram xabari yuborilmadi (%s): HTTP %s %s", chat_id, response.status_code, response.text[:200]
            )


def _send_email(to: str, subject: str, body: str, reply_to: str | None = None) -> None:
    if not (settings.SMTP_USER and settings.SMTP_PASSWORD):
        logger.warning("Email xabarnomasi sozlanmagan (SMTP_USER, SMTP_PASSWORD)")
        return
    try:
        message = EmailMessage()
        message["Subject"] = subject
        sender = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
        message["From"] = formataddr((settings.SMTP_FROM_NAME, sender))
        message["To"] = to
        message["Date"] = formatdate()
        message["Message-ID"] = make_msgid(domain=sender.rpartition("@")[2])
        if reply_to:
            message["Reply-To"] = reply_to
        message.set_content(body)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=TIMEOUT_SECONDS) as smtp:
            smtp.starttls()
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        logger.error("Email yuborilmadi: %s", type(exc).__name__)


def notify_new_booking(notice: BookingNotice) -> None:
    text = _operator_text(notice)
    _send_telegram(text)
    operator_email = settings.BOOKING_NOTIFY_EMAIL or settings.CONTACT_EMAIL
    _send_email(operator_email, f"Yangi buyurtma: {notice.number}", text, reply_to=notice.email)
    _send_email(notice.email, *_customer_message(notice), reply_to=settings.CONTACT_EMAIL)


def contact_text(message: ContactMessage) -> str:
    return (
        f"Saytdan yangi xabar ({message.source})\n\n"
        f"Ism: {message.name}\nEmail: {message.email}\n\n{message.message}"
    )


def notify_contact_message(text: str) -> None:
    _send_telegram(text)
