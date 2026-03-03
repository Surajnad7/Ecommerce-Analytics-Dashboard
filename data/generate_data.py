"""
E-Commerce Synthetic Data Generator
====================================
Generates a realistic 3-year e-commerce dataset (2023-2025) stored in SQLite.

Tables created:
  - customers   (5 000 records)
  - products    (75 records across 5 categories)
  - orders      (~20-30 k depending on random seed)
  - order_items (~50-70 k)
  - web_events  (~60-100 k)

Data realism features:
  • Seasonal sales spikes (Q4 holiday, summer bump)
  • Customer lifecycle: acquisition → repeat → churn
  • Power-law spending distribution (few whales, many light buyers)
  • Realistic discount patterns and order statuses
  • Geographic distribution across 40 US metro areas
"""

import os
import sqlite3
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

np.random.seed(42)

# ── Configuration ──────────────────────────────────────────────────────
NUM_CUSTOMERS = 5_000
NUM_PRODUCTS = 75
DATE_START = "2023-01-01"
DATE_END = "2025-12-31"
DB_PATH = Path(__file__).resolve().parent / "ecommerce.db"


# ── Helpers ────────────────────────────────────────────────────────────
FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
    "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
    "Joseph", "Jessica", "Thomas", "Sarah", "Christopher", "Karen",
    "Charles", "Lisa", "Daniel", "Nancy", "Matthew", "Betty", "Anthony",
    "Margaret", "Mark", "Sandra", "Donald", "Ashley", "Steven", "Kimberly",
    "Paul", "Emily", "Andrew", "Donna", "Joshua", "Michelle", "Kenneth",
    "Carol", "Kevin", "Amanda", "Brian", "Dorothy", "George", "Melissa",
    "Timothy", "Deborah", "Ronald", "Stephanie", "Edward", "Rebecca",
    "Jason", "Sharon", "Jeffrey", "Laura", "Ryan", "Cynthia", "Jacob",
    "Kathleen", "Gary", "Amy", "Nicholas", "Angela", "Eric", "Shirley",
    "Jonathan", "Anna", "Stephen", "Brenda", "Larry", "Pamela", "Justin",
    "Emma", "Scott", "Nicole", "Brandon", "Helen", "Benjamin", "Samantha",
    "Samuel", "Katherine", "Raymond", "Christine", "Gregory", "Debra",
    "Frank", "Rachel", "Alexander", "Carolyn", "Patrick", "Janet", "Jack",
    "Catherine",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
    "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark",
    "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King",
    "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores", "Green",
    "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts",
]

CITIES_STATES = [
    ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"),
    ("Houston", "TX"), ("Phoenix", "AZ"), ("Philadelphia", "PA"),
    ("San Antonio", "TX"), ("San Diego", "CA"), ("Dallas", "TX"),
    ("San Jose", "CA"), ("Austin", "TX"), ("Jacksonville", "FL"),
    ("Fort Worth", "TX"), ("Columbus", "OH"), ("Charlotte", "NC"),
    ("Indianapolis", "IN"), ("San Francisco", "CA"), ("Seattle", "WA"),
    ("Denver", "CO"), ("Nashville", "TN"), ("Portland", "OR"),
    ("Las Vegas", "NV"), ("Memphis", "TN"), ("Louisville", "KY"),
    ("Baltimore", "MD"), ("Milwaukee", "WI"), ("Albuquerque", "NM"),
    ("Tucson", "AZ"), ("Fresno", "CA"), ("Sacramento", "CA"),
    ("Mesa", "AZ"), ("Kansas City", "MO"), ("Atlanta", "GA"),
    ("Omaha", "NE"), ("Raleigh", "NC"), ("Miami", "FL"),
    ("Minneapolis", "MN"), ("Tampa", "FL"), ("New Orleans", "LA"),
    ("Cleveland", "OH"),
]

CHANNELS = ["Organic Search", "Paid Search", "Social Media",
            "Email", "Referral", "Direct"]
CHANNEL_WEIGHTS = [0.30, 0.20, 0.18, 0.15, 0.10, 0.07]

PRODUCT_CATEGORIES = {
    "Electronics": {
        "subcategories": ["Smartphones", "Laptops", "Tablets",
                          "Headphones", "Cameras", "Smartwatches"],
        "price_range": (29.99, 1499.99),
        "margin_range": (0.15, 0.35),
    },
    "Clothing": {
        "subcategories": ["T-Shirts", "Jeans", "Dresses",
                          "Jackets", "Shoes", "Accessories"],
        "price_range": (14.99, 299.99),
        "margin_range": (0.45, 0.70),
    },
    "Home & Kitchen": {
        "subcategories": ["Furniture", "Kitchenware", "Decor",
                          "Bedding", "Storage", "Lighting"],
        "price_range": (9.99, 599.99),
        "margin_range": (0.30, 0.55),
    },
    "Books": {
        "subcategories": ["Fiction", "Non-Fiction", "Technical",
                          "Self-Help", "Children"],
        "price_range": (7.99, 49.99),
        "margin_range": (0.35, 0.55),
    },
    "Sports & Outdoors": {
        "subcategories": ["Fitness", "Camping", "Cycling",
                          "Running", "Team Sports"],
        "price_range": (12.99, 499.99),
        "margin_range": (0.25, 0.50),
    },
}

