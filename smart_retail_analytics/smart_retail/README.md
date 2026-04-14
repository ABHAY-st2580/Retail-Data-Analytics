# Smart Retail Data Analytics Dashboard

A production-ready full-stack web application built with **Django**, **Machine Learning** (scikit-learn), and **Chart.js** for interactive retail analytics.

---

## Features

| Category | Details |
|---|---|
| **Upload** | CSV datasets (auto-column detection, drag-and-drop) |
| **Preprocessing** | Missing values, date parsing, feature engineering (month/year/quarter/revenue) |
| **KPI Cards** | Total Sales, Profit, Orders, Customers, Avg Order Value |
| **Charts** | Line (trend), Bar (products/regions), Pie/Doughnut (categories, segments) |
| **Filters** | Date range, Region, Category — live re-render |
| **ML: Forecast** | Linear Regression — 6-month sales prediction with R² + MAE metrics |
| **ML: Clustering** | K-Means RFM segmentation — Champions / Loyal / At Risk / Lost |
| **ML: Anomalies** | Isolation Forest — flags unusual sales months |
| **Insights** | Auto-generated natural language business insights |
| **Auth** | Login / Logout with session management |
| **Export** | CSV download + PDF report (via reportlab) |
| **REST API** | JSON endpoints for all chart data, ML results, summaries |
| **Admin** | Full Django admin interface |

---

## Tech Stack

- **Backend**: Django 4.2, Python 3.10+
- **Database**: MySQL (SQLite fallback for dev)
- **ML**: scikit-learn (LinearRegression, KMeans, IsolationForest)
- **Data**: pandas, numpy
- **Frontend**: HTML5, CSS3 (custom design system), Chart.js 4, Bootstrap 5
- **PDF**: reportlab
- **Fonts**: Syne (display) + DM Sans (body) via Google Fonts

---

## Project Structure

```
smart_retail/
├── manage.py
├── requirements.txt
├── generate_sample_data.py        # Creates a 2000-row sample CSV
│
├── smart_retail/                  # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
└── retail_analytics/              # Main Django app
    ├── models.py                  # Dataset, SalesRecord, MLPrediction, CustomerSegment, Report
    ├── views.py                   # All page + AJAX views
    ├── api_views.py               # REST API endpoints
    ├── ml_service.py              # Preprocessing + ML pipeline
    ├── forms.py                   # Upload, filter, login forms
    ├── urls.py                    # URL routing
    ├── admin.py                   # Admin registration
    ├── apps.py
    ├── migrations/
    │   └── 0001_initial.py
    ├── management/
    │   └── commands/
    │       └── create_demo_user.py
    └── templates/
        └── retail_analytics/
            ├── base.html          # Sidebar + topbar layout
            ├── login.html         # Auth page
            ├── dashboard.html     # Main analytics page
            ├── upload.html        # Dataset upload
            └── datasets.html      # Dataset list
```

---

## Quick Setup

### 1. Clone / unzip the project

```bash
cd smart_retail
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note on mysqlclient**: If `mysqlclient` fails to install, try:
> ```bash
> pip install PyMySQL
> ```
> Then add this to `smart_retail/__init__.py`:
> ```python
> import pymysql
> pymysql.install_as_MySQLdb()
> ```

### 4. Configure the database

#### Option A — MySQL (recommended for production)

1. Open MySQL and create the database:
   ```sql
   CREATE DATABASE smart_retail_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. Edit `smart_retail/settings.py` and update:
   ```python
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.mysql',
           'NAME': 'smart_retail_db',
           'USER': 'your_mysql_user',
           'PASSWORD': 'your_mysql_password',
           'HOST': 'localhost',
           'PORT': '3306',
       }
   }
   ```

#### Option B — SQLite (easiest for development)

Comment out the MySQL block in `settings.py` and uncomment the SQLite block:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Create a user

```bash
# Quick demo user (admin / admin123)
python manage.py create_demo_user

# OR interactive superuser
python manage.py createsuperuser
```

### 7. Generate a sample dataset

```bash
python generate_sample_data.py
# Creates: sample_retail_data.csv (2000 rows, 2020–2023)
```

### 8. Run the development server

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000** in your browser.

---

## First Steps in the App

