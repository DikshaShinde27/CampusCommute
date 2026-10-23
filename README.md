# 🚗 Smart Campus Commute

**Institutional carpooling and fuel-cost optimizer for a college campus.**

Students and staff of a campus (currently **SIES Graduate School of Technology, Nerul, Navi Mumbai**) can offer rides, find rides that pass near their pickup point and leave at a suitable time, and see an estimated fuel-cost share per passenger. Logged-in users also get daily route suggestions based on their own travel routine.

Built as a Python mini project (ITM301 – Mini Project 1A) for B.Tech Information Technology, Semester III.

---

## Features

- **Sign up and log in** with a campus email (`@sies.edu.in` or `@gst.sies.edu.in`). Passwords are stored only as salted PBKDF2 hashes, and an account is locked for 5 minutes after 5 wrong passwords.
- **Offer a ride (driver):** pick a start and destination by searching a place or clicking the map, then set seats, departure time, vehicle mileage and fuel price.
- **Find a ride (passenger):** choose a pickup point and a destination (the campus or any custom location) and see the rides that match.
- **Route matching:** a ride matches when the passenger's pickup lies within 0.5 km of the driver's route and the destinations are within 2 km of each other.
- **Departure-time matching:** the passenger sets a preferred departure time and a flexibility (±15, 30, 60 or 120 minutes). Only rides leaving within that window, and not already gone, are shown, closest to the preferred time first.
- **Fuel-cost estimate:** total fuel cost of the route and the approximate cost per passenger.
- **Daily suggestions:** every user sees a "Suggested for you today" panel with their most likely routes, and the top one is pre-filled after login.
- **Place search** using OpenStreetMap (Nominatim), with an offline fallback list of nearby railway stations.

## How it works

1. A driver publishes a ride with a start, destination, departure time, seats, mileage and fuel price.
2. A passenger picks a pickup point, a destination and a preferred departure time. The app checks every upcoming ride with free seats:
   - is the pickup within 0.5 km of the driver's route line (`matching_engine.is_pickup_on_route`)?
   - is the passenger's destination within 2 km of the driver's destination?
   - does the ride leave within the chosen flexibility of the preferred time, and has it not already left (`departure_time.match_departure`)?
3. For each match the app shows the driver, route, departure, seats and the cost estimate:
   `fuel cost = (distance ÷ mileage) × fuel price`, shared equally per passenger.

Example: an 18 km ride at 15 km/l with fuel at ₹100 per litre costs (18 ÷ 15) × 100 = ₹120, or about ₹60 each when two people share it.

## Daily route suggestions

Every route a user searches (as a passenger) or publishes (as a driver) is saved to their trip history. When they open the app, `suggestions.py` scores their past routes:

