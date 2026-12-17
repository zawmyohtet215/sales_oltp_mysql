import random
from datetime import datetime, timedelta
from decimal import Decimal
import mysql.connector
from faker import Faker
import os
from dotenv import load_dotenv
import json

fake = Faker()

load_dotenv()


def get_db_config():
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "retail_oltp"),
    }


def get_connection():
    config = get_db_config()
    if not config["password"]:
        raise ValueError("DB_PASSWORD is missing in .env file.")
    return mysql.connector.connect(**config)


def seed_initial_master_data(cursor):
    """Categories, Stores, Products နှင့် Initial Customers များ မရှိသေးပါက ထည့်သွင်းခြင်း"""
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        categories = [
            ("Electronics",),
            ("Groceries",),
            ("Apparel",),
            ("Home & Kitchen",),
            ("Health & Beauty",),
        ]
        cursor.executemany(
            "INSERT INTO categories (category_name) VALUES (%s)", categories
        )
        print("Inserted initial categories.")

    cursor.execute("SELECT COUNT(*) FROM stores")
    if cursor.fetchone()[0] == 0:
        stores = [
            ("Downtown Flagship", "Yangon", "Lower Myanmar"),
            ("Mandalay Central", "Mandalay", "Upper Myanmar"),
            ("Naypyidaw Plaza", "Naypyidaw", "Central Myanmar"),
            ("Taunggyi Hill", "Taunggyi", "Shan State"),
            ("Mawlamyine Riverside", "Mawlamyine", "Mon State"),
        ]
        cursor.executemany(
            "INSERT INTO stores (store_name, city, region) VALUES (%s, %s, %s)",
            stores,
        )
        print("Inserted initial stores.")

    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT category_id FROM categories")
        cat_ids = [row[0] for row in cursor.fetchall()]
        products = []
        for i in range(1, 101):  # Create 100 products
            cost = round(random.uniform(5.0, 200.0), 2)
            price = round(cost * random.uniform(1.2, 1.8), 2)
            products.append((
                f"SKU-{1000+i}",
                f"{fake.word().capitalize()} {fake.word().capitalize()} {i}",
                random.choice(cat_ids),
                price,
                cost,
            ))
        cursor.executemany(
            """INSERT INTO products (sku, product_name, category_id, unit_price, cost_price) 
               VALUES (%s, %s, %s, %s, %s)""",
            products,
        )
        print("Inserted 100 initial products.")

    cursor.execute("SELECT COUNT(*) FROM customers")
    if cursor.fetchone()[0] == 0:
        add_new_customers(cursor, count=200)


def add_new_customers(cursor, count=10):
    """Insert new customers"""
    tiers = ["Bronze", "Silver", "Gold", "Platinum"]
    customers = []
    for _ in range(count):
        customers.append((
            fake.first_name(),
            fake.last_name(),
            fake.unique.email(),
            fake.phone_number()[:20],
            fake.city(),
            random.choices(tiers, weights=[60, 25, 10, 5])[0],
        ))
    cursor.executemany(
        """INSERT INTO customers (first_name, last_name, email, phone, city, loyalty_tier) 
           VALUES (%s, %s, %s, %s, %s, %s)""",
        customers,
    )
    print(f"Added {count} new customers.")


def simulate_master_data_updates(cursor):
    """Change products' prices to test Updates in Incremental Load"""
    cursor.execute(
        "SELECT product_id, unit_price FROM products ORDER BY RAND() LIMIT 3"
    )
    for prod_id, old_price in cursor.fetchall():
        new_price = round(float(old_price) * random.uniform(0.95, 1.10), 2)
        cursor.execute(
            "UPDATE products SET unit_price = %s WHERE product_id = %s",
            (new_price, prod_id),
        )
    print("Updated prices for 3 random products (simulating SCD/CDC).")


def simulate_previous_order_updates(cursor):
    """Changes order updates"""
    cursor.execute(
        "SELECT order_id FROM orders WHERE order_status = 'PENDING' LIMIT 15"
    )
    pending_orders = [row[0] for row in cursor.fetchall()]
    for oid in pending_orders:
        new_status = random.choices(
            ["COMPLETED", "CANCELLED"], weights=[85, 15]
        )[0]
        cursor.execute(
            "UPDATE orders SET order_status = %s WHERE order_id = %s",
            (new_status, oid),
        )
    if pending_orders:
        print(
            f"Updated {len(pending_orders)} pending orders to COMPLETED/CANCELLED."
        )