1. **Log in** at `/login/` with `admin` / `admin123`
2. Click **Upload Data** in the sidebar
3. Upload `sample_retail_data.csv` (the generated file)
4. Wait ~5 seconds for ML processing
5. You'll be redirected to the **Dashboard** automatically

---

## REST API Reference

All endpoints require authentication (session cookie or `/login/` first).

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health/` | Health check (no auth) |
| GET | `/api/datasets/` | List user's datasets |
| GET | `/api/datasets/<id>/summary/` | KPI metrics |
| GET | `/api/datasets/<id>/chart/trend/` | Monthly sales/profit |
| GET | `/api/datasets/<id>/chart/top_products/` | Top N products |
| GET | `/api/datasets/<id>/chart/categories/` | Category distribution |
| GET | `/api/datasets/<id>/chart/regions/` | Regional breakdown |
| GET | `/api/datasets/<id>/chart/quarterly/` | Quarterly by year |
| GET | `/api/datasets/<id>/forecast/` | ML sales forecast |
| GET | `/api/datasets/<id>/segmentation/` | K-Means segments |
| GET | `/api/datasets/<id>/anomalies/` | Anomaly detection |
| GET | `/api/dashboard/?dataset_id=<id>` | Full dashboard JSON |

**Filter parameters** (append to any endpoint):
```
?start_date=2023-01-01&end_date=2023-12-31&region=West&category=Technology
```

---

## Sample Dataset Format

Your CSV must have at minimum a **date column** and a **sales column**.
All other columns are optional and auto-detected.

```csv
Order ID,Order Date,Ship Date,Customer ID,Customer Name,Segment,Country,City,State,Region,Product ID,Category,Sub-Category,Product Name,Sales,Quantity,Discount,Profit
CA-2023-100001,2023-01-05,2023-01-08,CG-10001,John Smith,Consumer,United States,Los Angeles,California,West,TEC-TE-10001,Technology,Phones,iPhone 14 Pro,899.99,1,0.0,224.99
CA-2023-100002,2023-01-07,2023-01-10,CG-10002,Mary Johnson,Corporate,United States,New York,New York,East,FUR-CH-10002,Furniture,Chairs,Ergonomic Chair,349.50,2,0.1,52.42
```

Works directly with the **Kaggle Superstore dataset** (most popular retail analytics dataset).

---

## Production Deployment Checklist

- [ ] Set `DEBUG = False` in `settings.py`
- [ ] Set a strong `SECRET_KEY` (use environment variable)
- [ ] Run `python manage.py collectstatic`
- [ ] Configure `ALLOWED_HOSTS` with your domain
- [ ] Use gunicorn + nginx as the production server
- [ ] Set up media file serving (S3 or nginx `/media/`)
- [ ] Set MySQL credentials via environment variables
- [ ] Enable HTTPS (Let's Encrypt)

---

## ML Models Explained

### 1. Sales Forecast (Linear Regression)
- Aggregates sales by month to create a time series
- Fits a linear trend line over numeric time index
- Predicts the next 6 months
- Reports R² score and Mean Absolute Error

### 2. Customer Segmentation (K-Means)
- Builds RFM features per customer: **Recency** (days since last order), **Frequency** (order count), **Monetary** (total spend)
- Standardises features with StandardScaler
- Clusters into 4 groups, ranked by average monetary value:
  - **Champions** → high spend, recent, frequent
  - **Loyal Customers** → consistent, good spend
  - **At Risk** → declining recency
  - **Lost Customers** → haven't ordered recently

### 3. Anomaly Detection (Isolation Forest)
- Runs on monthly sales aggregates
- Uses `contamination=0.1` (expects ~10% anomalies)
- Highlights months with unusually high or low sales on the chart

---

## Extending the Project

### Add a new chart
1. Add a helper function in `ml_service.py`
2. Call it in `views.py → dashboard()` and pass to context as JSON
3. Add a `<canvas>` in `dashboard.html` and write Chart.js code in the `extra_js` block

### Add a new ML model
1. Write the function in `ml_service.py`
2. Add a new `PREDICTION_TYPES` entry in `models.py → MLPrediction`
3. Call it in `views.py → _run_and_save_ml()`
4. Add a new API endpoint in `api_views.py`

---

## License

MIT — free to use for portfolio, internship, or commercial projects.
