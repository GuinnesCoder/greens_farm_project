import decimal
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class CropType(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='crops')
    name = models.CharField(max_length=100, verbose_name="Культура (напр. Горох, Редис)")
    seed_density_g_dm2 = models.FloatField(default=3.0, verbose_name="Плотность высева (г/дм²)")
    standard_growth_days = models.PositiveIntegerField(default=10, verbose_name="Срок созревания (дней)")
    seed_cost_per_g = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Стоимость семян за 1г (руб)")

    def __str__(self):
        return f"{self.name} ({self.seed_density_g_dm2} г/дм²)"


class GrowTray(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trays')
    crop = models.ForeignKey(CropType, on_delete=models.CASCADE, related_name='trays', verbose_name="Культура")
    name = models.CharField(max_length=100, verbose_name="Номер/Имя лотка")
    width_cm = models.FloatField(verbose_name="Ширина лотка (см)")
    length_cm = models.FloatField(verbose_name="Длина лотка (см)")
    planting_date = models.DateField(verbose_name="Дата посадки")
    is_active = models.BooleanField(default=True, verbose_name="В процессе роста")

    area_dm2 = models.FloatField(blank=True, null=True, verbose_name="Площадь лотка (дм²)")
    seed_weight_needed = models.FloatField(blank=True, null=True, verbose_name="Необходимо семян (грамм)")

    def calculate_tray_data(self):
        # Расчет площади: (Длина * Ширина) / 100
        self.area_dm2 = (self.width_cm * self.length_cm) / 100.0
        # Необходимый вес семян
        self.seed_weight_needed = self.area_dm2 * self.crop.seed_density_g_dm2

    def save(self, *args, **kwargs):
        self.calculate_tray_data()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Лоток: {self.name} | {self.crop.name} ({self.planting_date})"


class HarvestLog(models.Model):
    STATUS_CHOICES = [
        ('success', 'Успешный сбор'),
        ('mold', 'Брак (плесень/увядание)'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='harvests')
    tray = models.OneToOneField(GrowTray, on_delete=models.CASCADE, related_name='harvest', verbose_name="Лоток")
    actual_harvest_date = models.DateField(verbose_name="Дата сбора")
    actual_weight_g = models.FloatField(verbose_name="Вес готовой зелени (грамм)")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='success', verbose_name="Статус урожая")

    yield_coefficient = models.FloatField(blank=True, null=True, verbose_name="Коэффициент урожайности")
    cost_per_gram = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True,
                                        verbose_name="Себестоимость 1г зелени")

    def calculate_harvest_data(self):
        if self.status == 'success' and self.actual_weight_g > 0:
            self.yield_coefficient = self.actual_weight_g / self.tray.seed_weight_needed

            # Избегаем смешивания типов float и Decimal при расчетах
            total_seed_cost = decimal.Decimal(self.tray.seed_weight_needed) * self.tray.crop.seed_cost_per_g
            self.cost_per_gram = total_seed_cost / decimal.Decimal(self.actual_weight_g)
        else:
            self.yield_coefficient = 0.0
            self.cost_per_gram = 0.0

    def save(self, *args, **kwargs):
        self.calculate_harvest_data()
        super().save(*args, **kwargs)

        # Перевод лотка в архивный статус (неактивен) после фиксации среза
        if self.tray.is_active:
            self.tray.is_active = False
            self.tray.save()