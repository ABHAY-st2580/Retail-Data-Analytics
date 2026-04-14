"""
api_views.py  — Standalone REST-style JSON endpoints.
These are separate from the main views.py to keep concerns clean.

Available endpoints (registered in urls.py):
  GET /api/datasets/                → list user's datasets
  GET /api/datasets/<id>/summary/  → KPI summary for one dataset
  GET /api/datasets/<id>/chart/<type>/ → chart data by type
  GET /api/health/                  → health check
"""

import json
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from .models import Dataset, SalesRecord, MLPrediction
from . import ml_service
from .views import _queryset_to_df


@require_GET
def health_check(request):
    """Simple health-check for load balancers / uptime monitors."""
    return JsonResponse({'status': 'ok', 'service': 'SmartRetail Analytics'})


@login_required
@require_GET
def api_dataset_list(request):
    """Return a JSON list of the authenticated user's datasets."""
    datasets = Dataset.objects.filter(user=request.user).values(
        'id', 'name', 'status', 'row_count', 'column_count',
        'date_range_start', 'date_range_end', 'uploaded_at'
    )
    return JsonResponse({'datasets': list(datasets)})


@login_required
@require_GET
def api_dataset_summary(request, dataset_id):
    """Return KPIs + basic chart data for a single dataset."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user, status='ready')
    qs = SalesRecord.objects.filter(dataset=dataset)
    df = _queryset_to_df(qs)

    # Apply optional filters from query string
    filters = {
        'start_date': request.GET.get('start_date'),
        'end_date':   request.GET.get('end_date'),
        'region':     request.GET.get('region'),
        'category':   request.GET.get('category'),
    }
    df = ml_service.apply_filters(df, filters)

    return JsonResponse({
        'dataset': {'id': dataset.id, 'name': dataset.name},
        'metrics': ml_service.compute_key_metrics(df),
        'filters': filters,
    })


@login_required
@require_GET
def api_chart_data(request, dataset_id, chart_type):
    """
    Return chart-specific JSON data.
    chart_type: trend | top_products | categories | regions | quarterly
    """
    VALID_TYPES = {'trend', 'top_products', 'categories', 'regions', 'quarterly'}
    if chart_type not in VALID_TYPES:
        return JsonResponse({'error': f'Unknown chart type. Valid: {VALID_TYPES}'}, status=400)

    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user, status='ready')
    qs = SalesRecord.objects.filter(dataset=dataset)
    df = _queryset_to_df(qs)

    filters = {
        'start_date': request.GET.get('start_date'),
        'end_date':   request.GET.get('end_date'),
        'region':     request.GET.get('region'),
        'category':   request.GET.get('category'),
    }
    df = ml_service.apply_filters(df, filters)

    dispatch = {
        'trend':        lambda: ml_service.monthly_sales_trend(df),
        'top_products': lambda: ml_service.top_products(df, n=int(request.GET.get('n', 10))),
        'categories':   lambda: ml_service.category_distribution(df),
        'regions':      lambda: ml_service.region_breakdown(df),
        'quarterly':    lambda: ml_service.quarterly_performance(df),
    }
    data = dispatch[chart_type]()
    return JsonResponse({'chart_type': chart_type, 'data': data})


@login_required
@require_GET
def api_ml_forecast(request, dataset_id):
    """Return the stored ML forecast prediction for a dataset."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    pred    = get_object_or_404(MLPrediction, dataset=dataset, prediction_type='sales_forecast')
    return JsonResponse({
        'metrics':     pred.get_metrics(),
        'predictions': pred.get_predictions(),
        'insights':    pred.get_insights(),
    })


@login_required
@require_GET
def api_segmentation(request, dataset_id):
    """Return customer segmentation results."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    pred    = get_object_or_404(MLPrediction, dataset=dataset,
                                prediction_type='customer_segmentation')
    return JsonResponse(pred.get_predictions())


@login_required
@require_GET
def api_anomalies(request, dataset_id):
    """Return anomaly detection results."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    pred    = get_object_or_404(MLPrediction, dataset=dataset,
                                prediction_type='anomaly_detection')
    return JsonResponse(pred.get_predictions())
