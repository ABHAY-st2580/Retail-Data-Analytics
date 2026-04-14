"""
Auto-generated initial migration for retail_analytics app.
Creates tables: Dataset, SalesRecord, MLPrediction, CustomerSegment, Report
"""

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Dataset',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('name', models.CharField(max_length=255)),
                ('file', models.FileField(upload_to='datasets/')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('status', models.CharField(
                    choices=[('pending','Pending'),('processing','Processing'),
                             ('ready','Ready'),('error','Error')],
                    default='pending', max_length=20)),
                ('row_count', models.IntegerField(default=0)),
                ('column_count', models.IntegerField(default=0)),
                ('date_range_start', models.DateField(blank=True, null=True)),
                ('date_range_end',   models.DateField(blank=True, null=True)),
                ('notes', models.TextField(blank=True)),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='datasets',
                    to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-uploaded_at']},
        ),
        migrations.CreateModel(
            name='SalesRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('order_id', models.CharField(blank=True, max_length=100)),
                ('order_date', models.DateField()),
                ('ship_date', models.DateField(blank=True, null=True)),
                ('customer_id', models.CharField(blank=True, max_length=100)),
                ('customer_name', models.CharField(blank=True, max_length=255)),
                ('segment', models.CharField(blank=True, max_length=100)),
                ('region', models.CharField(blank=True, max_length=100)),
                ('city', models.CharField(blank=True, max_length=100)),
                ('state', models.CharField(blank=True, max_length=100)),
                ('country', models.CharField(blank=True, max_length=100)),
                ('product_id', models.CharField(blank=True, max_length=100)),
                ('category', models.CharField(blank=True, max_length=100)),
                ('sub_category', models.CharField(blank=True, max_length=100)),
                ('product_name', models.CharField(blank=True, max_length=500)),
                ('sales', models.FloatField(default=0)),
                ('quantity', models.IntegerField(default=0)),
                ('discount', models.FloatField(default=0)),
                ('profit', models.FloatField(default=0)),
                ('month', models.IntegerField(blank=True, null=True)),
                ('year', models.IntegerField(blank=True, null=True)),
                ('quarter', models.IntegerField(blank=True, null=True)),
                ('revenue', models.FloatField(default=0)),
                ('dataset', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='records', to='retail_analytics.dataset')),
            ],
            options={'ordering': ['-order_date']},
        ),
        migrations.AddIndex(
            model_name='salesrecord',
            index=models.Index(fields=['dataset', 'order_date'], name='retail_anal_dataset_idx1'),
        ),
        migrations.AddIndex(
            model_name='salesrecord',
            index=models.Index(fields=['dataset', 'category'], name='retail_anal_dataset_idx2'),
        ),
        migrations.AddIndex(
            model_name='salesrecord',
            index=models.Index(fields=['dataset', 'region'], name='retail_anal_dataset_idx3'),
        ),
        migrations.CreateModel(
            name='MLPrediction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('prediction_type', models.CharField(
                    choices=[('sales_forecast','Sales Forecast'),
                             ('customer_segmentation','Customer Segmentation'),
                             ('anomaly_detection','Anomaly Detection')],
                    max_length=50)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('metrics', models.TextField(default='{}')),
                ('predictions_data', models.TextField(default='{}')),
                ('insights', models.TextField(default='[]')),
                ('dataset', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='predictions', to='retail_analytics.dataset')),
            ],
        ),
        migrations.CreateModel(
            name='CustomerSegment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('customer_id', models.CharField(max_length=100)),
                ('customer_name', models.CharField(blank=True, max_length=255)),
                ('segment_label', models.IntegerField()),
                ('segment_name', models.CharField(max_length=50)),
                ('total_spend', models.FloatField(default=0)),
                ('order_count', models.IntegerField(default=0)),
                ('avg_order_value', models.FloatField(default=0)),
                ('recency_days', models.IntegerField(default=0)),
                ('dataset', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='segments', to='retail_analytics.dataset')),
            ],
        ),
        migrations.CreateModel(
            name='Report',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('format', models.CharField(
                    choices=[('csv','CSV'),('pdf','PDF')], max_length=10)),
                ('file', models.FileField(blank=True, null=True, upload_to='exports/')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('filters_applied', models.TextField(default='{}')),
                ('dataset', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to='retail_analytics.dataset')),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
    ]
