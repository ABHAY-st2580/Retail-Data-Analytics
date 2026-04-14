from django.contrib import admin
from .models import Dataset, SalesRecord, MLPrediction, CustomerSegment, Report

@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display  = ['name', 'user', 'status', 'row_count', 'uploaded_at']
    list_filter   = ['status']
    search_fields = ['name', 'user__username']

@admin.register(SalesRecord)
class SalesRecordAdmin(admin.ModelAdmin):
    list_display  = ['order_id', 'order_date', 'product_name', 'sales', 'profit', 'region']
    list_filter   = ['category', 'region', 'year']
    search_fields = ['order_id', 'product_name', 'customer_name']

@admin.register(MLPrediction)
class MLPredictionAdmin(admin.ModelAdmin):
    list_display = ['dataset', 'prediction_type', 'created_at']

@admin.register(CustomerSegment)
class CustomerSegmentAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'segment_name', 'total_spend', 'order_count']

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['user', 'dataset', 'format', 'created_at']
