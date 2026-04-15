from decimal import Decimal

from db import get_connection
from modules.transaction_service import sync_transactions_for_order


def get_all_orders():
    """Helper function for viewing all orders."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT o.order_id,
                       c.customer_name,
                       o.order_date,
                       o.total_price,
                       o.status,
                       o.remarks
                FROM orders o
                JOIN customers c ON o.customer_id = c.customer_id
                ORDER BY o.order_id
                """
            )
            return cursor.fetchall()
    finally:
        connection.close()


def _recalculate_order_total(cursor, order_id):
    cursor.execute(
        "SELECT COALESCE(SUM(line_total), 0) AS new_total FROM order_items WHERE order_id = %s",
        (order_id,),
    )
    result = cursor.fetchone()
    return result["new_total"] if result else Decimal("0.00")


def place_order():
    """Interactively place a new order."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            try:
                customer_id = int(input("Enter customer ID: ").strip())
            except ValueError:
                print("Customer ID must be a valid integer.")
                return

            cursor.execute(
                "SELECT customer_id FROM customers WHERE customer_id = %s",
                (customer_id,),
            )
            if not cursor.fetchone():
                print("Customer not found.")
                return

            order_items_map = {}
            total_price = Decimal("0.00")

            print("Enter product IDs one by one. Type 'done' when finished.")
            while True:
                product_input = input("Product ID: ").strip()
                if product_input.lower() == "done":
                    break

                try:
                    product_id = int(product_input)
                    quantity = int(input("Quantity: ").strip())
                except ValueError:
                    print("Product ID and quantity must be valid integers.")
                    continue

                if quantity <= 0:
                    print("Quantity must be greater than 0.")
                    continue

                cursor.execute(
                    """
                    SELECT product_name, listed_price, stock_quantity
                    FROM products
                    WHERE product_id = %s
                    """,
                    (product_id,),
                )
                product = cursor.fetchone()
                if not product:
                    print("Product not found.")
                    continue

                existing_quantity = order_items_map.get(product_id, {}).get("quantity", 0)
                requested_quantity = existing_quantity + quantity
                if product["stock_quantity"] < requested_quantity:
                    print(f"Insufficient stock. Available: {product['stock_quantity']}")
                    continue

                order_items_map[product_id] = {
                    "product_name": product["product_name"],
                    "quantity": requested_quantity,
                    "unit_price": product["listed_price"],
                }
                print(
                    f"Added {requested_quantity} x {product['product_name']} "
                    f"at {product['listed_price']} each."
                )

            if not order_items_map:
                print("No items added. Order cancelled.")
                return

            for item in order_items_map.values():
                total_price += item["unit_price"] * item["quantity"]

            cursor.execute(
                """
                INSERT INTO orders (customer_id, total_price, status, remarks)
                VALUES (%s, %s, 'PENDING', %s)
                """,
                (customer_id, total_price, "Created from CLI"),
            )
            order_id = cursor.lastrowid

            for product_id, item in order_items_map.items():
                line_total = item["unit_price"] * item["quantity"]
                cursor.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, quantity, unit_price, line_total)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (order_id, product_id, item["quantity"], item["unit_price"], line_total),
                )
                cursor.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity - %s
                    WHERE product_id = %s
                    """,
                    (item["quantity"], product_id),
                )

            sync_transactions_for_order(order_id, connection=connection)
            connection.commit()
            print(f"Order {order_id} placed successfully. Total price: {total_price}")
    except ValueError as error:
        connection.rollback()
        print(error)
    except Exception as error:
        connection.rollback()
        print(f"Error placing order: {error}")
    finally:
        connection.close()


def modify_order():
    """Interactively modify an order before shipping."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            try:
                order_id = int(input("Enter order ID: ").strip())
            except ValueError:
                print("Order ID must be a valid integer.")
                return

            cursor.execute(
                "SELECT status FROM orders WHERE order_id = %s",
                (order_id,),
            )
            order = cursor.fetchone()
            if not order:
                print("Order not found.")
                return

            if order["status"] in {"SHIPPED", "COMPLETED"}:
                print("Cannot modify an order that has already entered shipping/completion.")
                return

            if order["status"] == "CANCELLED":
                print("This order is already cancelled.")
                return

            print("1. Remove a product from the order")
            print("2. Cancel the whole order")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                try:
                    product_id = int(input("Enter product ID to remove: ").strip())
                except ValueError:
                    print("Product ID must be a valid integer.")
                    return

                cursor.execute(
                    """
                    SELECT quantity, unit_price, line_total
                    FROM order_items
                    WHERE order_id = %s AND product_id = %s
                    """,
                    (order_id, product_id),
                )
                item = cursor.fetchone()
                if not item:
                    print("That product is not in the selected order.")
                    return

                cursor.execute(
                    "DELETE FROM order_items WHERE order_id = %s AND product_id = %s",
                    (order_id, product_id),
                )
                cursor.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity + %s
                    WHERE product_id = %s
                    """,
                    (item["quantity"], product_id),
                )

                new_total = _recalculate_order_total(cursor, order_id)
                if new_total == 0:
                    cursor.execute(
                        """
                        UPDATE orders
                        SET total_price = 0,
                            status = 'CANCELLED',
                            remarks = 'Cancelled because all items were removed'
                        WHERE order_id = %s
                        """,
                        (order_id,),
                    )
                else:
                    cursor.execute(
                        """
                        UPDATE orders
                        SET total_price = %s,
                            remarks = 'Order updated from CLI'
                        WHERE order_id = %s
                        """,
                        (new_total, order_id),
                    )

                sync_transactions_for_order(order_id, connection=connection)
                connection.commit()
                print(f"Order updated successfully. New total: {new_total}")
            elif choice == "2":
                cursor.execute(
                    "SELECT product_id, quantity FROM order_items WHERE order_id = %s",
                    (order_id,),
                )
                items = cursor.fetchall()

                for item in items:
                    cursor.execute(
                        """
                        UPDATE products
                        SET stock_quantity = stock_quantity + %s
                        WHERE product_id = %s
                        """,
                        (item["quantity"], item["product_id"]),
                    )

                cursor.execute(
                    """
                    UPDATE orders
                    SET status = 'CANCELLED',
                        remarks = 'Cancelled from CLI'
                    WHERE order_id = %s
                    """,
                    (order_id,),
                )
                sync_transactions_for_order(order_id, connection=connection)
                connection.commit()
                print("Order cancelled successfully.")
            else:
                print("Invalid choice.")
    except ValueError as error:
        connection.rollback()
        print(error)
    except Exception as error:
        connection.rollback()
        print(f"Error modifying order: {error}")
    finally:
        connection.close()
