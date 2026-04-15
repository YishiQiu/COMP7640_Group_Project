from pymysql import MySQLError

from db import DEFAULT_SQL_FILE, database_exists, initialize_database
from modules.customer_service import get_all_customers, prompt_create_customer
from modules.order_service import get_all_orders, modify_order, place_order
from modules.product_service import (
    create_product,
    get_all_products,
    get_products_by_vendor,
    search_products_by_keyword,
)
from modules.transaction_service import (
    create_transaction,
    delete_transaction,
    get_all_transactions,
    update_transaction,
)
from modules.vendor_service import create_vendor, get_all_vendors


MENU = """
COMP7640 Marketplace Demo
1. List all vendors
2. Add a new vendor
3. List all customers
4. Add a new customer
5. List all products
6. Browse products by vendor
7. Search products by tag/name
8. Add a new product
9. List all orders
10. Place a new order
11. Modify an existing order
12. List all transactions
13. Create a transaction manually
14. Update a transaction
15. Delete a transaction
16. Initialize or reset database from SQL file
0. Exit
"""


def print_rows(rows):
    if not rows:
        print("No records found.")
        return

    for row in rows:
        print(row)


def confirm_database_reset():
    """Ask the user to confirm the destructive reset operation."""
    if database_exists():
        print("Warning: this will DROP and recreate the database with sample data.")
        confirmation = input("Type YES to continue: ").strip()
        return confirmation == "YES"

    confirmation = input("Database not found yet. Initialize now? (y/n): ").strip().lower()
    return confirmation == "y"


def handle_database_initialization():
    """Run the shared SQL file from the main menu."""
    print(f"SQL file: {DEFAULT_SQL_FILE}")

    if not confirm_database_reset():
        print("Database initialization cancelled.")
        return

    initialize_database()
    print("Database initialized successfully.")


def main():
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                print_rows(get_all_vendors())
            elif choice == "2":
                create_vendor()
            elif choice == "3":
                print_rows(get_all_customers())
            elif choice == "4":
                prompt_create_customer()
            elif choice == "5":
                print_rows(get_all_products())
            elif choice == "6":
                vendor_id_input = input("Enter vendor ID: ").strip()
                try:
                    vendor_id = int(vendor_id_input)
                except ValueError:
                    print("Vendor ID must be a valid integer.")
                    continue
                print_rows(get_products_by_vendor(vendor_id))
            elif choice == "7":
                keyword = input("Enter tag or product name keyword: ").strip()
                print_rows(search_products_by_keyword(keyword))
            elif choice == "8":
                create_product()
            elif choice == "9":
                print_rows(get_all_orders())
            elif choice == "10":
                place_order()
            elif choice == "11":
                modify_order()
            elif choice == "12":
                print_rows(get_all_transactions())
            elif choice == "13":
                create_transaction()
            elif choice == "14":
                update_transaction()
            elif choice == "15":
                delete_transaction()
            elif choice == "16":
                handle_database_initialization()
            elif choice == "0":
                print("Bye.")
                break
            else:
                print("Invalid option. Please try again.")
        except FileNotFoundError as error:
            print(error)
        except MySQLError as error:
            print(f"MySQL error: {error}")
            print("Check your .env settings and initialize the database if needed.")
        except Exception as error:
            print(f"Unexpected error: {error}")


if __name__ == "__main__":
    main()
