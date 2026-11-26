"""
generate_dataset.py
Generates a realistic synthetic retail dataset (~50,000 orders across 3 years)
with realistic seasonality, growth trends, customer repeat purchase patterns,
realistic market basket product affinities, and loss-making discount patterns.
Also introduces controlled data quality anomalies (duplicates, nulls, outliers)
to test and validate the data cleaning pipeline.
"""

import os
import csv
import random
import datetime
from pathlib import Path

# Fix random seed for reproducibility
random.seed(42)

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
DATA_DIR.mkdir(parents=True, exist_ok=True)
RAW_FILE = DATA_DIR / "raw_retail_sales.csv"

# Customer Pool (3,500 unique customers for realistic repeat purchasing / RFM / Cohorts)
FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
    "Matthew", "Margaret", "Anthony", "Betty", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Dorothy", "Paul", "Kimberly", "Andrew", "Emily", "Joshua", "Donna",
    "Kenneth", "Michelle", "Kevin", "Carol", "Brian", "Amanda", "George", "Melissa",
    "Timothy", "Deborah", "Ronald", "Stephanie", "Edward", "Rebecca", "Jason", "Sharon",
    "Jeffrey", "Laura", "Ryan", "Cynthia", "Jacob", "Kathleen", "Gary", "Amy",
    "Nicholas", "Shirley", "Eric", "Angela", "Jonathan", "Helen", "Stephen", "Anna",
    "Larry", "Brenda", "Justin", "Pamela", "Scott", "Nicole", "Brandon", "Emma"
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill",
    "Flores", "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell",
    "Mitchell", "Carter", "Roberts", "Gomez", "Phillips", "Evans", "Turner", "Diaz"
]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SEGMENT_WEIGHTS = [0.52, 0.30, 0.18]

# Locations: Region -> State -> Cities
GEOGRAPHY = {
    "West": {
        "California": ["Los Angeles", "San Francisco", "San Diego", "San Jose", "Sacramento"],
        "Washington": ["Seattle", "Spokane", "Tacoma", "Bellevue"],
        "Oregon": ["Portland", "Eugene", "Salem"],
        "Arizona": ["Phoenix", "Tucson", "Mesa", "Scottsdale"],
        "Colorado": ["Denver", "Colorado Springs", "Boulder"]
    },
    "East": {
        "New York": ["New York City", "Buffalo", "Rochester", "Albany", "Syracuse"],
        "Pennsylvania": ["Philadelphia", "Pittsburgh", "Allentown", "Erie"],
        "Massachusetts": ["Boston", "Worcester", "Cambridge", "Springfield"],
        "New Jersey": ["Newark", "Jersey City", "Paterson", "Trenton"],
        "Maryland": ["Baltimore", "Rockville", "Annapolis"]
    },
    "Central": {
        "Illinois": ["Chicago", "Naperville", "Aurora", "Rockford"],
        "Texas": ["Houston", "Dallas", "Austin", "San Antonio", "Fort Worth"],
        "Michigan": ["Detroit", "Grand Rapids", "Ann Arbor", "Lansing"],
        "Ohio": ["Columbus", "Cleveland", "Cincinnati", "Toledo"],
        "Minnesota": ["Minneapolis", "Saint Paul", "Rochester"]
    },
    "South": {
        "Florida": ["Miami", "Orlando", "Tampa", "Jacksonville", "St. Petersburg"],
        "North Carolina": ["Charlotte", "Raleigh", "Greensboro", "Durham"],
        "Georgia": ["Atlanta", "Savannah", "Augusta", "Athens"],
        "Tennessee": ["Nashville", "Memphis", "Knoxville", "Chattanooga"],
        "Virginia": ["Virginia Beach", "Richmond", "Norfolk", "Alexandria"]
    }
}

