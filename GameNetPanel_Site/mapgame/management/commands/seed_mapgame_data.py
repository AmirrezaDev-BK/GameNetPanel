from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from gamenet_info.models import Gamenet
from mapgame.models import GameNetFeature, GameNetMapProfile


# داده‌های ساختگی برای تست MapGame در یزد.
# چون GameNetMapProfile به Gamenet وابسته است، این دستور در صورت نیاز
# رکوردهای والد Gamenet و حساب‌های آزمایشی لازم را نیز ایجاد می‌کند.
# کاربران آزمایشی رمز ورود قابل استفاده ندارند.
DATA = [
    ("پیکسل گیم", "31.897400", "54.356900", 80000, "4.8", 86, ["ps5", "ps4", "pc", "net", "cafe"]),
    ("نکسوس گیم", "31.900200", "54.362100", 100000, "4.9", 112, ["ps5", "xbox", "pc", "vr", "net"]),
    ("مستر گیم", "31.894100", "54.348200", 60000, "4.2", 31, ["ps4", "pc", "net"]),
    ("گیم‌لند", "31.905000", "54.354000", 70000, "4.5", 54, ["ps5", "ps4", "pc", "cafe"]),
    ("آرنا گیم", "31.887200", "54.367000", 120000, "4.7", 93, ["ps5", "xbox", "vr", "net", "cafe"]),
    ("پرو گیمر", "31.910100", "54.342500", 90000, "4.6", 67, ["ps5", "pc", "fifa", "net"]),
    ("گیم‌زون", "31.881500", "54.351000", 50000, "3.9", 18, ["ps4", "pc"]),
    ("پلی‌استیشن سنتر", "31.899000", "54.338000", 75000, "4.3", 42, ["ps5", "ps4", "fifa", "net"]),
    ("ردلاین گیم", "31.916000", "54.361000", 110000, "4.8", 105, ["ps5", "xbox", "pc", "vr"]),
    ("دارک گیم", "31.892000", "54.374000", 85000, "4.4", 49, ["ps5", "ps4", "pc", "net"]),
    ("استار گیم", "31.906000", "54.375000", 65000, "4.1", 25, ["ps4", "pc", "cafe"]),
    ("گیم‌استیشن", "31.884000", "54.340000", 95000, "4.6", 72, ["ps5", "ps4", "fifa", "net"]),
    ("بتل گیم", "31.921000", "54.350000", 100000, "4.7", 81, ["ps5", "pc", "xbox", "net"]),
    ("فینیکس گیم", "31.878000", "54.365000", 130000, "4.9", 119, ["ps5", "xbox", "vr", "pc", "cafe"]),
    ("الیت گیم", "31.902000", "54.330000", 80000, "4.3", 37, ["ps5", "ps4", "pc"]),
    ("گیم‌پلاس", "31.913000", "54.380000", 55000, "4.0", 21, ["ps4", "pc", "net"]),
    ("اولترا گیم", "31.889000", "54.328000", 115000, "4.8", 97, ["ps5", "xbox", "vr", "net"]),
    ("پاور گیم", "31.925000", "54.370000", 70000, "4.2", 33, ["ps4", "pc", "cafe"]),
    ("امپراتور گیم", "31.873000", "54.345000", 90000, "4.5", 58, ["ps5", "ps4", "pc", "net"]),
    ("تاپ گیم", "31.908000", "54.390000", 60000, "4.1", 29, ["ps4", "pc", "fifa"]),
]

FEATURES = [
    ("ps5", "پلی‌استیشن ۵", "🎮"),
    ("ps4", "پلی‌استیشن ۴", "🎮"),
    ("xbox", "ایکس‌باکس", "🎮"),
    ("pc", "کامپیوتر", "🖥️"),
    ("vr", "واقعیت مجازی", "🥽"),
    ("fifa", "فوتبال", "⚽"),
    ("net", "اینترنت", "🌐"),
    ("cafe", "کافه", "☕"),
]


class Command(BaseCommand):
    help = "ساخت ۲۰ گیم‌نت و پروفایل آزمایشی MapGame در یزد"

    def _get_or_create_demo_user(self, index):
        # نام کاربری ثابت باعث می‌شود اجرای مجدد دستور کاربر تکراری نسازد.
        base_username = f"mapgame_demo_{index:02d}"
        username = base_username
        suffix = 1

        while True:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.test"},
            )
            if not hasattr(user, "gamenet"):
                if created:
                    user.set_unusable_password()
                    user.save(update_fields=["password"])
                return user
            # اگر کاربر قبلاً به گیم‌نت دیگری وصل شده، کاربر آزمایشی دیگری انتخاب کن.
            suffix += 1
            username = f"{base_username}_{suffix}"

    @transaction.atomic
    def handle(self, *args, **options):
        feature_map = {}
        for order, (slug, label, emoji) in enumerate(FEATURES, start=1):
            feature, _ = GameNetFeature.objects.update_or_create(
                slug=slug,
                defaults={
                    "label": label,
                    "emoji": emoji,
                    "is_active": True,
                    "sort_order": order,
                },
            )
            feature_map[slug] = feature

        created_gamenets = 0
        created_profiles = 0
        updated_profiles = 0

        for index, row in enumerate(DATA, start=1):
            name, lat, lng, price, rating, rating_count, feature_slugs = row

            gamenet = Gamenet.objects.filter(name=name).first()
            if gamenet is None:
                user = self._get_or_create_demo_user(index)
                gamenet = Gamenet.objects.create(
                    user=user,
                    name=name,
                    address=f"آدرس آزمایشی {name}، شهر یزد",
                    time_open="09:00",
                    time_close="23:00",
                    phone=f"0900000{index:04d}",
                    extra_info="داده آزمایشی مخصوص بررسی نقشه MapGame",
                    bio="این گیم‌نت صرفاً برای تست پروژه ثبت شده است.",
                    cafe=("cafe" in feature_slugs),
                    shop=False,
                )
                created_gamenets += 1

            profile, was_created = GameNetMapProfile.objects.update_or_create(
                gamenet=gamenet,
                defaults={
                    "province": "یزد",
                    "city": "یزد",
                    "latitude": Decimal(lat),
                    "longitude": Decimal(lng),
                    "hourly_price": price,
                    "rating": Decimal(rating),
                    "rating_count": rating_count,
                    "emoji": "🎮",
                    "is_published": True,
                },
            )
            profile.features.set([feature_map[slug] for slug in feature_slugs])

            if was_created:
                created_profiles += 1
            else:
                updated_profiles += 1

        self.stdout.write(self.style.SUCCESS(
            f"اتمام ورود داده‌ها: {created_gamenets} گیم‌نت آزمایشی ساخته شد؛ "
            f"{created_profiles} پروفایل MapGame ساخته شد؛ "
            f"{updated_profiles} پروفایل به‌روزرسانی شد."
        ))
        self.stdout.write(self.style.WARNING(
            "توجه: این داده‌ها ساختگی‌اند. برای تست استفاده شوند، نه اطلاعات واقعی کسب‌وکارها."
        ))
