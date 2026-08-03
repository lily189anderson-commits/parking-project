# 🅿️ Smart Parking Management System

A complete full-stack web application for managing parking slots, vehicle
check-in/check-out, and automatic fee calculation — built with Python
(Flask) on the backend and HTML/CSS/JavaScript on the frontend.

## ✅ Features

- **User registration & login** — secure password hashing (Werkzeug), session-based auth
- **Vehicle management** — add/remove vehicles (bike, car, truck)
- **Parking slot booking (check-in)** — automatically assigns the best matching free slot
- **Check-out with automatic fee calculation** — billed by the hour, per vehicle type
- **Booking history** — full list of past & active bookings per user
- **JSON API endpoints** — `/api/slots`, `/api/bookings` for integrations/testing

## 🧱 OOP Design

The system is built around four core classes (`models.py`):

| Class         | Responsibility                                              |
|---------------|---------------------------------------------------------------|
| `User`        | Registration, login, password hashing/verification            |
| `Vehicle`     | A user's registered vehicle, knows its own hourly parking rate |
| `ParkingSlot` | A physical slot, tracks occupied/available status              |
| `Booking`     | Represents a check-in/check-out record, calculates its own fee |

Each class exposes clean static methods (`create`, `get_by_id`, etc.) that
encapsulate all database access — routes in `app.py` never write raw SQL.

## 🗄️ Database

Uses Python's **built-in `sqlite3`** module (no external DB server needed,
no extra dependency like SQLAlchemy). Schema (`db.py`) has 4 tables:

- `users`
- `vehicles`
- `parking_slots` (pre-seeded with 5 bike, 8 car, 3 truck slots)
- `bookings`

The database file `parking.db` is created automatically the first time you
run the app.

## 💰 Fee Calculation Logic

- Bike: Rs. 10/hour
- Car: Rs. 30/hour
- Truck: Rs. 50/hour
- Minimum charge: 1 hour, any partial hour is rounded up (e.g. 2h 10m → billed as 3 hours)

You can change these rates in `models.py` → `Vehicle.HOURLY_RATES`.

## 🚀 How to Run Locally

1. Make sure you have **Python 3.9+** installed.
2. Open a terminal in this project folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   python app.py
   ```
5. Open your browser at: **http://127.0.0.1:5000**

That's it — the database and default parking slots are created automatically
on first run.

## 🌐 Deployment (GitHub → Render / Railway / PythonAnywhere)

This project is ready to deploy as-is. General steps for most platforms:

1. Push this folder to a GitHub repository.
2. On your hosting platform (Render, Railway, etc.), create a new **Web
   Service** and connect your GitHub repo.
3. Set the **Start Command** to:
   ```bash
   gunicorn app:app
   ```
   (gunicorn is already included in `requirements.txt`)
4. Set the **Build Command** to:
   ```bash
   pip install -r requirements.txt
   ```
5. Add an environment variable `SECRET_KEY` with a random secret string
   (used to secure login sessions).
6. Deploy — your app will be live at the URL your platform gives you.

> **Note on the database:** SQLite is file-based, which works great for
> demos/college projects, but on some free hosting platforms the filesystem
> resets on redeploy (so data won't persist permanently). For a production
> deployment where data must persist long-term, consider swapping to a
> hosted Postgres database later — the `db.py` file is the only place that
> would need to change.

## 📁 Project Structure

```
smart_parking_system/
├── app.py                 # Flask routes (register, login, booking, checkout...)
├── models.py               # OOP classes: User, Vehicle, ParkingSlot, Booking
├── db.py                   # SQLite connection + schema + slot seeding
├── requirements.txt
├── templates/
│   ├── base.html            # shared layout, navbar, flash messages
│   ├── index.html           # landing page
│   ├── register.html
│   ├── login.html
│   ├── dashboard.html       # vehicles, active bookings, stats
│   ├── book_slot.html       # check-in form + available slots grid
│   └── history.html         # full booking history table
└── static/
    ├── css/style.css
    └── js/script.js
```

## 🧪 Tested

This project was run and tested end-to-end multiple times before delivery:
user registration, login, vehicle add/remove, slot booking, checkout with
fee calculation (including multi-hour rounding), booking history, and
error cases (duplicate email, wrong password, unauthenticated access) —
all verified working with no server errors.

## 🔒 Default Parking Slots (seeded automatically)

- Bikes: B1–B5 (5 slots)
- Cars: C1–C8 (8 slots)
- Trucks: T1–T3 (3 slots)

You can change the numbers/types in `db.py` → `seed_slots()`.