# Product Catalog: Category -> Sub-Category -> List of (Product Name, Base Unit Price, Cost Ratio, Bulky Overhead)
CATALOG = {
    "Technology": {
        "Phones": [
            ("Apple iPhone 15 Pro", 999.00, 0.72, 5.0),
            ("Apple iPhone 14", 699.00, 0.70, 5.0),
            ("Samsung Galaxy S24 Ultra", 1199.00, 0.73, 5.0),
            ("Google Pixel 8", 649.00, 0.68, 5.0),
            ("OnePlus 12", 799.00, 0.70, 5.0)
        ],
        "Laptops": [
            ("Dell XPS 15 Laptop", 1499.00, 0.74, 12.0),
            ("Apple MacBook Air M2", 1099.00, 0.75, 10.0),
            ("Lenovo ThinkPad X1 Carbon", 1399.00, 0.72, 12.0),
            ("HP Envy x360 2-in-1", 899.00, 0.71, 10.0),
            ("ASUS ROG Zephyrus G14", 1599.00, 0.76, 14.0)
        ],
        "Accessories": [
            ("Logitech MX Master 3S Mouse", 99.00, 0.52, 2.0),
            ("Keychron K2 Mechanical Keyboard", 89.00, 0.50, 3.0),
            ("Anker 575 USB-C Docking Station", 199.00, 0.58, 4.0),
            ("Sony WH-1000XM5 Headphones", 349.00, 0.65, 4.0),
            ("Logitech Brio 4K Webcam", 169.00, 0.55, 2.5),
            ("SanDisk 1TB Extreme Portable SSD", 119.00, 0.54, 1.5)
        ],
        "Printers": [
            ("Canon MAXIFY MegaTank GX7020", 599.00, 0.75, 18.0),
            ("HP LaserJet Pro MFP 4101fdw", 469.00, 0.72, 16.0),
            ("Epson EcoTank Pro ET-5850", 799.00, 0.74, 20.0),
            ("Brother Monochrome Laser Printer", 229.00, 0.68, 12.0)
        ]
    },
    "Furniture": {
        "Chairs": [
            ("Herman Miller Aeron Ergonomic Chair", 495.00, 0.74, 28.0),
            ("Steelcase Series 1 Task Chair", 380.00, 0.72, 24.0),
            ("Branch Ergonomic Mesh Chair", 299.00, 0.70, 22.0),
            ("Secretlab TITAN Evo Gaming Chair", 449.00, 0.73, 26.0),
            ("Mid-Century Velvet Accent Chair", 220.00, 0.68, 20.0)
        ],
        "Desks": [
            ("Jarvis Electric Standing Desk", 599.00, 0.75, 45.0),
            ("Solid Oak Executive Desk 60-inch", 749.00, 0.77, 55.0),
            ("FLEXISPOT Comhar Motorized Desk", 399.00, 0.72, 38.0),
            ("Minimalist Floating Wall Desk", 189.00, 0.66, 18.0)
        ],
        "Bookcases": [
            ("Industrial 5-Tier Bookshelf", 249.00, 0.75, 32.0),
            ("Modern Corner Bookcase Etagere", 189.00, 0.72, 26.0),
            ("Solid Pine Modular Wall Bookshelf", 329.00, 0.76, 40.0)
        ],
        "Tables": [
            ("Conference Room Table 8-Seater", 850.00, 0.78, 65.0),
            ("Mid-Century Round Dining/Bistro Table", 340.00, 0.73, 35.0),
            ("Solid Walnut Coffee Table", 260.00, 0.70, 25.0)
        ]
    },
    "Office Supplies": {
        "Binders": [
            ("Avery Heavy-Duty 3-Ring Binder 2-inch", 14.50, 0.45, 1.0),
            ("Wilson Jones Presentation Binder 1-inch", 9.99, 0.42, 0.8),
            ("Cardinal Locking Ring Binder 3-inch", 18.75, 0.48, 1.2)
        ],
        "Paper": [
            ("Hammermill Copy Paper 20lb (Case 10 Reams)", 52.00, 0.62, 7.0),
            ("HP Premium Multipurpose Paper 24lb (500 Sheets)", 13.50, 0.52, 2.0),
            ("Neenah Astrobrights Colored Cardstock 100pk", 16.99, 0.50, 1.5)
        ],
        "Storage": [
            ("Bankers Box Heavy-Duty Storage Box 12pk", 48.00, 0.58, 6.0),
            ("Iris USA 6-Drawer Rolling Storage Cart", 64.00, 0.64, 8.0),
            ("Lorell 2-Drawer Steel File Cabinet", 139.00, 0.70, 18.0)
        ],
        "Art & Writing": [
            ("Pilot G2 Premium Gel Pens 12pk Black", 16.50, 0.46, 0.5),
            ("Expo Low Odor Dry Erase Markers 8pk", 12.99, 0.44, 0.5),
            ("Sharpie Fine Point Permanent Markers 24pk", 21.00, 0.45, 0.6),
            ("Staedtler Drawing Pencil Set 12pk", 18.25, 0.48, 0.4)
        ],
        "Envelopes & Fasteners": [
            ("Columbian Self-Seal Security Envelopes 500pk", 28.50, 0.48, 2.0),
            ("Bostitch Heavy Duty Plier Stapler", 24.99, 0.50, 1.0),
            ("Swingline Desk Stapler + 5000 Staples Combo", 17.50, 0.45, 0.8)
        ]
    }
}

