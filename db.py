import os
from datetime import date, datetime, timedelta

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

from suggestions import CLUSTER_KM, distance_km


# Load environment variables from .env
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL not found in .env")


# How many days of trip history the suggestions look at
HISTORY_DAYS = 90


# =========================================================
# DATABASE CONNECTION
# =========================================================
def get_connection():
    """
    Create and return a connection to the Supabase PostgreSQL database.

    dict_row keeps the same row["column_name"] style that the
    original SQLite version used.
    """

    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )


def initialize_database():
    """
    Verify that the required PostgreSQL tables exist.

    The database schema is already created in Supabase,
    so we do not recreate the schema every time the app starts.
    """

    required_tables = {
        "users",
        "rides",
        "bookings",
        "reviews",
        "messages",
        "trip_history",
    }

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_name = ANY(%s)
            """,
            (list(required_tables),)
        ).fetchall()

        existing_tables = {row["table_name"] for row in rows}

        missing_tables = required_tables - existing_tables

        if missing_tables:
            raise RuntimeError(
                "Missing Supabase tables: "
                + ", ".join(sorted(missing_tables))
            )

    finally:
        connection.close()


# =========================================================
# USERS / LOGIN
# =========================================================

def add_user(name, email, password_hash=None):
    """
    Add a new user to the users table.

    Returns:
        user_id if successful
        None if the email already exists
    """

    connection = get_connection()

    try:
        row = connection.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING user_id
            """,
            (name, email, password_hash)
        ).fetchone()

        connection.commit()

        return row["user_id"]

    except psycopg.IntegrityError:
        connection.rollback()
        return None

    finally:
        connection.close()


def get_user_by_email(email):
    """
    Find a user using their email address.

    Returns:
        Dictionary-like row if found
        None if not found
    """

    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = %s
            """,
            (email,)
        ).fetchone()

    finally:
        connection.close()


def get_user_by_id(user_id):
    """Find a user by id."""

    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM users
            WHERE user_id = %s
            """,
            (user_id,)
        ).fetchone()

    finally:
        connection.close()


def set_password(user_id, password_hash, name):
    """Set the password and name of an account that had none."""

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET password_hash = %s,
                name = %s,
                failed_attempts = 0,
                locked_until = NULL
            WHERE user_id = %s
            """,
            (password_hash, name, user_id)
        )

        connection.commit()

    finally:
        connection.close()


def update_home(user_id, home_name, home_lat, home_lng):
    """Save or clear the user's home location."""

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET home_name = %s,
                home_lat = %s,
                home_lng = %s
            WHERE user_id = %s
            """,
            (home_name, home_lat, home_lng, user_id)
        )

        connection.commit()

    finally:
        connection.close()


def register_failed_login(user_id, max_attempts, lock_minutes):
    """
    Count a wrong password.

    After max_attempts in a row, the account is locked
    for lock_minutes and the counter starts again.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET failed_attempts = failed_attempts + 1
            WHERE user_id = %s
            """,
            (user_id,)
        )

        row = connection.execute(
            """
            SELECT failed_attempts
            FROM users
            WHERE user_id = %s
            """,
            (user_id,)
        ).fetchone()

        if row is not None and row["failed_attempts"] >= max_attempts:

            locked_until = (
                datetime.now() + timedelta(minutes=lock_minutes)
            ).isoformat(timespec="seconds")

            connection.execute(
                """
                UPDATE users
                SET failed_attempts = 0,
                    locked_until = %s
                WHERE user_id = %s
                """,
                (locked_until, user_id)
            )

        connection.commit()

    finally:
        connection.close()


def clear_failed_logins(user_id):
    """Reset the wrong-password counter after a successful login."""

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET failed_attempts = 0,
                locked_until = NULL
            WHERE user_id = %s
            """,
            (user_id,)
        )

        connection.commit()

    finally:
        connection.close()


# =========================================================
# TRIP HISTORY
# =========================================================

