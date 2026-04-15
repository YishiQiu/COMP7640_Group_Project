from db import get_connection


def get_all_vendors():
    """Basic required functionality: display a listing of all vendors."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT vendor_id, business_name, average_rating, geographical_presence
                FROM vendors
                ORDER BY vendor_id
                """
            )
            return cursor.fetchall()
    finally:
        connection.close()


def create_vendor():
    """Interactive vendor onboarding."""
    business_name = input("Business name: ").strip()
    geographical_presence = input("Geographical presence: ").strip()
    rating_input = input("Average rating (0-5, press Enter for 0): ").strip()
    email_input = input("Contact email (optional): ").strip()

    if not business_name or not geographical_presence:
        print("Business name and geographical presence are required.")
        return

    try:
        average_rating = float(rating_input) if rating_input else 0.0
    except ValueError:
        print("Average rating must be a valid number.")
        return

    if average_rating < 0 or average_rating > 5:
        print("Average rating must be between 0 and 5.")
        return

    contact_email = email_input or None

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO vendors (business_name, average_rating, geographical_presence, contact_email)
                VALUES (%s, %s, %s, %s)
                """,
                (business_name, average_rating, geographical_presence, contact_email),
            )
            connection.commit()
            print(f"Vendor created successfully with vendor_id={cursor.lastrowid}.")
    except Exception as error:
        connection.rollback()
        print(f"Error creating vendor: {error}")
    finally:
        connection.close()
