# 🚗 Smart Campus Commute

**Institutional carpooling and fuel-cost optimizer for a college campus.**

Students and staff of a campus (currently **SIES Graduate School of Technology, Nerul, Navi Mumbai**) can offer rides, find rides that pass near their pickup point, and see an estimated fuel-cost share per passenger. Logged-in users also get daily route suggestions based on their own travel routine.

Built as a Python mini project for the B.Tech 2nd year (Semester 3) course.

---

## Features

- **Sign up and log in** with a campus email (`@sies.edu.in` or `@gst.sies.edu.in`). Passwords are stored only as salted PBKDF2 hashes, and an account is locked for 5 minutes after 5 wrong passwords.
- **Offer a ride (driver):** pick a start and destination by searching a place or clicking the map, then set seats, departure time, vehicle mileage and fuel price.
- **Find a ride (passenger):** choose a pickup point and a destination (the campus or any custom location) and see the rides that match.
- **Route matching:** a ride matches when the passenger's pickup lies within 0.5 km of the driver's route and the destinations are within 2 km of each other.
- **Fuel-cost estimate:** total fuel cost of the route and the approximate cost per passenger.
- **Daily suggestions:** every user sees a "Suggested for you today" panel with their most likely routes, and the top one is pre-filled after login (see below).
- **Place search** using OpenStreetMap (Nominatim), with an offline fallback list of nearby railway stations.

## Daily route suggestions

Every route a user searches (as a passenger) or publishes (as a driver) is saved to their trip history. When they open the app, the suggestions engine (`suggestions.py`) scores their past routes:

- trips on **the same weekday** count more than other days, and weekday vs. weekend is taken into account
- trips at **a similar time of day** count more
- **recent trips** count more (a trip's influence halves every 21 days)
- trips with nearby start and end points (within 400 m) are merged into one route, so map clicks that are slightly different still count as the same route

New users with no history get a fallback from the **home location** they set at sign-up (or later in the sidebar): home → campus in the morning, campus → home after 2 pm.

## Tech stack

| Purpose | Library |
|---|---|
| Web app / UI | [Streamlit](https://streamlit.io) |
| Maps | folium, streamlit-folium |
| Place search | geopy (Nominatim / OpenStreetMap) |
| Route geometry | shapely |
| Database | [Supabase](https://supabase.com) (PostgreSQL), one shared database for the whole team |
| Configuration | `DATABASE_URL` in a local `.env` file (never committed) |
| Password hashing | Python standard library (`hashlib` PBKDF2) |

## Project structure

```
CampusCommute/
├── app.py               # Streamlit app: login, passenger tab, driver tab, suggestions
├── auth.py              # Sign up, log in, password hashing and validation
├── db.py                # All SQLite access (users, rides, bookings, trip history)
├── suggestions.py       # Daily route suggestion engine (pure Python)
├── matching_engine.py   # Distance and "is pickup on the driver's route" checks
├── fares.py             # Fuel cost and cost-per-passenger formulas
├── geocoding.py         # Place search (Nominatim + offline fallback)
├── requirements.txt
├── .env.example         # Template for your local .env (copy it, then fill in DATABASE_URL)
├── .env                 # Your private settings: local only, NOT in the repository
├── database/
│   └── schema.sql       # Database tables
└── tests/
    └── test_auth_and_suggestions.py
```

## Getting started

You need Python 3.10 or newer (developed with Python 3.14).

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install the dependencies
pip install -r requirements.txt

# 4. Create your local .env file (see "Database setup" below)
cp .env.example .env            # Windows: copy .env.example .env

# 5. Run the app
python -m streamlit run app.py
```

The app opens at <http://localhost:8501>.

### Database setup (shared Supabase)

All team members use **one shared Supabase PostgreSQL database**, so a user or ride created on one laptop shows up on every other laptop.

1. Ask the project owner for the shared `DATABASE_URL`. It contains the database password, so it is shared privately and never posted in the repository, issues or chats with outsiders.
2. Put it in the `.env` file in the project folder:
   ```
   DATABASE_URL=<the connection string you were given>
   ```
3. **Never commit `.env`.** It is already listed in `.gitignore`.
4. **Do not create a new Supabase project.** Everyone must connect to the same one.
5. Test the setup: sign up (or log in) and publish a ride. It should appear in the shared database for everyone.

> Place search needs an internet connection. Without one, the app falls back to the built-in list of stations around the campus, and you can always click the map instead.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

The tests cover password hashing, sign-up and login rules, account lockout, trip history and the suggestion engine.

> **Note:** these tests were written when the project used a local SQLite file, so the database-related ones may need updating for Supabase. Do not point the tests at the shared database.

## How it works

1. A driver publishes a ride with a start, destination, departure time, seats, mileage and fuel price.
2. A passenger picks a pickup point and destination. The app checks every upcoming ride with free seats:
   - is the pickup within 0.5 km of the driver's route line (`matching_engine.is_pickup_on_route`)?
   - is the passenger's destination within 2 km of the driver's destination?
3. For each match the app shows the driver, route, departure, seats and the cost estimate:
   `fuel cost = (distance ÷ mileage) × fuel price`, shared equally per passenger.

## Known limitations

- The app needs an internet connection and a valid `DATABASE_URL` to work, because the data lives in the shared Supabase database.
- Distances are straight-line (geodesic), not road distances.
- Matching does not compare departure times yet.
- There is no email verification at sign-up, so the email domain check is the only identity check.
- Refreshing the browser tab logs the user out (the login lives in the Streamlit session).
- Booking a seat, reviews and chat messages exist in the database layer but are not connected to the screens yet.

## Future work

- Seat booking and ride confirmation from the app
- Email / OTP verification at sign-up
- Departure-time matching and scheduling rides for future dates
- Road-distance routing instead of straight-line distance
- Ratings and reviews, in-app messages between rider and driver

## Author

Divya, Diksha and Swaroop — B.Tech IT (2nd year), SIES Graduate School of Technology, Nerul.

## License

Add a license of your choice (for example MIT) before making the repository public.
