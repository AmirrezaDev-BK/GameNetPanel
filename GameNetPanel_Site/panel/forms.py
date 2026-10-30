from django import forms

from .models import DeviceCategory, Device, CafeProduct


class DeviceCategoryForm(forms.ModelForm):
    class Meta:
        model = DeviceCategory
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'مثلاً VIP، معمولی',
                'class': 'form-input',
            }),
        }


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = ['name', 'category', 'hourly_price', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'مثلاً PC-01',
                'class': 'form-input',
            }),
            'hourly_price': forms.NumberInput(attrs={
                'placeholder': 'قیمت هر ساعت (تومان)',
                'min': 0,
                'class': 'form-input',
            }),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class CafeProductForm(forms.ModelForm):
    class Meta:
        model = CafeProduct
        fields = ['name', 'price', 'stock']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'مثلاً نوشابه',
                'class': 'form-input',
            }),
            'price': forms.NumberInput(attrs={
                'placeholder': 'قیمت (تومان)',
                'min': 0,
                'class': 'form-input',
            }),
            'stock': forms.NumberInput(attrs={
                'placeholder': 'موجودی',
                'min': 0,
                'class': 'form-input',
            }),
        }


