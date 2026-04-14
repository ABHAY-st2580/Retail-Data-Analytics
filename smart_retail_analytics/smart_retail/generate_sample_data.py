"""
generate_sample_data.py
Run this script to create a realistic sample retail CSV dataset.
Usage: python generate_sample_data.py
Output: sample_retail_data.csv (2000 rows, 4 years)
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

N = 2000

# ── Master data ──
products = {
    'Technology': {
        'sub_cats': ['Phones', 'Computers', 'Accessories'],
        'items': ['iPhone 14 Pro', 'Dell XPS 15', 'USB-C Hub', 'MacBook Air M2',
                  'Samsung Galaxy S23', 'Wireless Keyboard', 'Logitech MX Mouse',
                  'iPad Pro 12.9', '4K Monitor Dell', 'AirPods Pro'],
        'price_range': (50, 1800)
    },
    'Furniture': {
        'sub_cats': ['Chairs', 'Tables', 'Storage'],
        'items': ['Ergonomic Chair', 'Standing Desk', 'Bookshelf Oak',
                  'Filing Cabinet', 'Conference Table', 'Sofa 3-Seater',
                  'Monitor Stand', 'Desk Lamp LED', 'Whiteboard 48x36', 'Storage Ottoman'],
        'price_range': (30, 900)
    },
    'Office Supplies': {
        'sub_cats': ['Paper', 'Binders', 'Art'],
        'items': ['Copy Paper A4', 'Stapler Heavy', 'Pen Set Blue', 'Sticky Notes Pack',
                  'Binder 3-Ring', 'Scissors', 'Tape Dispenser', 'Highlighter Set',
                  'Notebook Spiral', 'Calendar 2024'],
        'price_range': (3, 80)
    },
    'Apparel': {
        'sub_cats': ['Shirts', 'Footwear', 'Accessories'],
        'items': ['Business Shirt', 'Running Shoes', 'Tie Silk', 'Blazer Navy',
                  'Leather Belt', 'Polo Shirt', 'Sneakers White', 'Dress Pants',
                  'Socks Pack', 'Scarf Wool'],
        'price_range': (15, 300)
    },
}

regions = ['West', 'East', 'South', 'Central']
states_by_region = {
    'West':    ['California', 'Washington', 'Oregon', 'Nevada', 'Arizona'],
    'East':    ['New York', 'Pennsylvania', 'New Jersey', 'Massachusetts', 'Connecticut'],
    'South':   ['Texas', 'Florida', 'Georgia', 'North Carolina', 'Virginia'],
    'Central': ['Illinois', 'Ohio', 'Michigan', 'Minnesota', 'Wisconsin'],
}
cities_by_state = {
    'California':    ['Los Angeles', 'San Francisco', 'San Diego'],
    'Washington':    ['Seattle', 'Spokane', 'Tacoma'],
    'Oregon':        ['Portland', 'Eugene', 'Salem'],
    'Nevada':        ['Las Vegas', 'Reno', 'Henderson'],
    'Arizona':       ['Phoenix', 'Tucson', 'Scottsdale'],
    'New York':      ['New York City', 'Buffalo', 'Albany'],
    'Pennsylvania':  ['Philadelphia', 'Pittsburgh', 'Allentown'],
    'New Jersey':    ['Newark', 'Jersey City', 'Trenton'],
    'Massachusetts': ['Boston', 'Worcester', 'Springfield'],
    'Connecticut':   ['Bridgeport', 'New Haven', 'Hartford'],
    'Texas':         ['Houston', 'Dallas', 'Austin'],
    'Florida':       ['Miami', 'Orlando', 'Tampa'],
    'Georgia':       ['Atlanta', 'Savannah', 'Augusta'],
    'North Carolina':['Charlotte', 'Raleigh', 'Durham'],
    'Virginia':      ['Virginia Beach', 'Richmond', 'Norfolk'],
    'Illinois':      ['Chicago', 'Aurora', 'Naperville'],
    'Ohio':          ['Columbus', 'Cleveland', 'Cincinnati'],
    'Michigan':      ['Detroit', 'Grand Rapids', 'Warren'],
    'Minnesota':     ['Minneapolis', 'Saint Paul', 'Rochester'],
    'Wisconsin':     ['Milwaukee', 'Madison', 'Green Bay'],
}

segments   = ['Consumer', 'Corporate', 'Home Office']
first_names = ['James','Mary','John','Patricia','Robert','Jennifer','Michael','Linda',
               'William','Barbara','David','Susan','Richard','Jessica','Joseph','Sarah']
last_names  = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis',
               'Wilson','Anderson','Taylor','Thomas','Jackson','White','Harris','Martin']

# ── Generate rows ──
rows = []
start = datetime(2020, 1, 1)
end   = datetime(2023, 12, 31)

for i in range(N):
    cat  = random.choice(list(products.keys()))
    info = products[cat]
    sub  = random.choice(info['sub_cats'])
    prod = random.choice(info['items'])
    
    days_range = (end - start).days
    order_date = start + timedelta(days=random.randint(0, days_range))
    ship_date  = order_date + timedelta(days=random.randint(2, 7))
    
    region = random.choice(regions)
    state  = random.choice(states_by_region[region])
    city   = random.choice(cities_by_state[state])
    
    fname = random.choice(first_names)
    lname = random.choice(last_names)
    
    base_price = random.uniform(*info['price_range'])
    qty        = random.randint(1, 5)
    discount   = random.choice([0, 0, 0, 0.1, 0.2, 0.3, 0.4])
    sales      = round(base_price * (1 - discount), 2)
    
    # Realistic profit margin
    margin     = random.uniform(0.05, 0.35)
    if discount > 0.2: margin *= 0.5
    profit     = round(sales * margin * qty, 2)
    
    # Seasonal boost
    month = order_date.month
    if month in [11, 12]:          # Holiday season
        sales  = round(sales * 1.2, 2)
        profit = round(profit * 1.15, 2)
    elif month in [6, 7]:          # Summer slowdown
        sales  = round(sales * 0.9, 2)
    
    rows.append({
        'Order ID':      f"CA-{order_date.year}-{100000 + i}",
        'Order Date':    order_date.strftime('%Y-%m-%d'),
        'Ship Date':     ship_date.strftime('%Y-%m-%d'),
        'Customer ID':   f"CG-{10000 + (i % 500)}",
        'Customer Name': f"{fname} {lname}",
        'Segment':       random.choice(segments),
        'Country':       'United States',
        'City':          city,
        'State':         state,
        'Region':        region,
        'Product ID':    f"TEC-{cat[:2].upper()}-{10000 + (i % 200)}",
        'Category':      cat,
        'Sub-Category':  sub,
        'Product Name':  prod,
        'Sales':         sales,
        'Quantity':      qty,
        'Discount':      discount,
        'Profit':        profit,
    })

df = pd.DataFrame(rows)
df.to_csv('sample_retail_data.csv', index=False)
print(f"✅ Generated {len(df)} rows → sample_retail_data.csv")
print(df.head(3).to_string())
