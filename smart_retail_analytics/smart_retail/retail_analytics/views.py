"""
Views for Smart Retail Analytics Dashboard.

Endpoints:
  /                   → redirect to dashboard or login
  /login/             → user login
  /logout/            → user logout
  /dashboard/         → main dashboard
  /upload/            → dataset upload
  /datasets/          → list all datasets
  /datasets/<id>/del  → delete a dataset
  /api/dashboard/     → JSON data for current dataset
  /api/ml/<id>/       → JSON ML results
  /export/<id>/csv/   → download CSV report
  /export/<id>/pdf/   → download PDF report
"""

import io
import csv
import json
import os

import pandas as pd
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from .forms import DatasetUploadForm, DashboardFilterForm, CustomLoginForm
from .models import Dataset, SalesRecord, MLPrediction, CustomerSegment, Report
from . import ml_service


# ─────────────────────────────────────────────
# AUTH VIEWS
# ─────────────────────────────────────────────

def login_view(request):
    """User login with custom styled form."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    form = CustomLoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        messages.success(request, f"Welcome back, {form.get_user().first_name or form.get_user().username}!")
        return redirect(request.GET.get('next', 'dashboard'))
    
    return render(request, 'retail_analytics/login.html', {'form': form})


def logout_view(request):
    """Log out and redirect to login."""
    logout(request)
    messages.info(request, "You've been logged out.")
    return redirect('login')


# ─────────────────────────────────────────────
# DATASET MANAGEMENT
# ─────────────────────────────────────────────

@login_required
def upload_dataset(request):
    """Handle single or multiple CSV file uploads and preprocessing."""
    form = DatasetUploadForm()
    
    if request.method == 'POST':
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.user   = request.user
            dataset.status = 'processing'
            dataset.save()
            
            try:
                _process_dataset(dataset)
                messages.success(request, f"✅ '{dataset.name}' processed successfully!")
                return redirect('dashboard')
            except Exception as e:
                dataset.status = 'error'
                dataset.notes  = str(e)
                dataset.save()
                messages.error(request, f"Error processing dataset: {e}")
    
    # Show existing datasets for this user
    datasets = Dataset.objects.filter(user=request.user)
    return render(request, 'retail_analytics/upload.html', {
        'form': form,
        'datasets': datasets,
    })


def _process_dataset(dataset: Dataset):
    """Parse CSV, run ML pipeline, save records to DB."""
    filepath = dataset.file.path
    df = ml_service.preprocess_dataset(filepath)
    
    # Bulk-insert sales records
    records = []
    for _, row in df.iterrows():
        records.append(SalesRecord(
            dataset       = dataset,
            order_id      = str(row.get('order_id', '')),
            order_date    = row['order_date'].date(),
            ship_date     = row['ship_date'].date() if pd.notna(row.get('ship_date')) else None,
            customer_id   = str(row.get('customer_id', '')),
            customer_name = str(row.get('customer_name', '')),
            segment       = str(row.get('segment', '')),
            region        = str(row.get('region', '')),
            city          = str(row.get('city', '')),
            state         = str(row.get('state', '')),
            country       = str(row.get('country', '')),
            product_id    = str(row.get('product_id', '')),
            category      = str(row.get('category', '')),
            sub_category  = str(row.get('sub_category', '')),
            product_name  = str(row.get('product_name', '')),
            sales         = float(row.get('sales', 0)),
            quantity      = int(row.get('quantity', 0)),
            discount      = float(row.get('discount', 0)),
            profit        = float(row.get('profit', 0)),
            month         = int(row['month']),
            year          = int(row['year']),
            quarter       = int(row['quarter']),
            revenue       = float(row.get('revenue', 0)),
        ))
    
    SalesRecord.objects.bulk_create(records, batch_size=500)
    
    # Run ML predictions and save
    _run_and_save_ml(dataset, df)
    
    # Update dataset metadata
    dataset.status          = 'ready'
    dataset.row_count       = len(df)
    dataset.column_count    = len(df.columns)
    dataset.date_range_start = df['order_date'].min().date()
    dataset.date_range_end   = df['order_date'].max().date()
    dataset.save()


def _run_and_save_ml(dataset: Dataset, df: pd.DataFrame):
    """Run all ML models and persist results."""
    # Sales forecast
    forecast = ml_service.train_sales_forecast(df)
    if 'error' not in forecast:
        MLPrediction.objects.update_or_create(
            dataset=dataset, prediction_type='sales_forecast',
            defaults={
                'metrics': json.dumps({'r2': forecast['r2_score'], 'mae': forecast['mae']}),
                'predictions_data': json.dumps(forecast),
            }
        )
    
    # Customer segmentation
    seg_result = ml_service.customer_segmentation(df)
    if 'error' not in seg_result:
        MLPrediction.objects.update_or_create(
            dataset=dataset, prediction_type='customer_segmentation',
            defaults={'predictions_data': json.dumps(seg_result)}
        )
        # Save individual customer segments
        CustomerSegment.objects.filter(dataset=dataset).delete()
        seg_records = []
        for c in seg_result['customer_data'][:5000]:  # cap at 5k
            seg_records.append(CustomerSegment(
                dataset       = dataset,
                customer_id   = str(c['customer_id']),
                segment_label = int(c['segment_label']),
                segment_name  = str(c['segment_name']),
                total_spend   = float(c['monetary']),
                order_count   = int(c['frequency']),
                recency_days  = int(c['recency']),
            ))
        CustomerSegment.objects.bulk_create(seg_records, batch_size=500)
    
    # Anomaly detection
    anomaly_result = ml_service.detect_anomalies(df)
    MLPrediction.objects.update_or_create(
        dataset=dataset, prediction_type='anomaly_detection',
        defaults={'predictions_data': json.dumps(anomaly_result)}
    )
    
    # Auto insights
    insights = ml_service.generate_insights(df)
    for pred in MLPrediction.objects.filter(dataset=dataset):
        pred.insights = json.dumps(insights)
        pred.save()


@login_required
def dataset_list(request):
    """List all datasets uploaded by the current user."""
    datasets = Dataset.objects.filter(user=request.user)
    return render(request, 'retail_analytics/datasets.html', {'datasets': datasets})


@login_required
def delete_dataset(request, dataset_id):
    """Delete a dataset and all related records."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    name = dataset.name
    dataset.delete()
    messages.success(request, f"Dataset '{name}' deleted.")
    return redirect('datasets')