- trips on **the same weekday** count more than other days, and weekday vs. weekend is taken into account
- trips at **a similar time of day** count more
- **recent trips** count more (a trip's influence halves every 21 days)
- trips with nearby start and end points (within 400 m) are merged into one route, so slightly different map clicks still count as the same route

New users with no history get a fallback from the **home location** they set at sign-up (or later in the sidebar): home → campus in the morning, campus → home after 2 pm.

## Tech stack

| Purpose | Library / tool |
|---|---|
| Web app / UI | [Streamlit](https://streamlit.io) |
| Maps | folium, streamlit-folium |
| Place search and distance | geopy (Nominatim / OpenStreetMap, geodesic distance) |
| Route geometry | shapely |
| Data handling | pandas |
| Database | [Supabase](https://supabase.com) (PostgreSQL), one shared database for the whole team, accessed with psycopg |
| Configuration | python-dotenv, `DATABASE_URL` in a local `.env` file (never committed) |
| Secure connections | certifi |
| Password hashing | Python standard library (`hashlib` PBKDF2, `hmac`) |
| Tests | unittest |
| Teamwork | Git and GitHub, `venv` |

## Project structure

```
CampusCommute/
├── app.py               # Streamlit app: login, passenger tab, driver tab, suggestions
├── auth.py              # Sign up, log in, password hashing and validation
├── db.py                # All database access (users, rides, bookings, trip history)
├── suggestions.py       # Daily route suggestion engine (pure Python)
├── matching_engine.py   # Distance and "is pickup on the driver's route" checks
├── departure_time.py    # Departure-time window matching (pure Python)
├── fares.py             # Fuel cost and cost-per-passenger formulas
├── geocoding.py         # Place search (Nominatim + offline fallback)
├── requirements.txt
├── .env.example         # Template for your local .env
├── .env                 # Your private settings: local only, NOT in the repository
├── database/
│   └── schema.sql       # SQL that creates the database tables
└── tests/
    ├── test_auth_and_suggestions.py
    └── test_departure_time.py
```

## Getting started

You need Python 3.10 or newer.

```bash
# 1. Clone the repository
git clone https://github.com/DikshaShinde27/CampusCommute.git
cd CampusCommute

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install the dependencies
python -m pip install -r requirements.txt

# 4. Create your local .env file (see "Database setup" below)
cp .env.example .env            # Windows: copy .env.example .env

# 5. Run the app
python -m streamlit run app.py
```

The app opens at <http://localhost:8501>.

### Database setup (shared Supabase)

All team members use **one shared Supabase PostgreSQL database**, so a user or ride created on one laptop shows up on every other laptop.

1. Ask the project owner for the shared `DATABASE_URL`. It contains the database password, so it is shared privately and never posted in the repository, issues or public chats.
2. Put it in the `.env` file in the project folder:
   ```
   DATABASE_URL=<the connection string you were given>
   ```
3. **Never commit `.env`.** It is already listed in `.gitignore`.
4. **Do not create a new Supabase project.** Everyone must connect to the same one.
5. The tables are defined in `database/schema.sql`. You only need to run that file if you start a brand-new database.
6. Test the setup: sign up (or log in) and publish a ride. It should appear for everyone.

> Place search needs an internet connection. Without it, the app falls back to the built-in list of stations around the campus, and you can always click the map instead.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

The tests cover password hashing, sign-up and login rules, account lockout, trip history, the suggestion engine and departure-time matching.

> **Warning:** never point the tests at the shared Supabase database. The database-related tests were written for a local SQLite file and need updating before they are used with Supabase. The departure-time tests need no database and run anywhere.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` for a package | Activate the venv and run `python -m pip install -r requirements.txt`; start the app with `python -m streamlit run app.py` |
| Cannot connect to the database | Check internet, that `.env` exists in the project folder and has the right `DATABASE_URL`; try a different network |
| `CERTIFICATE_VERIFY_FAILED` on place search | Install certifi (`python -m pip install certifi`) and make sure `geocoding.py` uses it |
| A teammate's ride does not show up | Check you both use the same `DATABASE_URL`, the ride has not already left, and your preferred time and flexibility cover its departure time |

## Known limitations

- The app needs an internet connection and a valid `DATABASE_URL`, because the data lives in the shared Supabase database.
- Distances are straight-line (geodesic), not road distances.
- Drivers can only publish rides for today, so departure-time matching works on today's rides.
- There is no email verification at sign-up, so the email domain check is the only identity check.
- Refreshing the browser tab logs the user out (the login lives in the Streamlit session).
- Booking a seat, reviews and chat messages exist in the database layer but are not connected to the screens yet.
- The database unit tests need updating for Supabase.

## Future work

- Seat booking and ride confirmation from the app
- Email / OTP verification at sign-up
- Persistent login (session token in a cookie) so a refresh does not log the user out
- Scheduling rides for future dates
- Road-distance routing instead of straight-line distance
- Ratings and reviews, in-app messages between rider and driver

## Team
Diksha Shinde, Swaroop Shinde, Divya Singh
