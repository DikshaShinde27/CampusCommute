import sqlite3
from pathlib import Path


# Project folder
BASE_DIR = Path(__file__).resolve().parent

# Database file
DB_PATH = BASE_DIR / "database" / "campuscommute.db"

# Schema file
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def get_connection():
    """
    Create and return a connection to the SQLite database.
    """

    connection = sqlite3.connect(DB_PATH)

    # Allows rows to be accessed using column names
    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """
    Create all database tables using schema.sql.
    """

    connection = get_connection()

    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
            schema = file.read()

        connection.executescript(schema)
        connection.commit()

    finally:
        connection.close()


def add_user(name, email):
    """
    Add a new user to the users table.

    Returns:
        user_id if successful
        None if the email already exists
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO users (name, email)
            VALUES (?, ?)
            """,
            (name, email)
        )

        connection.commit()

        return cursor.lastrowid

    except sqlite3.IntegrityError:
        return None

    finally:
        connection.close()


def get_user_by_email(email):
    """
    Find a user using their email address.

    Returns:
        sqlite3.Row if found
        None if not found
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email,)
        )

        return cursor.fetchone()

    finally:
        connection.close()


def add_ride(
    driver_id,
    source,
    source_lat,
    source_lng,
    destination,
    destination_lat,
    destination_lng,
    ride_date,
    ride_time,
    available_seats,
    mileage,
    fuel_price
):
    """
    Add a new ride offered by a driver.

    Returns:
        ride_id of the newly created ride.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO rides (
                driver_id,
                source,
                source_lat,
                source_lng,
                destination,
                destination_lat,
                destination_lng,
                ride_date,
                ride_time,
                available_seats,
                mileage,
                fuel_price
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                driver_id,
                source,
                source_lat,
                source_lng,
                destination,
                destination_lat,
                destination_lng,
                ride_date,
                ride_time,
                available_seats,
                mileage,
                fuel_price
            )
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_available_rides():
    """
    Get all rides that still have available seats.

    Returns:
        List of database rows.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM rides
            WHERE available_seats > 0
            ORDER BY ride_date, ride_time
            """
        )

        return cursor.fetchall()

    finally:
        connection.close()


def add_booking(
    ride_id,
    passenger_id,
    seats_booked
):
    """
    Create a booking for a passenger.

    Returns:
        booking_id of the newly created booking.
    """

    connection = get_connection()

    try:
        # Check whether enough seats are available
        cursor = connection.execute(
            """
            SELECT available_seats
            FROM rides
            WHERE ride_id = ?
            """,
            (ride_id,)
        )

        ride = cursor.fetchone()

        if ride is None:
            return None

        if ride["available_seats"] < seats_booked:
            return None

        # Create booking
        cursor = connection.execute(
            """
            INSERT INTO bookings (
                ride_id,
                passenger_id,
                seats_booked
            )
            VALUES (?, ?, ?)
            """,
            (
                ride_id,
                passenger_id,
                seats_booked
            )
        )

        booking_id = cursor.lastrowid

        # Reduce available seats
        connection.execute(
            """
            UPDATE rides
            SET available_seats = available_seats - ?
            WHERE ride_id = ?
            """,
            (
                seats_booked,
                ride_id
            )
        )

        connection.commit()

        return booking_id

    finally:
        connection.close()


def add_review(
    ride_id,
    reviewer_id,
    rating,
    comment
):
    """
    Add a review for a ride.

    Rating should be between 1 and 5.
    """

    if rating < 1 or rating > 5:
        raise ValueError("Rating must be between 1 and 5.")

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO reviews (
                ride_id,
                reviewer_id,
                rating,
                comment
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                ride_id,
                reviewer_id,
                rating,
                comment
            )
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def add_message(
    sender_id,
    receiver_id,
    message,
    sent_at
):
    """
    Store a message between two users.

    Returns:
        message_id of the newly created message.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO messages (
                sender_id,
                receiver_id,
                message,
                sent_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                sender_id,
                receiver_id,
                message,
                sent_at
            )
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()