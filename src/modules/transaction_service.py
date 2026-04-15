from decimal import Decimal

from db import get_connection


VALID_PAYMENT_METHODS = {"CARD", "ALIPAY", "WECHAT"}
VALID_TRANSACTION_STATUSES = {"PENDING", "SUCCESS", "FAILED", "REFUNDED"}
SETTLED_TRANSACTION_STATUSES = {"SUCCESS", "REFUNDED"}


def get_all_transactions():
    """Helper function for viewing transaction history."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT t.transaction_id,
                       t.order_id,
                       c.customer_name,
                       v.business_name,
                       t.amount,
                       t.payment_method,
                       t.transaction_status,
                       t.transaction_time,
                       t.notes
                FROM transactions t
                JOIN customers c ON t.customer_id = c.customer_id
                JOIN vendors v ON t.vendor_id = v.vendor_id
                ORDER BY t.transaction_id
                """
            )
            return cursor.fetchall()
    finally:
        connection.close()


def _record_exists(cursor, table_name, primary_key, value):
    cursor.execute(
        f"SELECT 1 FROM {table_name} WHERE {primary_key} = %s",
        (value,),
    )
    return cursor.fetchone() is not None


def _order_contains_vendor(cursor, order_id, vendor_id):
    cursor.execute(
        """
        SELECT 1
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        WHERE oi.order_id = %s AND p.vendor_id = %s
        LIMIT 1
        """,
        (order_id, vendor_id),
    )
    return cursor.fetchone() is not None


def _get_vendor_order_total(cursor, order_id, vendor_id):
    cursor.execute(
        """
        SELECT COALESCE(SUM(oi.line_total), 0) AS vendor_total
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        WHERE oi.order_id = %s AND p.vendor_id = %s
        """,
        (order_id, vendor_id),
    )
    result = cursor.fetchone()
    return result["vendor_total"] if result else Decimal("0.00")


