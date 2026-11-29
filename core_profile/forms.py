from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Profile, SettingForNotice
from core.utils.validators import AvatarFileValidator, MAX_AVATAR_SIZE


class UploadAvatarForm(forms.ModelForm):
    avatar = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'input-control'}),
        validators=[AvatarFileValidator(max_size=MAX_AVATAR_SIZE)],
        help_text=_('Макс. розмір: 1 МБ. Дозволені формати: PNG, JPG, GIF, WebP, BMP, SVG, ICO.'),
    )
    class Meta:
        model = Profile
        fields = ['avatar']
        labels = {'avatar': _('Завантажити аватар')}

class ChangeSettingsForm(forms.ModelForm):
    receive_subscription_notifications = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )
    receive_friend_request_notifications = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )
    receive_administration_notifications = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )
    receive_other_notifications = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )
    class Meta:
        model = SettingForNotice
        fields = ['receive_subscription_notifications', 
                'receive_friend_request_notifications', 
                'receive_administration_notifications',
                'receive_other_notifications']

        labels = {
            'receive_subscription_notifications': _('Отримувати сповіщення про підписки'),
            'receive_friend_request_notifications': _('Отримувати сповіщення про запити на дружбу'),
            'receive_administration_notifications': _('Отримувати сповіщення про адміністрування'),
            'receive_other_notifications': _('Отримувати інші сповіщення'),
        }