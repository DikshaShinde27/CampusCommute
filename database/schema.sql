-- Safe to run on every start: every statement uses IF NOT EXISTS.
-- Columns added after the first version (password, lockout, home location)
-- are added to old databases by migrate_database() in db.py.

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,

    -- login
    password_hash TEXT,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,

    -- optional home location, used for first-day suggestions
    home_name TEXT,
    home_lat REAL,
    home_lng REAL
);


CREATE TABLE IF NOT EXISTS rides (
    ride_id INTEGER PRIMARY KEY AUTOINCREMENT,
    driver_id INTEGER NOT NULL,

    source TEXT NOT NULL,
    source_lat REAL,
    source_lng REAL,

    destination TEXT NOT NULL,
    destination_lat REAL,
    destination_lng REAL,

    ride_date TEXT NOT NULL,
    ride_time TEXT NOT NULL,

    available_seats INTEGER NOT NULL,

    mileage REAL NOT NULL,
    fuel_price REAL NOT NULL,

    FOREIGN KEY (driver_id) REFERENCES users(user_id)
);


CREATE TABLE IF NOT EXISTS bookings (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ride_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    seats_booked INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',

    FOREIGN KEY (ride_id) REFERENCES rides(ride_id),
    FOREIGN KEY (passenger_id) REFERENCES users(user_id)
);


CREATE TABLE IF NOT EXISTS reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ride_id INTEGER NOT NULL,
    reviewer_id INTEGER NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT,

    FOREIGN KEY (ride_id) REFERENCES rides(ride_id),
    FOREIGN KEY (reviewer_id) REFERENCES users(user_id)
);


CREATE TABLE IF NOT EXISTS messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL,
    receiver_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    sent_at TEXT NOT NULL,

    FOREIGN KEY (sender_id) REFERENCES users(user_id),
    FOREIGN KEY (receiver_id) REFERENCES users(user_id)
);


-- One row per route a user searched for (role 'rider') or published
-- (role 'driver'). The suggestions feature learns from this table.
CREATE TABLE IF NOT EXISTS trip_history (
    trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('rider', 'driver')),

    source_name TEXT,
    source_lat REAL NOT NULL,
    source_lng REAL NOT NULL,

    dest_name TEXT,
    dest_lat REAL NOT NULL,
    dest_lng REAL NOT NULL,

    trip_date TEXT NOT NULL,
    trip_time TEXT NOT NULL,

    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE INDEX IF NOT EXISTS idx_trip_history_user
    ON trip_history (user_id, role, trip_date);
