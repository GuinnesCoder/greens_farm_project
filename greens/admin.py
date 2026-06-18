from django.contrib import admin
from .models import CropType, GrowTray, HarvestLog

admin.site.register(CropType)
admin.site.register(GrowTray)
admin.site.register(HarvestLog)