# Cross-sell affinities (market basket frequently bought together)
CROSS_SELL_RULES = {
    "Phones": [("Accessories", "Logitech MX Master 3S Mouse", 0.35), ("Accessories", "Sony WH-1000XM5 Headphones", 0.40)],
    "Laptops": [("Accessories", "Anker 575 USB-C Docking Station", 0.45), ("Accessories", "Keychron K2 Mechanical Keyboard", 0.35)],
    "Desks": [("Furniture", "Branch Ergonomic Mesh Chair", 0.42), ("Furniture", "Herman Miller Aeron Ergonomic Chair", 0.28)],
    "Binders": [("Office Supplies", "Hammermill Copy Paper 20lb (Case 10 Reams)", 0.50), ("Office Supplies", "Pilot G2 Premium Gel Pens 12pk Black", 0.38)],
    "Chairs": [("Furniture", "Jarvis Electric Standing Desk", 0.35)]
}

def generate_customers(num_customers=3500):
    customers = []
    for i in range(1, num_customers + 1):
        cust_id = f"CUST-{1000 + i}"
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        segment = random.choices(SEGMENTS, weights=SEGMENT_WEIGHTS, k=1)[0]
        # Assign customer home location
        reg = random.choice(list(GEOGRAPHY.keys()))
        st = random.choice(list(GEOGRAPHY[reg].keys()))
        ct = random.choice(GEOGRAPHY[reg][st])
        # Customer first acquisition date between 2023-01-01 and 2024-06-30
        start_day_offset = random.randint(0, 540)
        acq_date = datetime.date(2023, 1, 1) + datetime.timedelta(days=start_day_offset)
        # Power-law purchase propensity (repeat order count)
        propensity = random.paretovariate(2.2) # skewed towards 1.0 - 5.0
        customers.append({
            "customer_id": cust_id,
            "customer_name": name,
            "segment": segment,
            "region": reg,
            "state": st,
            "city": ct,
            "acq_date": acq_date,
            "propensity": propensity
        })
    return customers

def get_seasonality_factor(dt: datetime.date) -> float:
    month = dt.month
    # Monthly base multipliers
    multipliers = {
        1: 0.82,  # Jan post-holiday drop
        2: 0.86,  # Feb
        3: 1.02,  # Mar spring refresh
        4: 0.98,  # Apr
        5: 1.05,  # May Memorial Day
        6: 1.04,  # Jun
        7: 1.10,  # Jul Summer sales
        8: 1.18,  # Aug Back to School peak
        9: 1.12,  # Sep
        10: 1.15, # Oct Early holiday
        11: 1.55, # Nov Black Friday / Cyber Monday surge
        12: 1.68  # Dec Christmas / Year-end surge
    }
    base = multipliers[month]
    # YoY growth trend: ~12% per year
    year_factor = 1.0 + (dt.year - 2023) * 0.12
    # Weekend vs Weekday
    day_factor = 1.12 if dt.weekday() >= 5 else 0.96
    return base * year_factor * day_factor

