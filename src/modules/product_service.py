import pymysql

from db import get_connection


def get_all_products():
    """Basic required functionality: browse all products."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.product_id,
                       p.product_name,
                       p.listed_price,
                       p.stock_quantity,
                       p.tag1,
                       p.tag2,
                       p.tag3,
                       v.business_name
                FROM products p
                JOIN vendors v ON p.vendor_id = v.vendor_id
                ORDER BY p.product_id
                """
            )
            return cursor.fetchall()
    finally:
        connection.close()


def get_products_by_vendor(vendor_id):
    """Browse products offered by a specific vendor."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT p.product_id,
                       p.product_name,
                       p.listed_price,
                       p.stock_quantity,
                       p.tag1,
                       p.tag2,
                       p.tag3,
                       p.description,
                       v.business_name
                FROM products p
                JOIN vendors v ON p.vendor_id = v.vendor_id
                WHERE p.vendor_id = %s
                ORDER BY p.product_id
                """,
                (vendor_id,),
            )
            return cursor.fetchall()
    finally:
        connection.close()


def search_products_by_keyword(keyword):
    """
    Required functionality:
    Search products where the keyword matches any part of the
    product name or any of the three tags.
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            like_pattern = f"%{keyword}%"
            cursor.execute(
                """
                SELECT product_id, product_name, listed_price, stock_quantity, tag1, tag2, tag3
                FROM products
                WHERE product_name LIKE %s
                   OR tag1 LIKE %s
                   OR tag2 LIKE %s
                   OR tag3 LIKE %s
                ORDER BY product_id
                """,
                (like_pattern, like_pattern, like_pattern, like_pattern),
            )
            return cursor.fetchall()
    finally:
        connection.close()


def create_product():
    """Interactive product creation for a vendor."""
    connection = get_connection()

    try:
        print("\n--- Add New Product ---")

        vendor_id_input = input("Vendor ID: ").strip()
        product_name = input("Product Name: ").strip()
        price_input = input("Price: ").strip()
        stock_input = input("Stock Quantity: ").strip()
        tags_input = input("Tags (comma separated, max 3): ").strip()
        description = input("Description (optional): ").strip() or None

        if not product_name:
            print("Product name is required.")
            return

        try:
            vendor_id = int(vendor_id_input)
        except ValueError:
            print("Vendor ID must be a valid integer.")
            return

        try:
            listed_price = float(price_input)
        except ValueError:
            print("Price must be a valid number.")
            return

        if listed_price < 0:
            print("Price cannot be negative.")
            return

        try:
            stock_quantity = int(stock_input)
        except ValueError:
            print("Stock quantity must be a valid integer.")
            return

        if stock_quantity < 0:
            print("Stock quantity cannot be negative.")
            return

        tag1 = None
        tag2 = None
        tag3 = None
        if tags_input:
            tags = [tag.strip() for tag in tags_input.split(",") if tag.strip()]
            if len(tags) > 3:
                print("A maximum of 3 tags are allowed.")
                return

            if len(tags) >= 1:
                tag1 = tags[0]
            if len(tags) >= 2:
                tag2 = tags[1]
            if len(tags) >= 3:
                tag3 = tags[2]

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT vendor_id FROM vendors WHERE vendor_id = %s",
                (vendor_id,),
            )
            if not cursor.fetchone():
                print(f"Vendor with ID {vendor_id} not found.")
                return

            cursor.execute(
                """
                INSERT INTO products (
                    vendor_id, product_name, listed_price, stock_quantity,
                    tag1, tag2, tag3, description
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (vendor_id, product_name, listed_price, stock_quantity, tag1, tag2, tag3, description),
            )
            connection.commit()
            print(f"Product created successfully with product_id={cursor.lastrowid}.")
    except pymysql.Error as error:
        connection.rollback()
        print(f"Database error occurred: {error}")
    finally:
        connection.close()
