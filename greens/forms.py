from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CropType, GrowTray, HarvestLog

class BootstrapStyleMixin:
    """Миксин для автоматической эко-стилизации полей формы"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'form-check-input'})
            elif isinstance(field.widget, forms.DateInput) or 'date' in field_name:
                field.widget = forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
            else:
                field.widget.attrs.update({'class': 'form-control'})

class CropTypeForm(BootstrapStyleMixin, forms.ModelForm):
    class Meta:
        model = CropType
        fields = ['name', 'seed_density_g_dm2', 'standard_growth_days', 'seed_cost_per_g']

class GrowTrayForm(BootstrapStyleMixin, forms.ModelForm):
    class Meta:
        model = GrowTray
        fields = ['crop', 'name', 'width_cm', 'length_cm', 'planting_date', 'is_active']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['crop'].queryset = CropType.objects.filter(user=user)

class HarvestLogForm(BootstrapStyleMixin, forms.ModelForm):
    class Meta:
        model = HarvestLog
        fields = ['tray', 'actual_harvest_date', 'actual_weight_g', 'status']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['tray'].queryset = GrowTray.objects.filter(user=user, is_active=True)

class UserRegisterForm(BootstrapStyleMixin, UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    class Meta(UserCreationForm.Meta):
        fields = UserCreationForm.Meta.fields + ('email',)