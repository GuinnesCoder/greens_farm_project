from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('register/', views.register, name='register'),

    path('crops/', views.crop_list, name='crop_list'),
    path('crops/create/', views.crop_create, name='crop_create'),

    path('trays/', views.tray_list, name='tray_list'),
    path('trays/create/', views.tray_create, name='tray_create'),

    path('harvests/', views.harvest_list, name='harvest_list'),
    path('harvests/create/', views.harvest_create, name='harvest_create'),

    path('analytics/', views.analytics, name='analytics'),
]