# ─────────────────────────────────────────────
# MAIN DASHBOARD VIEW
# ─────────────────────────────────────────────

@login_required
def dashboard(request):
    """
    Main dashboard: load active dataset, apply filters,
    build chart data, fetch ML predictions, render template.
    """
    datasets = Dataset.objects.filter(user=request.user, status='ready')
    
    # Pick active dataset (from query param, or most recent)
    dataset_id = request.GET.get('dataset_id')
    active_dataset = None
    if dataset_id:
        active_dataset = datasets.filter(id=dataset_id).first()
    if not active_dataset and datasets.exists():
        active_dataset = datasets.first()
    
    if not active_dataset:
        return render(request, 'retail_analytics/dashboard.html', {
            'no_data': True,
            'datasets': datasets,
        })
    
    # Build filter form with available choices
    qs = SalesRecord.objects.filter(dataset=active_dataset)
    regions    = list(qs.values_list('region', flat=True).distinct())
    categories = list(qs.values_list('category', flat=True).distinct())
    
    filter_form = DashboardFilterForm(
        request.GET or None,
        regions=regions,
        categories=categories,
    )
    
    # Collect filter values
    filters = {}
    if filter_form.is_valid():
        filters = filter_form.cleaned_data
    
    # Convert QS to DataFrame for fast aggregation
    df = _queryset_to_df(qs)
    df = ml_service.apply_filters(df, filters)
    
    if df.empty:
        messages.warning(request, "No data matches the selected filters.")
    
    # Compute chart data
    metrics          = ml_service.compute_key_metrics(df) if not df.empty else {}
    trend_data       = ml_service.monthly_sales_trend(df)  if not df.empty else {}
    top_prods        = ml_service.top_products(df)          if not df.empty else {}
    cat_dist         = ml_service.category_distribution(df) if not df.empty else {}
    region_data      = ml_service.region_breakdown(df)      if not df.empty else {}
    quarterly_data   = ml_service.quarterly_performance(df) if not df.empty else {}
    
    # Fetch ML predictions
    forecast_pred    = MLPrediction.objects.filter(dataset=active_dataset,
                            prediction_type='sales_forecast').first()
    seg_pred         = MLPrediction.objects.filter(dataset=active_dataset,
                            prediction_type='customer_segmentation').first()
    anomaly_pred     = MLPrediction.objects.filter(dataset=active_dataset,
                            prediction_type='anomaly_detection').first()
    
    forecast_data    = forecast_pred.get_predictions()  if forecast_pred else {}
    seg_data         = seg_pred.get_predictions()       if seg_pred else {}
    anomaly_data     = anomaly_pred.get_predictions()   if anomaly_pred else {}
    
    insights = []
    if forecast_pred:
        insights = forecast_pred.get_insights()
    
    # Segment distribution for doughnut chart
    seg_summary = CustomerSegment.objects.filter(dataset=active_dataset) \
                    .values('segment_name') \
                    .annotate(
                        count=__import__('django.db.models', fromlist=['Count']).Count('id')
                    ) if seg_pred else []
    
    from django.db.models import Count
    seg_summary = (CustomerSegment.objects
                   .filter(dataset=active_dataset)
                   .values('segment_name')
                   .annotate(count=Count('id')))

    context = {
        'datasets':        datasets,
        'active_dataset':  active_dataset,
        'filter_form':     filter_form,
        'metrics':         metrics,
        'trend_json':      json.dumps(trend_data),
        'top_prods_json':  json.dumps(top_prods),
        'cat_dist_json':   json.dumps(cat_dist),
        'region_json':     json.dumps(region_data),
        'quarterly_json':  json.dumps(quarterly_data),
        'forecast_json':   json.dumps(forecast_data),
        'seg_json':        json.dumps(seg_data),
        'anomaly_json':    json.dumps(anomaly_data),
        'seg_summary':     list(seg_summary),
        'insights':        insights,
        'forecast_metrics': forecast_pred.get_metrics() if forecast_pred else {},
    }
    return render(request, 'retail_analytics/dashboard.html', context)


