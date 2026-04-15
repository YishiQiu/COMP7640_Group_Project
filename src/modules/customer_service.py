from db import get_connection


def get_all_customers():
    """Helper function for viewing current customers."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT customer_id, customer_name, contact_number, shipping_address
                FROM customers
                ORDER BY customer_id
                """
            )
            return cursor.fetchall()
    finally:
        connection.close()


def create_customer(customer_name, contact_number, shipping_address, email=None):
    """Insert a new customer and return the new id."""
    if email is not None:
        email = email.strip() or None

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO customers (customer_name, contact_number, shipping_address, email, created_at)
                VALUES (%s, %s, %s, %s, NOW())
                """,
                (customer_name.strip(), contact_number.strip(), shipping_address.strip(), email),
            )
            connection.commit()
            return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def prompt_create_customer():
    """Interactive wrapper for customer creation."""
    customer_name = input("Customer name: ").strip()
    contact_number = input("Contact number: ").strip()
    shipping_address = input("Shipping address: ").strip()
    email = input("Email (optional): ").strip() or None

    if not customer_name or not contact_number or not shipping_address:
        print("Customer name, contact number, and shipping address are required.")
        return

    try:
        customer_id = create_customer(customer_name, contact_number, shipping_address, email)
        print(f"Customer created successfully with customer_id={customer_id}.")
    except Exception as error:
        print(f"Error creating customer: {error}")
