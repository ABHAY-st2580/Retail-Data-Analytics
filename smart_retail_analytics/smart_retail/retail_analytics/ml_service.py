"""
Data Processing & Machine Learning Service
Handles CSV ingestion, preprocessing, feature engineering,
sales forecasting (Linear Regression), K-Means clustering,
anomaly detection, and auto insight generation.
"""

import pandas as pd
import numpy as np
import json
import re
from datetime import datetime, timedelta

from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.ensemble import IsolationForest

import warnings
warnings.filterwarnings('ignore')


# ─────────────────────────────────────────────
# COLUMN NAME NORMALISATION
# ─────────────────────────────────────────────

# Map of common column name variants → our canonical name
COLUMN_ALIASES = {
    # Dates
    'order date': 'order_date', 'orderdate': 'order_date', 'date': 'order_date',
    'ship date': 'ship_date', 'shipdate': 'ship_date',
    # IDs
    'order id': 'order_id', 'orderid': 'order_id', 'row id': 'order_id',
    'customer id': 'customer_id', 'customerid': 'customer_id',
    'product id': 'product_id', 'productid': 'product_id',
    # Names
    'customer name': 'customer_name', 'customername': 'customer_name',
    'product name': 'product_name', 'productname': 'product_name',
    # Metrics
    'sales': 'sales', 'revenue': 'sales', 'amount': 'sales',
    'profit': 'profit', 'margin': 'profit',
    'quantity': 'quantity', 'qty': 'quantity', 'units': 'quantity',
    'discount': 'discount',
    # Geography
    'region': 'region', 'area': 'region',
    'city': 'city', 'state': 'state', 'country': 'country',
    # Segments / Categories
    'segment': 'segment', 'customer segment': 'segment',
    'category': 'category', 'sub-category': 'sub_category',
    'sub category': 'sub_category', 'subcategory': 'sub_category',
}


def normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise column names: lowercase, strip, map aliases."""
    df.columns = [c.strip().lower() for c in df.columns]
    df.rename(columns={c: COLUMN_ALIASES.get(c, c) for c in df.columns}, inplace=True)
    # Replace spaces with underscores in remaining names
    df.columns = [re.sub(r'\s+', '_', c) for c in df.columns]
    return df


# ─────────────────────────────────────────────
# MAIN PREPROCESSING PIPELINE
# ─────────────────────────────────────────────

def preprocess_dataset(filepath: str) -> pd.DataFrame:
    """
    Full preprocessing pipeline:
    1. Load CSV
    2. Normalise column names
    3. Handle missing values
    4. Parse / infer date columns
    5. Feature engineering (month, year, quarter, revenue)
    Returns a clean DataFrame.
    """
    df = pd.read_csv(filepath, encoding='utf-8', low_memory=False)
    df = normalise_columns(df)

    # ── Ensure required numeric columns exist ──
    for col in ['sales', 'profit', 'quantity', 'discount']:
        if col not in df.columns:
            df[col] = 0
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    # ── Parse order_date ──
    if 'order_date' in df.columns:
        df['order_date'] = pd.to_datetime(df['order_date'], infer_datetime_format=True, errors='coerce')
        df.dropna(subset=['order_date'], inplace=True)
    else:
        # Create a synthetic date if completely missing
        df['order_date'] = pd.Timestamp.now()

    if 'ship_date' in df.columns:
        df['ship_date'] = pd.to_datetime(df['ship_date'], infer_datetime_format=True, errors='coerce')

    # ── Fill missing string columns ──
    for col in ['order_id', 'customer_id', 'customer_name', 'product_id',
                'product_name', 'category', 'sub_category', 'region',
                'city', 'state', 'country', 'segment']:
        if col not in df.columns:
            df[col] = 'Unknown'
        else:
            df[col] = df[col].fillna('Unknown').astype(str).str.strip()

    # ── Feature engineering ──
    df['month']   = df['order_date'].dt.month
    df['year']    = df['order_date'].dt.year
    df['quarter'] = df['order_date'].dt.quarter
    df['revenue'] = df['sales'] * df['quantity']

    # Reset index
    df.reset_index(drop=True, inplace=True)
    return df


# ─────────────────────────────────────────────
# KEY METRICS
# ─────────────────────────────────────────────

def compute_key_metrics(df: pd.DataFrame) -> dict:
    """Compute summary KPIs from the full (or filtered) DataFrame."""
    total_sales   = float(df['sales'].sum())
    total_profit  = float(df['profit'].sum())
    total_orders  = int(df['order_id'].nunique()) if 'order_id' in df.columns else len(df)
    profit_margin = (total_profit / total_sales * 100) if total_sales else 0
    avg_order_val = total_sales / total_orders if total_orders else 0

    return {
        'total_sales':    round(total_sales, 2),
        'total_profit':   round(total_profit, 2),
        'total_orders':   total_orders,
        'profit_margin':  round(profit_margin, 2),
        'avg_order_value': round(avg_order_val, 2),
        'total_customers': int(df['customer_id'].nunique()) if 'customer_id' in df.columns else 0,
    }


# ─────────────────────────────────────────────
# CHART DATA HELPERS
# ─────────────────────────────────────────────

def monthly_sales_trend(df: pd.DataFrame) -> dict:
    """Aggregate sales & profit by year-month for the line chart."""
    df2 = df.copy()
    df2['ym'] = df2['order_date'].dt.to_period('M').astype(str)
    agg = df2.groupby('ym').agg(sales=('sales', 'sum'), profit=('profit', 'sum')).reset_index()
    agg = agg.sort_values('ym')
    return {
        'labels': agg['ym'].tolist(),
        'sales':  [round(v, 2) for v in agg['sales'].tolist()],
        'profit': [round(v, 2) for v in agg['profit'].tolist()],
    }


def top_products(df: pd.DataFrame, n: int = 10) -> dict:
    """Top N products by total sales for the bar chart."""
    agg = (df.groupby('product_name')['sales']
             .sum()
             .sort_values(ascending=False)
             .head(n)
             .reset_index())
    return {
        'labels': agg['product_name'].tolist(),
        'sales':  [round(v, 2) for v in agg['sales'].tolist()],
    }


def category_distribution(df: pd.DataFrame) -> dict:
    """Sales split by category for the pie chart."""
    agg = df.groupby('category')['sales'].sum().reset_index()
    return {
        'labels': agg['category'].tolist(),
        'sales':  [round(v, 2) for v in agg['sales'].tolist()],
    }


def region_breakdown(df: pd.DataFrame) -> dict:
    """Sales by region for the horizontal bar chart."""
    agg = df.groupby('region')['sales'].sum().sort_values(ascending=False).reset_index()
    return {
        'labels': agg['region'].tolist(),
        'sales':  [round(v, 2) for v in agg['sales'].tolist()],
    }


def quarterly_performance(df: pd.DataFrame) -> dict:
    """Sales per quarter grouped by year."""
    agg = df.groupby(['year', 'quarter'])['sales'].sum().reset_index()
    result = {}
    for _, row in agg.iterrows():
        yr = str(int(row['year']))
        if yr not in result:
            result[yr] = [0, 0, 0, 0]
        result[yr][int(row['quarter']) - 1] = round(row['sales'], 2)
    return result


# ─────────────────────────────────────────────
# MACHINE LEARNING: SALES FORECAST
# ─────────────────────────────────────────────

def train_sales_forecast(df: pd.DataFrame) -> dict:
    """
    Linear Regression on monthly sales.
    Returns past actuals + 6-month future predictions + model metrics.
    """
    df2 = df.copy()
    df2['ym'] = df2['order_date'].dt.to_period('M')
    monthly = df2.groupby('ym')['sales'].sum().reset_index()
    monthly = monthly.sort_values('ym')
    monthly['t'] = np.arange(len(monthly))  # numeric time index

    if len(monthly) < 3:
        return {'error': 'Not enough data for forecasting (need ≥ 3 months).'}

    X = monthly[['t']].values
    y = monthly['sales'].values

    model = LinearRegression()
    model.fit(X, y)

    y_pred_train = model.predict(X)
    r2  = round(r2_score(y, y_pred_train), 4)
    mae = round(mean_absolute_error(y, y_pred_train), 2)

    # Forecast next 6 months
    last_t = monthly['t'].max()
    future_t = np.arange(last_t + 1, last_t + 7).reshape(-1, 1)
    future_pred = model.predict(future_t)

    # Build future period labels
    last_period = monthly['ym'].iloc[-1]
    future_labels = []
    for i in range(1, 7):
        p = last_period + i
        future_labels.append(str(p))

    return {
        'labels_actual':  [str(p) for p in monthly['ym']],
        'actual_sales':   [round(v, 2) for v in y.tolist()],
        'fitted':         [round(v, 2) for v in y_pred_train.tolist()],
        'labels_future':  future_labels,
        'predicted_sales':[round(max(v, 0), 2) for v in future_pred.tolist()],
        'r2_score':       r2,
        'mae':            mae,
        'trend': 'upward' if model.coef_[0] > 0 else 'downward',
        'monthly_growth': round(float(model.coef_[0]), 2),
    }


# ─────────────────────────────────────────────
# MACHINE LEARNING: CUSTOMER SEGMENTATION
# ─────────────────────────────────────────────

SEGMENT_NAMES = {
    0: 'Champions',
    1: 'Loyal Customers',
    2: 'At Risk',
    3: 'Lost Customers',
}


def customer_segmentation(df: pd.DataFrame, n_clusters: int = 4) -> dict:
    """
    RFM-based K-Means customer segmentation.
    Returns per-cluster stats and per-customer labels.
    """
    if 'customer_id' not in df.columns:
        return {'error': 'No customer_id column found.'}

    ref_date = df['order_date'].max() + timedelta(days=1)

    rfm = df.groupby('customer_id').agg(
        recency  = ('order_date', lambda x: (ref_date - x.max()).days),
        frequency= ('order_id',   'nunique'),
        monetary = ('sales',      'sum'),
    ).reset_index()

    if len(rfm) < n_clusters:
        n_clusters = max(2, len(rfm)) 

    scaler  = StandardScaler()
    X_scaled = scaler.fit_transform(rfm[['recency', 'frequency', 'monetary']])

    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    rfm['cluster'] = km.fit_predict(X_scaled)

    # Rank clusters by monetary desc → assign meaningful names
    cluster_means = rfm.groupby('cluster')['monetary'].mean().sort_values(ascending=False)
    rank_map = {old: new for new, old in enumerate(cluster_means.index)}
    rfm['segment_label'] = rfm['cluster'].map(rank_map)
    rfm['segment_name']  = rfm['segment_label'].map(
        lambda x: SEGMENT_NAMES.get(x, f'Segment {x}')
    )

    # Summary per segment
    summary = rfm.groupby('segment_name').agg(
        count    = ('customer_id', 'count'),
        avg_rfm_r= ('recency',     'mean'),
        avg_rfm_f= ('frequency',   'mean'),
        avg_rfm_m= ('monetary',    'mean'),
    ).reset_index()
    summary = summary.round(2)

    return {
        'segments': summary.to_dict('records'),
        'customer_data': rfm[['customer_id', 'segment_label', 'segment_name',
                               'recency', 'frequency', 'monetary']].to_dict('records'),
        'n_clusters': n_clusters,
    }


# ─────────────────────────────────────────────
# MACHINE LEARNING: ANOMALY DETECTION
# ─────────────────────────────────────────────

def detect_anomalies(df: pd.DataFrame) -> dict:
    """
    Isolation Forest on monthly sales.
    Returns months flagged as anomalous.
    """
    df2 = df.copy()
    df2['ym'] = df2['order_date'].dt.to_period('M').astype(str)
    monthly = df2.groupby('ym')['sales'].sum().reset_index()
    monthly = monthly.sort_values('ym')

    if len(monthly) < 6:
        return {'anomalies': [], 'message': 'Not enough data for anomaly detection.'}

    iso = IsolationForest(contamination=0.1, random_state=42)
    monthly['anomaly'] = iso.fit_predict(monthly[['sales']])
    anomalies = monthly[monthly['anomaly'] == -1][['ym', 'sales']].copy()

    return {
        'labels':   monthly['ym'].tolist(),
        'sales':    [round(v, 2) for v in monthly['sales'].tolist()],
        'anomalies': anomalies.rename(columns={'ym': 'month'}).to_dict('records'),
    }


# ─────────────────────────────────────────────
# AUTO INSIGHTS
# ─────────────────────────────────────────────

def generate_insights(df: pd.DataFrame) -> list:
    """
    Auto-generate natural language business insights from the data.
    Returns a list of insight strings.
    """
    insights = []

    # ── Month-over-month sales change ──
    df2 = df.copy()
    df2['ym'] = df2['order_date'].dt.to_period('M')
    monthly_sales = df2.groupby('ym')['sales'].sum().sort_index()

    if len(monthly_sales) >= 2:
        last    = float(monthly_sales.iloc[-1])
        prev    = float(monthly_sales.iloc[-2])
        if prev > 0:
            pct = (last - prev) / prev * 100
            direction = 'increased' if pct > 0 else 'dropped'
            insights.append(
                f"Sales {direction} by {abs(pct):.1f}% in {monthly_sales.index[-1]} "
                f"compared to {monthly_sales.index[-2]}."
            )

    # ── Best month ──
    if len(monthly_sales) > 0:
        best_month = monthly_sales.idxmax()
        insights.append(f"Best sales month was {best_month} with ${monthly_sales[best_month]:,.2f}.")

    # ── Top category ──
    if 'category' in df.columns:
        top_cat = df.groupby('category')['sales'].sum().idxmax()
        top_val = df.groupby('category')['sales'].sum().max()
        insights.append(f"Top performing category is '{top_cat}' with ${top_val:,.2f} in sales.")

    # ── Top region ──
    if 'region' in df.columns and df['region'].nunique() > 1:
        top_reg = df.groupby('region')['sales'].sum().idxmax()
        insights.append(f"'{top_reg}' is the highest revenue region.")

    # ── Profit margin alert ──
    total_sales  = df['sales'].sum()
    total_profit = df['profit'].sum()
    if total_sales > 0:
        margin = total_profit / total_sales * 100
        if margin < 10:
            insights.append(f"⚠️ Profit margin is low at {margin:.1f}%. Consider reviewing pricing or costs.")
        else:
            insights.append(f"Profit margin is healthy at {margin:.1f}%.")

    # ── High discount products ──
    if 'discount' in df.columns:
        avg_discount = df['discount'].mean()
        if avg_discount > 0.2:
            insights.append(
                f"Average discount is {avg_discount*100:.1f}%, which may be impacting margins."
            )

    # ── Year-over-year ──
    yearly = df.groupby('year')['sales'].sum().sort_index()
    if len(yearly) >= 2:
        yoy = (yearly.iloc[-1] - yearly.iloc[-2]) / yearly.iloc[-2] * 100
        direction = 'grew' if yoy > 0 else 'declined'
        insights.append(
            f"Year-over-year sales {direction} by {abs(yoy):.1f}% "
            f"({int(yearly.index[-2])} → {int(yearly.index[-1])})."
        )

    return insights


# ─────────────────────────────────────────────
# FILTER HELPER
# ─────────────────────────────────────────────

def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply date range, region, and category filters to DataFrame."""
    result = df.copy()

    if filters.get('start_date'):
        result = result[result['order_date'] >= pd.to_datetime(filters['start_date'])]
    if filters.get('end_date'):
        result = result[result['order_date'] <= pd.to_datetime(filters['end_date'])]
    if filters.get('region') and filters['region'] != 'all':
        result = result[result['region'] == filters['region']]
    if filters.get('category') and filters['category'] != 'all':
        result = result[result['category'] == filters['category']]

    return result
