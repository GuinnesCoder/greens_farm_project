import pandas as pd
import plotly.express as px
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from .models import CropType, GrowTray, HarvestLog
from .forms import CropTypeForm, GrowTrayForm, HarvestLogForm, UserRegisterForm


def index(request):
    return render(request, 'index.html')


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Регистрация прошла успешно. Войдите в систему под своим именем.')
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'registration/register.html', {'form': form})


# --- Управление Культурами ---
@login_required
def crop_list(request):
    crops = CropType.objects.filter(user=request.user)
    return render(request, 'crop_list.html', {'crops': crops})


@login_required
def crop_create(request):
    if request.method == 'POST':
        form = CropTypeForm(request.POST)
        if form.is_valid():
            crop = form.save(commit=False)
            crop.user = request.user
            crop.save()
            messages.success(request, f'Культура {crop.name} успешно добавлена.')
            return redirect('crop_list')
    else:
        form = CropTypeForm()
    return render(request, 'crop_form.html', {'form': form, 'title': 'Добавить культуру'})


# --- Управление Лотками ---
@login_required
def tray_list(request):
    trays = GrowTray.objects.filter(user=request.user)
    return render(request, 'tray_list.html', {'trays': trays})


@login_required
def tray_create(request):
    if request.method == 'POST':
        form = GrowTrayForm(request.POST, user=request.user)
        if form.is_valid():
            tray = form.save(commit=False)
            tray.user = request.user
            tray.save()
            messages.success(request, f'Посадка на лотке {tray.name} успешно зафиксирована.')
            return redirect('tray_list')
    else:
        form = GrowTrayForm(user=request.user)
    return render(request, 'crop_form.html', {'form': form, 'title': 'Засеять новый лоток'})


# --- Сбор урожая ---
@login_required
def harvest_list(request):
    harvests = HarvestLog.objects.filter(user=request.user).order_by('-actual_harvest_date')
    return render(request, 'harvest_list.html', {'harvests': harvests})


@login_required
def harvest_create(request):
    if request.method == 'POST':
        form = HarvestLogForm(request.POST, user=request.user)
        if form.is_valid():
            harvest = form.save(commit=False)
            harvest.user = request.user
            harvest.save()
            messages.success(request, f'Урожай с лотка {harvest.tray.name} срезан.')
            return redirect('harvest_list')
    else:
        form = HarvestLogForm(user=request.user)
    return render(request, 'harvest_form.html', {'form': form})


# --- Аналитический модуль (Pandas + Plotly) ---
@login_required
def analytics(request):
    harvest_queryset = HarvestLog.objects.filter(user=request.user).values(
        'tray__crop__name', 'actual_weight_g', 'yield_coefficient', 'status'
    )

    active_trays = GrowTray.objects.filter(user=request.user, is_active=True).count()

    if not harvest_queryset.exists():
        return render(request, 'analytics.html', {'no_data': True, 'active_trays': active_trays})

    df = pd.DataFrame(list(harvest_queryset))

    # Расчет общих финансовых и биологических показателей
    total_greens_g = df['actual_weight_g'].sum()
    avg_yield = df[df['status'] == 'success']['yield_coefficient'].mean() if len(
        df[df['status'] == 'success']) > 0 else 0
    success_rate = (df[df['status'] == 'success'].shape[0] / df.shape[0]) * 100

    # Группировка для интерактивного столбчатого графика
    df_grouped = df[df['status'] == 'success'].groupby('tray__crop__name', as_index=False)['actual_weight_g'].sum()

    # Отрисовка графика
    fig = px.bar(
        df_grouped,
        x='tray__crop__name',
        y='actual_weight_g',
        title='Срезанный урожай по культурам (успешные сборы)',
        labels={'tray__crop__name': 'Культура', 'actual_weight_g': 'Вес зелени (грамм)'},
        color='actual_weight_g',
        color_continuous_scale='Greens'  # Приятный зеленый эко-градиент
    )
    fig.update_layout(
        margin=dict(t=50, b=20, l=20, r=20),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)'
    )
    chart_div = fig.to_html(full_html=False)

    context = {
        'total_greens_g': round(total_greens_g, 1),
        'avg_yield': round(avg_yield, 2),
        'success_rate': round(success_rate, 1),
        'active_trays': active_trays,
        'chart_div': chart_div,
    }

    return render(request, 'analytics.html', context)