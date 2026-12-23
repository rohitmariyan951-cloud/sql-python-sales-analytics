"""Generate a reproducible synthetic retail dataset and load it into SQLite."""

from __future__ import annotations

import csv
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "sales.db"
CSV_PATH = DATA_DIR / "orders.csv"

CATEGORIES = {
    "Electronics": (1800, 14500),
    "Apparel": (450, 3200),
    "Home & Kitchen": (600, 5400),
    "Books": (220, 1100),
    "Accessories": (280, 1900),
}
CITIES = ["Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Kochi", "Pune"]
PAYMENTS = ["UPI", "Card", "Net Banking", "Cash on Delivery"]
STATUS_CHOICES = [("Completed", 0.84), ("Returned", 0.09), ("Cancelled", 0.07)]


def weighted_choice(rng: random.Random, options: list[tuple[str, float]]) -> str:
    roll = rng.random()
    acc = 0.0
    for label, weight in options:
        acc += weight
        if roll <= acc:
            return label
    return options[-1][0]


def generate_orders(count: int = 500, seed: int = 42) -> list[dict[str, object]]:
    rng = random.Random(seed)
    start = date(2026, 1, 1)
    customers = [f"CUST-{i:03d}" for i in range(1, 76)]
    rows: list[dict[str, object]] = []

    for order_num in range(1, count + 1):
        category = rng.choice(list(CATEGORIES.keys()))
        lo, hi = CATEGORIES[category]
        unit_price = round(rng.uniform(lo, hi), 2)
        quantity = rng.randint(1, 3)
        order_date = start + timedelta(days=rng.randint(0, 330))
        status = weighted_choice(rng, STATUS_CHOICES)
        rows.append(
            {
                "order_id": f"ORD-{order_num:04d}",
                "order_date": order_date.isoformat(),
                "customer_id": rng.choice(customers),
                "city": rng.choice(CITIES),
                "category": category,
                "payment_method": rng.choice(PAYMENTS),
                "quantity": quantity,
                "unit_price": unit_price,
                "total_amount": round(unit_price * quantity, 2),
                "status": status,
            }
        )
    return rows


def save_outputs(rows: list[dict[str, object]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    fieldnames = list(rows[0].keys())
    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                order_date TEXT NOT NULL,
                customer_id TEXT NOT NULL,
                city TEXT NOT NULL,
                category TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        conn.executemany(
            """
            INSERT INTO orders VALUES (
                :order_id, :order_date, :customer_id, :city, :category,
                :payment_method, :quantity, :unit_price, :total_amount, :status
            )
            """,
            rows,
        )
        conn.commit()


if __name__ == "__main__":
    orders = generate_orders(count=500, seed=42)
    save_outputs(orders)
    print(f"Generated {len(orders)} synthetic orders -> {CSV_PATH.name} and {DB_PATH.name}")