ADJECTIVES = ["Premium", "Classic", "Ultra", "Pro", "Essential",
              "Elite", "Eco", "Deluxe", "Compact", "Advanced"]


# ── Generators ─────────────────────────────────────────────────────────
def generate_customers(n: int = NUM_CUSTOMERS) -> pd.DataFrame:
    """Create customer records with realistic demographics & signup curve."""
    start = pd.Timestamp(DATE_START)
    end = pd.Timestamp(DATE_END)
    days_range = (end - start).days

    # Beta(2,3) skews signups earlier (existing customer base) with growth tail
    signup_offsets = np.random.beta(2, 3, n) * days_range
    signup_dates = [start + timedelta(days=int(d)) for d in signup_offsets]

    records = []
    for i in range(n):
        city, state = CITIES_STATES[np.random.randint(len(CITIES_STATES))]
        first = np.random.choice(FIRST_NAMES)
        last = np.random.choice(LAST_NAMES)
        records.append({
            "customer_id": i + 1,
            "first_name": first,
            "last_name": last,
            "email": f"{first.lower()}.{last.lower()}{i}@email.com",
            "city": city,
            "state": state,
            "signup_date": signup_dates[i].strftime("%Y-%m-%d"),
            "acquisition_channel": np.random.choice(
                CHANNELS, p=CHANNEL_WEIGHTS
            ),
            "age": int(np.clip(np.random.normal(35, 12), 18, 75)),
        })

    return pd.DataFrame(records)


def generate_products(n: int = NUM_PRODUCTS) -> pd.DataFrame:
    """Create product catalog across 5 categories with realistic pricing."""
    cat_list = list(PRODUCT_CATEGORIES.keys())
    records = []

    for i in range(n):
        cat = cat_list[i % len(cat_list)]
        info = PRODUCT_CATEGORIES[cat]
        subcat = np.random.choice(info["subcategories"])
        adj = np.random.choice(ADJECTIVES)
        price = round(np.random.uniform(*info["price_range"]), 2)
        margin = np.random.uniform(*info["margin_range"])
        cost = round(price * (1 - margin), 2)

        records.append({
            "product_id": i + 1,
            "product_name": f"{adj} {subcat.rstrip('s')} "
                            f"{chr(65 + i % 26)}{i // 26 + 1}",
            "category": cat,
            "subcategory": subcat,
            "unit_price": price,
            "unit_cost": cost,
        })

    return pd.DataFrame(records)


