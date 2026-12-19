from django import forms
from gamenet_info.models import Gamenet
from .models import GameNetMapProfile, GameNetMedia


class GamenetForm(forms.ModelForm):
    class Meta:
        model = Gamenet
        fields = ["name", "address", "phone", "time_open", "time_close", "week_day_from", "week_day_to", "bio", "extra_info", "cafe", "shop", "instagram"]
        widgets = {
            "time_open": forms.TimeInput(attrs={"type": "time"}),
            "time_close": forms.TimeInput(attrs={"type": "time"}),
            "address": forms.Textarea(attrs={"rows": 3}),
            "bio": forms.Textarea(attrs={"rows": 3}),
            "extra_info": forms.Textarea(attrs={"rows": 2}),
        }


class MapProfileForm(forms.ModelForm):
    class Meta:
        model = GameNetMapProfile
        fields = ["province", "city", "latitude", "longitude", "hourly_price", "emoji", "features", "is_published"]
        widgets = {
            "latitude": forms.NumberInput(attrs={"step": "0.000001"}),
            "longitude": forms.NumberInput(attrs={"step": "0.000001"}),
        }


class MediaForm(forms.ModelForm):
    class Meta:
        model = GameNetMedia
        fields = ["media_type", "title", "url", "is_cover", "sort_order"]
