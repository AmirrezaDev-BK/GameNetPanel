from django.core.management.base import BaseCommand
from mapgame.models import GameNetFeature

FEATURES = [
    ("ps5", "پلی‌استیشن ۵", "🎮", 1), ("ps4", "پلی‌استیشن ۴", "🕹️", 2),
    ("xbox", "ایکس‌باکس", "🎯", 3), ("pc", "کامپیوتر", "💻", 4),
    ("vr", "واقعیت مجازی", "🥽", 5), ("fifa", "فیفا", "⚽", 6),
    ("net", "شبکه داخلی", "🌐", 7), ("cafe", "کافی‌شاپ", "☕", 8),
]
class Command(BaseCommand):
    help = "ساخت امکانات پایه‌ای مطابق فیلترهای طراحی MapGame"
    def handle(self, *args, **options):
        for slug, label, emoji, order in FEATURES:
            GameNetFeature.objects.update_or_create(slug=slug, defaults={
                "label": label, "emoji": emoji, "sort_order": order, "is_active": True})
        self.stdout.write(self.style.SUCCESS("امکانات پایه MapGame ایجاد/به‌روزرسانی شدند."))
