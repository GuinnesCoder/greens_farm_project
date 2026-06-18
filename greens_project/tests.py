from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import CropType, GrowTray, HarvestLog
import datetime


class MicrogreensTestCase(TestCase):
    def setUp(self):
        # Создаем тестового фермера
        self.user = User.objects.create_user(username='farm_test', password='password123')

        # Создаем культуру (Редис)
        self.crop = CropType.objects.create(
            user=self.user,
            name="Редис Санго",
            seed_density_g_dm2=4.0,  # 4 грамма на дм²
            standard_growth_days=7,
            seed_cost_per_g=1.50
        )

        # Засеиваем лоток 20х10 см (площадь 200 см² = 2 дм²)
        self.tray = GrowTray.objects.create(
            user=self.user,
            crop=self.crop,
            name="Полка 1, Ряд А",
            width_cm=20.0,
            length_cm=10.0,
            planting_date=datetime.date.today(),
            is_active=True
        )

    def test_tray_calculations(self):
        """Проверка автоматического расчета площади и веса семян при высеве"""
        self.assertEqual(self.tray.area_dm2, 2.0)
        # 2 дм² * 4 г/дм² = 8 грамм семян
        self.assertEqual(self.tray.seed_weight_needed, 8.0)

    def test_harvest_calculations(self):
        """Проверка расчета коэффициента урожайности и себестоимости грамма зелени"""
        harvest = HarvestLog.objects.create(
            user=self.user,
            tray=self.tray,
            actual_harvest_date=datetime.date.today() + datetime.timedelta(days=7),
            actual_weight_g=80.0,  # Выросло 80г зелени из 8г семян
            status='success'
        )

        # Урожайность должна составить 80 / 8 = 10.0x
        self.assertEqual(harvest.yield_coefficient, 10.0)

        # Стоимость семян = 8г * 1.50 руб = 12 руб. Себестоимость грамма = 12 / 80 = 0.15 руб.
        self.assertEqual(float(harvest.cost_per_gram), 0.15)

        # Проверяем, закрылся ли лоток после сбора
        self.tray.refresh_from_db()
        self.assertFalse(self.tray.is_active)