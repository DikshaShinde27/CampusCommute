CREATE TABLE users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);


CREATE TABLE rides (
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


CREATE TABLE bookings (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ride_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    seats_booked INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',

    FOREIGN KEY (ride_id) REFERENCES rides(ride_id),
    FOREIGN KEY (passenger_id) REFERENCES users(user_id)
);


CREATE TABLE reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ride_id INTEGER NOT NULL,
    reviewer_id INTEGER NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT,

    FOREIGN KEY (ride_id) REFERENCES rides(ride_id),
    FOREIGN KEY (reviewer_id) REFERENCES users(user_id)
);


CREATE TABLE messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL,
    receiver_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    sent_at TEXT NOT NULL,

    FOREIGN KEY (sender_id) REFERENCES users(user_id),
    FOREIGN KEY (receiver_id) REFERENCES users(user_id)
);