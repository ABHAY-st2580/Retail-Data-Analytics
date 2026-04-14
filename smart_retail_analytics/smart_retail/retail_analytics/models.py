"""
Models for Smart Retail Analytics Dashboard.
Defines database schemas for datasets, sales records, predictions, and reports.
"""

from django.db import models
from django.contrib.auth.models import User
import json


class Dataset(models.Model):
    """Stores metadata about uploaded CSV datasets."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('ready', 'Ready'),
        ('error', 'Error'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='datasets')
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to='datasets/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    row_count = models.IntegerField(default=0)
    column_count = models.IntegerField(default=0)
    date_range_start = models.DateField(null=True, blank=True)
    date_range_end = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.name} ({self.status})"


class SalesRecord(models.Model):
    """Individual sales transaction records parsed from uploaded datasets."""
    
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='records')
    order_id = models.CharField(max_length=100, blank=True)
    order_date = models.DateField()
    ship_date = models.DateField(null=True, blank=True)
    customer_id = models.CharField(max_length=100, blank=True)
    customer_name = models.CharField(max_length=255, blank=True)
    segment = models.CharField(max_length=100, blank=True)   # e.g. Consumer / Corporate
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    product_id = models.CharField(max_length=100, blank=True)
    category = models.CharField(max_length=100, blank=True)
    sub_category = models.CharField(max_length=100, blank=True)
    product_name = models.CharField(max_length=500, blank=True)
    sales = models.FloatField(default=0)
    quantity = models.IntegerField(default=0)
    discount = models.FloatField(default=0)
    profit = models.FloatField(default=0)
    
    # Feature-engineered fields (auto-populated during preprocessing)
    month = models.IntegerField(null=True, blank=True)
    year = models.IntegerField(null=True, blank=True)
    quarter = models.IntegerField(null=True, blank=True)
    revenue = models.FloatField(default=0)  # sales * quantity

    class Meta:
        ordering = ['-order_date']
        indexes = [
            models.Index(fields=['dataset', 'order_date']),
            models.Index(fields=['dataset', 'category']),
            models.Index(fields=['dataset', 'region']),
        ]

    def __str__(self):
        return f"Order {self.order_id} - {self.product_name[:40]}"


class MLPrediction(models.Model):
    """Stores ML model predictions and metrics for a dataset."""
    
    PREDICTION_TYPES = [
        ('sales_forecast', 'Sales Forecast'),
        ('customer_segmentation', 'Customer Segmentation'),
        ('anomaly_detection', 'Anomaly Detection'),
    ]
    
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='predictions')
    prediction_type = models.CharField(max_length=50, choices=PREDICTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Model performance metrics stored as JSON
    metrics = models.TextField(default='{}')           # e.g. {"r2": 0.91, "mae": 120.5}
    predictions_data = models.TextField(default='{}')  # JSON: month->predicted_sales
    insights = models.TextField(default='[]')          # JSON array of insight strings
    
    def get_metrics(self):
        return json.loads(self.metrics)
    
    def get_predictions(self):
        return json.loads(self.predictions_data)
    
    def get_insights(self):
        return json.loads(self.insights)

    def __str__(self):
        return f"{self.prediction_type} for {self.dataset.name}"


class CustomerSegment(models.Model):
    """K-Means customer segmentation results."""
    
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='segments')
    customer_id = models.CharField(max_length=100)
    customer_name = models.CharField(max_length=255, blank=True)
    segment_label = models.IntegerField()            # 0, 1, 2 ...
    segment_name = models.CharField(max_length=50)  # "High Value", "At Risk", etc.
    total_spend = models.FloatField(default=0)
    order_count = models.IntegerField(default=0)
    avg_order_value = models.FloatField(default=0)
    recency_days = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.customer_name} -> {self.segment_name}"


class Report(models.Model):
    """Exported PDF/CSV reports generated from datasets."""
    
    FORMAT_CHOICES = [('csv', 'CSV'), ('pdf', 'PDF')]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES)
    file = models.FileField(upload_to='exports/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    filters_applied = models.TextField(default='{}')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report {self.id} ({self.format}) - {self.dataset.name}"