def generate_daily_sales(cursor, target_date=None):
    """Generate orders between 500 and 1,000"""
    if target_date is None:
        target_date = datetime.now()

    # Query valid ids (Referential Integrity)
    cursor.execute("SELECT customer_id FROM customers")
    customer_ids = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT store_id FROM stores")
    store_ids = [row[0] for row in cursor.fetchall()]

    cursor.execute(
        "SELECT product_id, unit_price FROM products WHERE is_active = TRUE"
    )
    products = cursor.fetchall()

    target_item_rows = random.randint(500, 1000)
    current_item_rows = 0
    orders_created = 0

    payment_methods = ["CASH", "CREDIT_CARD", "MOBILE_WALLET", "BANK_TRANSFER"]
    statuses = ["COMPLETED", "PENDING"]

    while current_item_rows < target_item_rows:
        cust_id = random.choice(customer_ids)
        store_id = random.choice(store_ids)
        # Set up different times
        order_time = target_date.replace(
            hour=random.randint(8, 21),
            minute=random.randint(0, 59),
            second=random.randint(0, 59),
        )
        status = random.choices(statuses, weights=[90, 10])[0]
        pay_method = random.choice(payment_methods)

        # 1. Insert Order Header (total_amount is 0.00 first)
        cursor.execute(
            """INSERT INTO orders (customer_id, store_id, order_date, order_status, payment_method, total_amount, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, 0.00, %s, %s)""",
            (
                cust_id,
                store_id,
                order_time,
                status,
                pay_method,
                order_time,
                order_time,
            ),
        )
        order_id = cursor.lastrowid

        # 2. Insert Order Items (1 to 5 products per order))
        num_items = random.randint(1, 5)
        selected_products = random.sample(products, num_items)
        order_total = Decimal("0.00")

        for prod_id, unit_price in selected_products:
            qty = random.randint(1, 4)
            discount = Decimal(
                str(round(random.choice([0, 0, 0, 1.5, 5.0]), 2))
            )
            subtotal = (Decimal(str(unit_price)) * qty) - discount
            if subtotal < 0:
                subtotal = Decimal("0.00")

            cursor.execute(
                """INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount, subtotal, created_at, updated_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    order_id,
                    prod_id,
                    qty,
                    unit_price,
                    discount,
                    subtotal,
                    order_time,
                    order_time,
                ),
            )
            order_total += subtotal
            current_item_rows += 1

        # 3. Update total_amount of the order (Data Consistency)
        cursor.execute(
            "UPDATE orders SET total_amount = %s, updated_at = %s WHERE order_id = %s",
            (order_total, order_time, order_id),
        )
        orders_created += 1

    print(
        f"[{target_date.strftime('%Y-%m-%d')}] Generated {orders_created} orders with {current_item_rows} order items."
    )

def run_daily_job(target_date: datetime | None=None):
    run_date = target_date or datetime.now()
    conn = get_connection()
    print("DB connection has been created...")
    cursor = conn.cursor()
    print("DB cursor has been created...")
    try:
        seed_initial_master_data(cursor)
        add_new_customers(cursor, count=random.randint(5, 15))
        simulate_master_data_updates(cursor)
        simulate_previous_order_updates(cursor)

        # Generate sales data for current date (Change target_date if you want backfill)
        generate_daily_sales(cursor, target_date=run_date)

        conn.commit()
        print("Daily batch data generation committed successfully!")
    except Exception as e:
        conn.rollback()
        print(f"Error occurred: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

def lambda_handler(event, context):
    target_date = None
    if isinstance(event, dict) and event.get("target_date"):
        target_date = datetime.fromisoformat(str(event["target_date"]))

    result = run_daily_job(target_date=target_date)
    return {
        "statusCode": 200,
        "body": json.dumps(result),
    }


if __name__ == "__main__":
    # local testing
    run_daily_job()