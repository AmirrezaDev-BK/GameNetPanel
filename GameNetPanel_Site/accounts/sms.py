from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string

def send_sms(phone: str, message: str):
    """اتصال درگاه پیامک از طریق تابعی که در settings معرفی می‌کنید."""
    sender_path = getattr(settings, "ACCOUNTS_SMS_SENDER", None)
    if not sender_path:
        raise ImproperlyConfigured(
            "برای ارسال پیامک، مقدار ACCOUNTS_SMS_SENDER را در settings.py تنظیم کنید."
        )
    sender = import_string(sender_path)
    return sender(phone, message)