def record_trip(
    user_id,
    role,
    source_name,
    source_lat,
    source_lng,
    dest_name,
    dest_lat,
    dest_lng,
    trip_date,
    trip_time
):
    """
    Remember a route the user searched or published.

    The same route twice on the same day is stored only once.

    Returns:
        trip_id of the stored or already existing trip.
    """

    if role not in ("rider", "driver"):
        raise ValueError("role must be 'rider' or 'driver'.")

    connection = get_connection()

    try:
        same_day = connection.execute(
            """
            SELECT *
            FROM trip_history
            WHERE user_id = %s
              AND role = %s
              AND trip_date = %s
            """,
            (user_id, role, trip_date)
        ).fetchall()

        for old in same_day:

            if (
                distance_km(
                    old["source_lat"],
                    old["source_lng"],
                    source_lat,
                    source_lng
                ) <= CLUSTER_KM
                and distance_km(
                    old["dest_lat"],
                    old["dest_lng"],
                    dest_lat,
                    dest_lng
                ) <= CLUSTER_KM
            ):
                return old["trip_id"]

        row = connection.execute(
            """
            INSERT INTO trip_history (
                user_id,
                role,
                source_name,
                source_lat,
                source_lng,
                dest_name,
                dest_lat,
                dest_lng,
                trip_date,
                trip_time
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING trip_id
            """,
            (
                user_id,
                role,
                source_name,
                source_lat,
                source_lng,
                dest_name,
                dest_lat,
                dest_lng,
                trip_date,
                trip_time
            )
        ).fetchone()

        connection.commit()

        return row["trip_id"]

    finally:
        connection.close()


def get_trip_history(user_id, role, days=HISTORY_DAYS):
    """
    Return the user's recent trips for one role,
    newest first.
    """

    since = (
        date.today() - timedelta(days=days)
    ).isoformat()

    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM trip_history
            WHERE user_id = %s
              AND role = %s
              AND trip_date >= %s
            ORDER BY trip_date DESC, trip_time DESC
            """,
            (user_id, role, since)
        ).fetchall()

    finally:
        connection.close()


# =========================================================
# RIDES / BOOKINGS / REVIEWS / MESSAGES
# =========================================================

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
        row = connection.execute(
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
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING ride_id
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
        ).fetchone()

        connection.commit()

        return row["ride_id"]

    finally:
        connection.close()


def get_available_rides():
    """
    Get rides that still have seats and are today or later,
    each with the driver's name as driver_name.
    """

    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT rides.*, users.name AS driver_name
            FROM rides
            JOIN users
                ON users.user_id = rides.driver_id
            WHERE rides.available_seats > 0
              AND rides.ride_date >= %s
            ORDER BY rides.ride_date, rides.ride_time
            """,
            (date.today().isoformat(),)
        ).fetchall()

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
        None if the ride does not exist or does not have
        enough available seats.
    """

    connection = get_connection()

    try:
        ride = connection.execute(
            """
            SELECT available_seats
            FROM rides
            WHERE ride_id = %s
            FOR UPDATE
            """,
            (ride_id,)
        ).fetchone()

        if ride is None:
            connection.rollback()
            return None

        if ride["available_seats"] < seats_booked:
            connection.rollback()
            return None

        row = connection.execute(
            """
            INSERT INTO bookings (
                ride_id,
                passenger_id,
                seats_booked
            )
            VALUES (%s, %s, %s)
            RETURNING booking_id
            """,
            (
                ride_id,
                passenger_id,
                seats_booked
            )
        ).fetchone()

        connection.execute(
            """
            UPDATE rides
            SET available_seats = available_seats - %s
            WHERE ride_id = %s
            """,
            (
                seats_booked,
                ride_id
            )
        )

        connection.commit()

        return row["booking_id"]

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

    Rating must be between 1 and 5.
    """

    if rating < 1 or rating > 5:
        raise ValueError("Rating must be between 1 and 5.")

    connection = get_connection()

    try:
        row = connection.execute(
            """
            INSERT INTO reviews (
                ride_id,
                reviewer_id,
                rating,
                comment
            )
            VALUES (%s, %s, %s, %s)
            RETURNING review_id
            """,
            (
                ride_id,
                reviewer_id,
                rating,
                comment
            )
        ).fetchone()

        connection.commit()

        return row["review_id"]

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
        row = connection.execute(
            """
            INSERT INTO messages (
                sender_id,
                receiver_id,
                message,
                sent_at
            )
            VALUES (%s, %s, %s, %s)
            RETURNING message_id
            """,
            (
                sender_id,
                receiver_id,
                message,
                sent_at
            )
        ).fetchone()

        connection.commit()

        return row["message_id"]

    finally:
        connection.close()