def generate_orders_and_items(
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate orders with seasonal patterns and customer lifecycle."""
    start = pd.Timestamp(DATE_START)
    end = pd.Timestamp(DATE_END)

    orders, items = [], []
    order_id, item_id = 1, 1

    statuses = (["completed"] * 7
                + ["shipped", "processing", "cancelled", "refunded"])

    for _, cust in customers_df.iterrows():
        signup = pd.Timestamp(cust["signup_date"])
        if signup > end:
            continue

        # Power-law: few heavy buyers, many light buyers
        base_freq = min(np.random.exponential(0.8), 4.0)
        current = signup + timedelta(days=np.random.randint(0, 7))

        while current <= end:
            month = current.month
            # Seasonal multipliers
            seasonal = {11: 1.8, 12: 1.8, 1: 0.7, 6: 1.2, 7: 1.2}.get(
                month, 1.0
            )

            if np.random.random() < base_freq * seasonal * 0.35:
                n_items = np.random.choice(
                    [1, 2, 3, 4, 5], p=[0.40, 0.30, 0.15, 0.10, 0.05]
                )
                total_amount = 0.0
                total_discount = 0.0

                for _, prod in products_df.sample(n_items).iterrows():
                    qty = np.random.choice([1, 2, 3], p=[0.70, 0.20, 0.10])
                    disc = np.random.choice(
                        [0, 0, 0, 0, 0.05, 0.10, 0.15, 0.20, 0.25]
                    )
                    line_total = round(prod["unit_price"] * qty * (1 - disc), 2)
                    line_disc = round(prod["unit_price"] * qty * disc, 2)

                    items.append({
                        "order_item_id": item_id,
                        "order_id": order_id,
                        "product_id": prod["product_id"],
                        "quantity": qty,
                        "unit_price": prod["unit_price"],
                        "discount_pct": round(disc, 2),
                        "line_total": line_total,
                    })
                    item_id += 1
                    total_amount += line_total
                    total_discount += line_disc

                orders.append({
                    "order_id": order_id,
                    "customer_id": cust["customer_id"],
                    "order_date": current.strftime("%Y-%m-%d"),
                    "status": np.random.choice(statuses),
                    "total_amount": round(total_amount, 2),
                    "discount_amount": round(total_discount, 2),
                })
                order_id += 1

            gap = max(1, int(np.random.exponential(15 / max(base_freq, 0.1))))
            current += timedelta(days=gap)

    return pd.DataFrame(orders), pd.DataFrame(items)


def generate_web_events(customers_df: pd.DataFrame) -> pd.DataFrame:
    """Generate web funnel events (page_view → purchase)."""
    end = pd.Timestamp(DATE_END)
    event_types = [
        "page_view", "product_view", "add_to_cart",
        "begin_checkout", "purchase",
    ]
    pages = ["/", "/products", "/product-detail",
             "/cart", "/checkout"]

    events = []
    event_id, session_id = 1, 1

    for _, cust in customers_df.iterrows():
        signup = pd.Timestamp(cust["signup_date"])
        if signup > end:
            continue

        n_sessions = np.random.poisson(12)
        for _ in range(n_sessions):
            day_offset = np.random.randint(0, max(1, (end - signup).days))
            session_date = signup + timedelta(days=day_offset)
            if session_date > end:
                continue

            depth = np.random.choice(
                [1, 2, 3, 4, 5], p=[0.30, 0.25, 0.20, 0.15, 0.10]
            )
            for step in range(depth):
                events.append({
                    "event_id": event_id,
                    "session_id": session_id,
                    "customer_id": cust["customer_id"],
                    "event_type": event_types[step],
                    "event_date": session_date.strftime("%Y-%m-%d"),
                    "page_url": pages[step],
                })
                event_id += 1
            session_id += 1

    return pd.DataFrame(events)


# ── Database Builder ───────────────────────────────────────────────────
def build_database(db_path: Path = DB_PATH) -> None:
    """Orchestrate data generation and write to SQLite."""
    print("⏳  Generating customers …")
    customers = generate_customers()

    print("⏳  Generating products …")
    products = generate_products()

    print("⏳  Generating orders & line items …")
    orders, order_items = generate_orders_and_items(customers, products)

    print("⏳  Generating web events …")
    web_events = generate_web_events(customers)

    if db_path.exists():
        os.remove(db_path)

    print(f"💾  Writing database → {db_path}")
    conn = sqlite3.connect(db_path)

    customers.to_sql("customers", conn, index=False, if_exists="replace")
    products.to_sql("products", conn, index=False, if_exists="replace")
    orders.to_sql("orders", conn, index=False, if_exists="replace")
    order_items.to_sql("order_items", conn, index=False, if_exists="replace")
    web_events.to_sql("web_events", conn, index=False, if_exists="replace")

    # ── Indexes for query performance ──
    conn.executescript("""
        CREATE INDEX IF NOT EXISTS idx_orders_customer  ON orders(customer_id);
        CREATE INDEX IF NOT EXISTS idx_orders_date      ON orders(order_date);
        CREATE INDEX IF NOT EXISTS idx_orders_status    ON orders(status);
        CREATE INDEX IF NOT EXISTS idx_items_order      ON order_items(order_id);
        CREATE INDEX IF NOT EXISTS idx_items_product    ON order_items(product_id);
        CREATE INDEX IF NOT EXISTS idx_events_customer  ON web_events(customer_id);
        CREATE INDEX IF NOT EXISTS idx_events_session   ON web_events(session_id);
        CREATE INDEX IF NOT EXISTS idx_events_date      ON web_events(event_date);
    """)
    conn.commit()

    # ── Summary ──
    completed_rev = orders.loc[
        orders["status"] == "completed", "total_amount"
    ].sum()

    print("\n" + "=" * 50)
    print("  DATA GENERATION COMPLETE")
    print("=" * 50)
    print(f"  Customers:    {len(customers):>8,}")
    print(f"  Products:     {len(products):>8,}")
    print(f"  Orders:       {len(orders):>8,}")
    print(f"  Order Items:  {len(order_items):>8,}")
    print(f"  Web Events:   {len(web_events):>8,}")
    print(f"  Date Range:   {DATE_START}  →  {DATE_END}")
    print(f"  Revenue:      ${completed_rev:>12,.2f}")
    print("=" * 50)

    conn.close()


if __name__ == "__main__":
    build_database()