def generate_orders(target_rows=50000):
    customers = generate_customers(num_customers=3500)
    
    start_date = datetime.date(2023, 1, 1)
    end_date = datetime.date(2025, 12, 31)
    total_days = (end_date - start_date).days + 1
    
    # Pre-flatten catalog
    product_pool = []
    for cat, subcats in CATALOG.items():
        for subcat, items in subcats.items():
            for item in items:
                product_pool.append({
                    "category": cat,
                    "sub_category": subcat,
                    "product": item[0],
                    "unit_price": item[1],
                    "cost_ratio": item[2],
                    "overhead": item[3]
                })

    orders = []
    order_num = 10001
    current_date = start_date
    
    # Build list of days with weight
    days = [start_date + datetime.timedelta(days=i) for i in range(total_days)]
    day_weights = [get_seasonality_factor(d) for d in days]
    total_weight = sum(day_weights)
    
    # Estimate base orders per day
    est_orders_per_day = target_rows / total_weight
    
    for d, w in zip(days, day_weights):
        # Number of orders on this day
        n_orders = max(15, int(random.gauss(est_orders_per_day * w, est_orders_per_day * w * 0.15)))
        for _ in range(n_orders):
            if len(orders) >= target_rows:
                break
            
            order_id = f"ORD-{order_num}"
            order_num += 1
            
            # Select customer (eligible if acquired on or before d)
            # Favor customers with higher propensity
            cust = random.choice(customers)
            if cust["acq_date"] > d:
                # If chosen customer wasn't acquired yet, either shift acq_date or pick one acquired
                cust = random.choice([c for c in customers[:1000] if c["acq_date"] <= d] or [cust])
            
            # Choose primary product
            prod = random.choice(product_pool)
            
            # Determine discount pattern:
            # Most orders have 0% to 15% discount.
            # Special promotions introduce 20%, 30%, 40%, 50%, 60% discounts.
            # When Furniture is discounted >= 20%, overhead + low margin causes severe loss!
            disc_roll = random.random()
            if disc_roll < 0.45:
                discount = 0.0
            elif disc_roll < 0.70:
                discount = random.choice([0.05, 0.10, 0.15])
            elif disc_roll < 0.88:
                discount = random.choice([0.20, 0.25, 0.30])
            elif disc_roll < 0.96:
                discount = random.choice([0.35, 0.40, 0.45])
            else:
                discount = random.choice([0.50, 0.60]) # Clearance sale
            
            # Quantity (1 to 8 units, weighted toward 1-3)
            quantity = random.choices([1, 2, 3, 4, 5, 6, 7, 8], weights=[0.42, 0.26, 0.15, 0.08, 0.04, 0.02, 0.02, 0.01], k=1)[0]
            
            unit_price = prod["unit_price"]
            cost_price = unit_price * prod["cost_ratio"]
            overhead = prod["overhead"]
            
            # Financials:
            # Gross Sales = quantity * unit_price
            # Discounted Sales = quantity * unit_price * (1 - discount)
            # Total Cost = quantity * (cost_price + overhead)
            # Realism: Furniture shipping / return overhead expands under heavy clearance
            if prod["category"] == "Furniture" and discount >= 0.20:
                extra_loss_factor = 1.0 + (discount - 0.20) * 1.5
                total_cost = (quantity * cost_price + overhead * quantity * extra_loss_factor)
            else:
                total_cost = quantity * (cost_price + overhead)
                
            net_sales = quantity * unit_price * (1.0 - discount)
            profit = round(net_sales - total_cost, 2)
            
            orders.append({
                "order_id": order_id,
                "order_date": d.strftime("%Y-%m-%d"),
                "customer_id": cust["customer_id"],
                "customer_name": cust["customer_name"],
                "segment": cust["segment"],
                "product": prod["product"],
                "category": prod["category"],
                "sub_category": prod["sub_category"],
                "region": cust["region"],
                "state": cust["state"],
                "city": cust["city"],
                "quantity": quantity,
                "unit_price": round(unit_price, 2),
                "discount": round(discount, 2),
                "profit": profit
            })
            
            # Check for cross-sell basket co-purchase (same order_id)
            if prod["sub_category"] in CROSS_SELL_RULES and random.random() < 0.35:
                cross_rule = random.choice(CROSS_SELL_RULES[prod["sub_category"]])
                addon_subcat, addon_prod_name, _ = cross_rule
                addon_prod = next((p for p in product_pool if p["product"] == addon_prod_name), None)
                if addon_prod:
                    addon_qty = random.choices([1, 2], weights=[0.8, 0.2], k=1)[0]
                    addon_disc = discount if random.random() < 0.6 else 0.0
                    addon_cost = addon_qty * (addon_prod["unit_price"] * addon_prod["cost_ratio"] + addon_prod["overhead"])
                    addon_sales = addon_qty * addon_prod["unit_price"] * (1.0 - addon_disc)
                    addon_profit = round(addon_sales - addon_cost, 2)
                    orders.append({
                        "order_id": order_id,
                        "order_date": d.strftime("%Y-%m-%d"),
                        "customer_id": cust["customer_id"],
                        "customer_name": cust["customer_name"],
                        "segment": cust["segment"],
                        "product": addon_prod["product"],
                        "category": addon_prod["category"],
                        "sub_category": addon_prod["sub_category"],
                        "region": cust["region"],
                        "state": cust["state"],
                        "city": cust["city"],
                        "quantity": addon_qty,
                        "unit_price": round(addon_prod["unit_price"], 2),
                        "discount": round(addon_disc, 2),
                        "profit": addon_profit
                    })
        if len(orders) >= target_rows:
            break

    # Trim to exactly target_rows or close
    orders = orders[:target_rows]
    print(f"Generated {len(orders)} clean base orders.")
    
    # Introduce controlled data quality anomalies for Phase 1 Data Cleaning to handle:
    # 1. Duplicates: ~250 duplicated records
    num_duplicates = 250
    dup_indices = random.sample(range(len(orders)), num_duplicates)
    for idx in dup_indices:
        orders.append(orders[idx].copy())
    print(f"Injected {num_duplicates} duplicate records.")

    # 2. Injected Missing Values (~120 nulls in city, ~80 nulls in discount, ~50 nulls in profit)
    for i in random.sample(range(len(orders)), 120):
        orders[i]["city"] = ""
    for i in random.sample(range(len(orders)), 80):
        orders[i]["discount"] = ""
    for i in random.sample(range(len(orders)), 50):
        orders[i]["profit"] = ""

    # 3. Injected String whitespace irregularities
    for i in random.sample(range(len(orders)), 150):
        orders[i]["category"] = f"  {orders[i]['category']}  "
    for i in random.sample(range(len(orders)), 100):
        orders[i]["region"] = f"{orders[i]['region']} "

    # 4. Injected Outliers (e.g. negative quantities or extreme values to be caught by cleaner)
    for i in random.sample(range(len(orders)), 25):
        orders[i]["quantity"] = -random.randint(1, 5) # Negative return quantity to flag/clean
    for i in random.sample(range(len(orders)), 10):
        orders[i]["quantity"] = 999 # Fat-finger outlier quantity

    # Shuffle dataset
    random.shuffle(orders)
    
    # Save to CSV
    fieldnames = [
        "order_id", "order_date", "customer_id", "customer_name", "segment",
        "product", "category", "sub_category", "region", "state", "city",
        "quantity", "unit_price", "discount", "profit"
    ]
    with open(RAW_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(orders)
        
    print(f"Successfully written {len(orders)} total raw records to: {RAW_FILE}")

if __name__ == "__main__":
    generate_orders(50000)
