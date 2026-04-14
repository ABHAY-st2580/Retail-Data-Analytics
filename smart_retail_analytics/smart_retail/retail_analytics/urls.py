"""URL routing for retail_analytics app."""

from django.urls import path
from django.views.generic import RedirectView
from . import views
from . import api_views

urlpatterns = [
    # Root redirect
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),

    # ── Auth ──
    path('login/',  views.login_view,  name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ── Dashboard ──
    path('dashboard/', views.dashboard, name='dashboard'),

    # ── Dataset management ──
    path('upload/',                           views.upload_dataset, name='upload'),
    path('datasets/',                         views.dataset_list,   name='datasets'),
    path('datasets/<int:dataset_id>/delete/', views.delete_dataset, name='delete_dataset'),

    # ── Core JSON APIs (dashboard) ──
    path('api/dashboard/',           views.api_dashboard_data, name='api_dashboard'),
    path('api/ml/<int:dataset_id>/', views.api_ml_results,     name='api_ml'),

    # ── Extended REST API endpoints ──
    path('api/health/',                                         api_views.health_check,        name='api_health'),
    path('api/datasets/',                                       api_views.api_dataset_list,    name='api_dataset_list'),
    path('api/datasets/<int:dataset_id>/summary/',              api_views.api_dataset_summary, name='api_dataset_summary'),
    path('api/datasets/<int:dataset_id>/chart/<str:chart_type>/', api_views.api_chart_data,   name='api_chart_data'),
    path('api/datasets/<int:dataset_id>/forecast/',             api_views.api_ml_forecast,    name='api_ml_forecast'),
    path('api/datasets/<int:dataset_id>/segmentation/',         api_views.api_segmentation,   name='api_segmentation'),
    path('api/datasets/<int:dataset_id>/anomalies/',            api_views.api_anomalies,      name='api_anomalies'),

    # ── Exports ──
    path('export/<int:dataset_id>/csv/', views.export_csv, name='export_csv'),
    path('export/<int:dataset_id>/pdf/', views.export_pdf, name='export_pdf'),
]
