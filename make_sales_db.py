import random
import sqlite3
from datetime import date, timedelta

random.seed(42)

PRODUCTS = [
    ("Milk 1L", "Dairy", 6.5),
    ("Cheddar Cheese 200g", "Dairy", 14.0),
    ("Arabic Bread", "Bakery", 3.0),
    ("Croissant", "Bakery", 4.5),
    ("Chicken Breast 1kg", "Meat", 32.0),
    ("Basmati Rice 5kg", "Grocery", 45.0),
    ("Dates 500g", "Grocery", 25.0),
    ("Orange Juice 1L", "Beverages", 9.0),
    ("Water 6x1.5L", "Beverages", 12.0),
    ("Headphones", "Electronics", 149.0),
]
STORES = ["Dubai Marina", "Deira", "Al Barsha", "JLT"]

conn = sqlite3.connect("data/sales.db")
conn.execute("DROP TABLE IF EXISTS sales")
conn.execute("""
    CREATE TABLE sales (
        sale_date TEXT,
        store TEXT,
        product TEXT,
        category TEXT,
        quantity INTEGER,
        unit_price REAL
    )
""")

start = date(2026, 10, 1)
rows = []
for day in range(61):
    d = start + timedelta(days=day)
    for _ in range(10):
        product, category, price = random.choice(PRODUCTS)
        rows.append((d.isoformat(), random.choice(STORES), product, category,
                     random.randint(1, 20), price))

conn.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?)", rows)
conn.commit()
conn.close()
print(f"Created data/sales.db with {len(rows)} rows")