def sync_transactions_for_order(order_id, connection=None):
    """
    Keep transactions consistent with the current order items.

    One order may create multiple transactions when it spans multiple vendors.
    """
    own_connection = connection is None
    connection = connection or get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT customer_id, status FROM orders WHERE order_id = %s",
                (order_id,),
            )
            order = cursor.fetchone()
            if not order:
                raise ValueError(f"Order {order_id} not found.")

            cursor.execute(
                """
                SELECT p.vendor_id, SUM(oi.line_total) AS amount
                FROM order_items oi
                JOIN products p ON oi.product_id = p.product_id
                WHERE oi.order_id = %s
                GROUP BY p.vendor_id
                ORDER BY p.vendor_id
                """,
                (order_id,),
            )
            vendor_amounts = {
                row["vendor_id"]: row["amount"]
                for row in cursor.fetchall()
            }

            cursor.execute(
                """
                SELECT transaction_id,
                       vendor_id,
                       amount,
                       payment_method,
                       transaction_status,
                       notes
                FROM transactions
                WHERE order_id = %s
                ORDER BY transaction_id
                """,
                (order_id,),
            )
            existing_transactions = cursor.fetchall()

            existing_by_vendor = {}
            for transaction in existing_transactions:
                existing_by_vendor.setdefault(transaction["vendor_id"], []).append(transaction)

            if order["status"] == "CANCELLED":
                for vendor_transactions in existing_by_vendor.values():
                    for transaction in vendor_transactions:
                        if transaction["transaction_status"] == "SUCCESS":
                            cursor.execute(
                                """
                                UPDATE transactions
                                SET transaction_status = 'REFUNDED',
                                    notes = CASE
                                        WHEN notes IS NULL OR notes = '' THEN 'Order cancelled'
                                        ELSE CONCAT(notes, ' | Order cancelled')
                                    END
                                WHERE transaction_id = %s
                                """,
                                (transaction["transaction_id"],),
                            )
                        elif transaction["transaction_status"] not in {"REFUNDED"}:
                            cursor.execute(
                                "DELETE FROM transactions WHERE transaction_id = %s",
                                (transaction["transaction_id"],),
                            )
            else:
                for vendor_id, vendor_total in vendor_amounts.items():
                    vendor_transactions = existing_by_vendor.get(vendor_id, [])
                    settled_transactions = [
                        transaction
                        for transaction in vendor_transactions
                        if transaction["transaction_status"] in SETTLED_TRANSACTION_STATUSES
                    ]

                    if settled_transactions:
                        settled_total = sum(
                            Decimal(str(transaction["amount"]))
                            for transaction in settled_transactions
                        )
                        if settled_total != Decimal(str(vendor_total)):
                            raise ValueError(
                                "Cannot modify an order item for a vendor whose payment "
                                "has already been settled."
                            )

                        for transaction in vendor_transactions:
                            if transaction["transaction_status"] not in SETTLED_TRANSACTION_STATUSES:
                                cursor.execute(
                                    "DELETE FROM transactions WHERE transaction_id = %s",
                                    (transaction["transaction_id"],),
                                )
                        continue

                    if vendor_transactions:
                        primary_transaction = vendor_transactions[0]
                        cursor.execute(
                            """
                            UPDATE transactions
                            SET customer_id = %s,
                                amount = %s,
                                notes = %s
                            WHERE transaction_id = %s
                            """,
                            (
                                order["customer_id"],
                                vendor_total,
                                primary_transaction["notes"] or "Auto-generated from order items",
                                primary_transaction["transaction_id"],
                            ),
                        )

                        for extra_transaction in vendor_transactions[1:]:
                            cursor.execute(
                                "DELETE FROM transactions WHERE transaction_id = %s",
                                (extra_transaction["transaction_id"],),
                            )
                    else:
                        cursor.execute(
                            """
                            INSERT INTO transactions (
                                order_id, customer_id, vendor_id, amount,
                                payment_method, transaction_status, notes
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                order_id,
                                order["customer_id"],
                                vendor_id,
                                vendor_total,
                                "CARD",
                                "PENDING",
                                "Auto-generated from order items",
                            ),
                        )

                for vendor_id, vendor_transactions in existing_by_vendor.items():
                    if vendor_id in vendor_amounts:
                        continue

                    if any(
                        transaction["transaction_status"] in SETTLED_TRANSACTION_STATUSES
                        for transaction in vendor_transactions
                    ):
                        raise ValueError(
                            "Cannot remove a vendor from an order after the payment "
                            "for that vendor has been settled."
                        )

                    for transaction in vendor_transactions:
                        cursor.execute(
                            "DELETE FROM transactions WHERE transaction_id = %s",
                            (transaction["transaction_id"],),
                        )

        if own_connection:
            connection.commit()
    except Exception:
        if own_connection:
            connection.rollback()
        raise
    finally:
        if own_connection:
            connection.close()


def create_transactions_for_order(order_id, customer_id=None, connection=None):
    """Backward-compatible wrapper for order-based transaction generation."""
    del customer_id
    sync_transactions_for_order(order_id, connection=connection)


def create_transaction():
    """Interactively create a manual transaction."""
    print("\n=== Create New Transaction ===")

    try:
        order_id = int(input("Enter order ID: ").strip())
        customer_id = int(input("Enter customer ID: ").strip())
        vendor_id = int(input("Enter vendor ID: ").strip())
    except ValueError:
        print("Order ID, customer ID, and vendor ID must be valid numbers.")
        return

    payment_method = input("Enter payment method (CARD/ALIPAY/WECHAT, default CARD): ").strip().upper() or "CARD"
    if payment_method not in VALID_PAYMENT_METHODS:
        print("Invalid payment method.")
        return

    transaction_status = input("Enter status (PENDING/SUCCESS/FAILED/REFUNDED, default PENDING): ").strip().upper() or "PENDING"
    if transaction_status not in VALID_TRANSACTION_STATUSES:
        print("Invalid transaction status.")
        return

    notes = input("Enter notes (optional): ").strip() or None

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            if not _record_exists(cursor, "orders", "order_id", order_id):
                print("Order ID does not exist.")
                return
            if not _record_exists(cursor, "customers", "customer_id", customer_id):
                print("Customer ID does not exist.")
                return
            if not _record_exists(cursor, "vendors", "vendor_id", vendor_id):
                print("Vendor ID does not exist.")
                return
            if not _order_contains_vendor(cursor, order_id, vendor_id):
                print("This order does not currently contain products from that vendor.")
                return

            cursor.execute(
                "SELECT customer_id FROM orders WHERE order_id = %s",
                (order_id,),
            )
            order_customer = cursor.fetchone()
            if order_customer and order_customer["customer_id"] != customer_id:
                print("Customer ID does not match the selected order.")
                return

            amount = _get_vendor_order_total(cursor, order_id, vendor_id)
            if amount <= 0:
                print("The selected vendor has no billable products in this order.")
                return

            cursor.execute(
                """
                SELECT transaction_id, transaction_status
                FROM transactions
                WHERE order_id = %s AND vendor_id = %s
                ORDER BY transaction_id
                """,
                (order_id, vendor_id),
            )
            existing_vendor_transactions = cursor.fetchall()
            if existing_vendor_transactions:
                print(
                    "A transaction for this order/vendor already exists. "
                    "Use update instead of creating a duplicate."
                )
                return

            cursor.execute(
                """
                INSERT INTO transactions (
                    order_id, customer_id, vendor_id, amount,
                    payment_method, transaction_status, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (order_id, customer_id, vendor_id, amount, payment_method, transaction_status, notes),
            )
            connection.commit()
            print(
                f"Transaction created successfully with transaction_id={cursor.lastrowid}. "
                f"Amount fixed to vendor subtotal: {amount}"
            )
    except Exception as error:
        connection.rollback()
        print(f"Error creating transaction: {error}")
    finally:
        connection.close()


def update_transaction():
    """Interactively update a transaction."""
    print("\n=== Update Transaction ===")

    try:
        transaction_id = int(input("Enter transaction ID to update: ").strip())
    except ValueError:
        print("Transaction ID must be a valid integer.")
        return

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT payment_method, transaction_status, notes
                FROM transactions
                WHERE transaction_id = %s
                """,
                (transaction_id,),
            )
            current = cursor.fetchone()
            if not current:
                print("Transaction not found.")
                return

            payment_method = (
                input(f"Payment method (Enter to keep {current['payment_method']}): ").strip().upper()
                or current["payment_method"]
            )
            if payment_method not in VALID_PAYMENT_METHODS:
                print("Invalid payment method.")
                return

            transaction_status = (
                input(f"Status (Enter to keep {current['transaction_status']}): ").strip().upper()
                or current["transaction_status"]
            )
            if transaction_status not in VALID_TRANSACTION_STATUSES:
                print("Invalid transaction status.")
                return

            notes = input(f"Notes (Enter to keep {current['notes'] or 'NULL'}): ").strip()
            final_notes = notes if notes else current["notes"]

            cursor.execute(
                """
                UPDATE transactions
                SET payment_method = %s,
                    transaction_status = %s,
                    notes = %s
                WHERE transaction_id = %s
                """,
                (payment_method, transaction_status, final_notes, transaction_id),
            )
            connection.commit()
            print("Transaction updated successfully.")
    except Exception as error:
        connection.rollback()
        print(f"Error updating transaction: {error}")
    finally:
        connection.close()


def delete_transaction():
    """Interactively delete a transaction."""
    print("\n=== Delete Transaction ===")

    try:
        transaction_id = int(input("Enter transaction ID to delete: ").strip())
    except ValueError:
        print("Transaction ID must be a valid integer.")
        return

    confirm = input("Are you sure? Type Y to delete: ").strip().upper()
    if confirm != "Y":
        print("Deletion cancelled.")
        return

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM transactions WHERE transaction_id = %s",
                (transaction_id,),
            )
            if not cursor.fetchone():
                print("Transaction ID does not exist.")
                return

            cursor.execute(
                "DELETE FROM transactions WHERE transaction_id = %s",
                (transaction_id,),
            )
            connection.commit()
            print("Transaction deleted successfully.")
    except Exception as error:
        connection.rollback()
        print(f"Error deleting transaction: {error}")
    finally:
        connection.close()
