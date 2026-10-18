import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from suggestions import CLUSTER_KM, distance_km


# Project folder
BASE_DIR = Path(__file__).resolve().parent

# Database file
DB_PATH = BASE_DIR / "database" / "campuscommute.db"

# Schema file
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"

# How many days of trip history the suggestions look at
HISTORY_DAYS = 90

# Columns added to `users` after the first version of the project.
# (name, definition) - used to upgrade databases created earlier.
_USER_COLUMNS = [
    ("password_hash", "TEXT"),
    ("failed_attempts", "INTEGER NOT NULL DEFAULT 0"),
    ("locked_until", "TEXT"),
    ("home_name", "TEXT"),
    ("home_lat", "REAL"),
    ("home_lng", "REAL"),
]


def get_connection():
    """
    Create and return a connection to the SQLite database.
    """

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    # Allows rows to be accessed using column names
    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """
    Create missing tables from schema.sql and upgrade older databases.

    Safe to call on every start: existing tables and data are kept.
    """

    connection = get_connection()

    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
            schema = file.read()

        connection.executescript(schema)

        # Old databases have a `users` table without the login columns
        existing = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(users)")
        }

        for column, definition in _USER_COLUMNS:
            if column not in existing:
                connection.execute(
                    f"ALTER TABLE users ADD COLUMN {column} {definition}"
                )

        connection.commit()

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
        cursor = connection.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (name, email, password_hash)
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


def get_user_by_id(user_id):
    """Find a user by id (sqlite3.Row, or None)."""

    connection = get_connection()

    try:
        return connection.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    finally:
        connection.close()


def set_password(user_id, password_hash, name):
    """Set the password (and name) of an account that had none."""

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET password_hash = ?, name = ?,
                failed_attempts = 0, locked_until = NULL
            WHERE user_id = ?
            """,
            (password_hash, name, user_id)
        )

        connection.commit()

    finally:
        connection.close()


def update_home(user_id, home_name, home_lat, home_lng):
    """Save (or clear, with None values) the user's home location."""

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET home_name = ?, home_lat = ?, home_lng = ?
            WHERE user_id = ?
            """,
            (home_name, home_lat, home_lng, user_id)
        )

        connection.commit()

    finally:
        connection.close()


def register_failed_login(user_id, max_attempts, lock_minutes):
    """
    Count a wrong password. After `max_attempts` in a row the account
    is locked for `lock_minutes` and the counter starts again.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE users
            SET failed_attempts = failed_attempts + 1
            WHERE user_id = ?
            """,
            (user_id,)
        )

        row = connection.execute(
            "SELECT failed_attempts FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

        if row is not None and row["failed_attempts"] >= max_attempts:

            locked_until = (
                datetime.now() + timedelta(minutes=lock_minutes)
            ).isoformat(timespec="seconds")

            connection.execute(
                """
                UPDATE users
                SET failed_attempts = 0, locked_until = ?
                WHERE user_id = ?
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
            SET failed_attempts = 0, locked_until = NULL
            WHERE user_id = ?
            """,
            (user_id,)
        )

        connection.commit()

    finally:
        connection.close()


# =========================================================
# TRIP HISTORY (feeds the daily suggestions)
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
    Remember a route the user searched (role 'rider') or published
    (role 'driver').

    The same route twice on the same day is stored only once, so
    pressing "Search" repeatedly does not inflate the history.

    Returns:
        trip_id of the stored (or already existing) trip.
    """

    if role not in ("rider", "driver"):
        raise ValueError("role must be 'rider' or 'driver'.")

    connection = get_connection()

    try:
        same_day = connection.execute(
            """
            SELECT *
            FROM trip_history
            WHERE user_id = ? AND role = ? AND trip_date = ?
            """,
            (user_id, role, trip_date)
        ).fetchall()

        for old in same_day:

            if (
                distance_km(
                    old["source_lat"], old["source_lng"],
                    source_lat, source_lng
                ) <= CLUSTER_KM
                and distance_km(
                    old["dest_lat"], old["dest_lng"],
                    dest_lat, dest_lng
                ) <= CLUSTER_KM
            ):
                return old["trip_id"]

        cursor = connection.execute(
            """
            INSERT INTO trip_history (
                user_id, role,
                source_name, source_lat, source_lng,
                dest_name, dest_lat, dest_lng,
                trip_date, trip_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id, role,
                source_name, source_lat, source_lng,
                dest_name, dest_lat, dest_lng,
                trip_date, trip_time
            )
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_trip_history(user_id, role, days=HISTORY_DAYS):
    """
    The user's recent trips for one role, newest first.

    Returns:
        List of database rows (trips older than `days` are left out).
    """

    since = (date.today() - timedelta(days=days)).isoformat()

    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM trip_history
            WHERE user_id = ? AND role = ? AND trip_date >= ?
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
    Get rides that still have seats and are today or later,
    each with the driver's name as `driver_name`.

    Returns:
        List of database rows.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT rides.*, users.name AS driver_name
            FROM rides
            JOIN users ON users.user_id = rides.driver_id
            WHERE rides.available_seats > 0
              AND rides.ride_date >= ?
            ORDER BY rides.ride_date, rides.ride_time
            """,
            (date.today().isoformat(),)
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