def _queryset_to_df(qs) -> pd.DataFrame:
    """Convert SalesRecord queryset to pandas DataFrame efficiently."""
    fields = ['order_id', 'order_date', 'customer_id', 'customer_name',
              'product_name', 'category', 'sub_category', 'region',
              'city', 'state', 'segment', 'sales', 'quantity',
              'discount', 'profit', 'month', 'year', 'quarter', 'revenue']
    data = list(qs.values(*fields))
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    df['order_date'] = pd.to_datetime(df['order_date'])
    return df


# ─────────────────────────────────────────────
# API ENDPOINTS
# ─────────────────────────────────────────────

@login_required
def api_dashboard_data(request):
    """
    JSON API endpoint — returns all chart data for the active dataset.
    Supports same filters as the dashboard view.
    Useful for real-time AJAX refresh.
    """
    dataset_id = request.GET.get('dataset_id')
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
    
    payload = {
        'metrics':   ml_service.compute_key_metrics(df),
        'trend':     ml_service.monthly_sales_trend(df),
        'top_prods': ml_service.top_products(df),
        'cat_dist':  ml_service.category_distribution(df),
        'region':    ml_service.region_breakdown(df),
    }
    return JsonResponse(payload)


@login_required
def api_ml_results(request, dataset_id):
    """JSON API endpoint returning ML predictions for a dataset."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    preds   = MLPrediction.objects.filter(dataset=dataset)
    
    result = {}
    for p in preds:
        result[p.prediction_type] = {
            'metrics':     p.get_metrics(),
            'predictions': p.get_predictions(),
            'insights':    p.get_insights(),
        }
    return JsonResponse(result)


# ─────────────────────────────────────────────
# EXPORT REPORTS
# ─────────────────────────────────────────────

@login_required
def export_csv(request, dataset_id):
    """Export filtered dataset records as a downloadable CSV."""
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    qs = SalesRecord.objects.filter(dataset=dataset)
    df = _queryset_to_df(qs)
    
    # Apply filters from GET params
    filters = {
        'start_date': request.GET.get('start_date'),
        'end_date':   request.GET.get('end_date'),
        'region':     request.GET.get('region'),
        'category':   request.GET.get('category'),
    }
    df = ml_service.apply_filters(df, filters)
    
    # Build CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{dataset.name}_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(df.columns.tolist())
    for _, row in df.iterrows():
        writer.writerow(row.tolist())
    
    # Log the report
    Report.objects.create(
        user=request.user, dataset=dataset, format='csv',
        filters_applied=json.dumps(filters)
    )
    return response


@login_required
def export_pdf(request, dataset_id):
    """
    Export a summary PDF report.
    Uses reportlab if available; falls back to HTML-based response.
    """
    dataset = get_object_or_404(Dataset, id=dataset_id, user=request.user)
    qs = SalesRecord.objects.filter(dataset=dataset)
    df = _queryset_to_df(qs)
    
    metrics  = ml_service.compute_key_metrics(df)
    insights = []
    pred = MLPrediction.objects.filter(dataset=dataset, prediction_type='sales_forecast').first()
    if pred:
        insights = pred.get_insights()
    
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter)
        styles = getSampleStyleSheet()
        elems  = []

        elems.append(Paragraph(f"Smart Retail Report: {dataset.name}", styles['Title']))
        elems.append(Spacer(1, 12))
        elems.append(Paragraph(f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
        elems.append(Spacer(1, 12))

        # KPI table
        kpi_data = [
            ['Metric', 'Value'],
            ['Total Sales',     f"${metrics.get('total_sales', 0):,.2f}"],
            ['Total Profit',    f"${metrics.get('total_profit', 0):,.2f}"],
            ['Total Orders',    str(metrics.get('total_orders', 0))],
            ['Profit Margin',   f"{metrics.get('profit_margin', 0):.1f}%"],
            ['Avg Order Value', f"${metrics.get('avg_order_value', 0):,.2f}"],
        ]
        t = Table(kpi_data, colWidths=[200, 200])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e3a5f')),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID',       (0,0), (-1,-1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f0f4f8')]),
        ]))
        elems.append(t)
        elems.append(Spacer(1, 20))

        if insights:
            elems.append(Paragraph("Auto-Generated Insights", styles['Heading2']))
            for ins in insights:
                elems.append(Paragraph(f"• {ins}", styles['Normal']))
                elems.append(Spacer(1, 4))

        doc.build(elems)
        buf.seek(0)
        response = HttpResponse(buf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{dataset.name}_report.pdf"'

        Report.objects.create(user=request.user, dataset=dataset, format='pdf')
        return response

    except ImportError:
        # Fallback: plain text summary
        content = f"Smart Retail Report: {dataset.name}\n\n"
        content += f"Generated: {timezone.now()}\n\n"
        content += "KEY METRICS\n" + "-"*40 + "\n"
        for k, v in metrics.items():
            content += f"{k}: {v}\n"
        content += "\nINSIGHTS\n" + "-"*40 + "\n"
        for ins in insights:
            content += f"- {ins}\n"
        
        response = HttpResponse(content, content_type='text/plain')
        response['Content-Disposition'] = f'attachment; filename="{dataset.name}_report.txt"'
        return response
