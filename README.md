# Sports Booking

A local Flask application for browsing sports venues, reserving time slots, demo checkout, booking tracking, messaging, and venue administration.

## Assumption

The requested 16-phase checklist was not included, so the 16 phases were treated as build-and-verify milestones covering the end-to-end flows named in the request. Sample venues use public Unsplash-hosted photos; all booking data, QR generation, and demo payments run locally.

## Run locally

From the project directory, create and activate a virtual environment, then install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Apply the versioned schema migration and insert the local sample venues/courts:

```powershell
flask --app run.py db upgrade
flask --app run.py seed-demo
```

Create an administrator. The command prompts for a password and confirmation; passwords are stored as hashes:

```powershell
flask --app run.py create-admin --email admin@example.test --name "Sports Admin"
```

Start the app at `http://127.0.0.1:5000`:

```powershell
python run.py
```

Set `SECRET_KEY` to a private random value before using the app beyond local development. `GEMINI_API_KEY` is optional; without it, the assistant displays “AI not configured” and all booking features continue to work. A configured key calls Google's Gemini API and may be subject to its free-tier limits. No paid service is required by this project.

## Features

- Search and filter local sports venues, inspect courts and hourly prices.
- Browse date-specific hourly availability and create a 10-minute booking hold.
- Review checkout details and complete a clearly labeled simulated payment; no card data is collected.
- Receive a booking ID and generated QR code, then track the booking with its reference and email.
- Message the venue from tracking; administrators can reply, confirm, or reject paid bookings.
- View admin-only reports for bookings, statuses, venue counts, and simulated paid totals.
- Optional Gemini assistant with a friendly unconfigured state.

## Database and tests

All schema changes use Flask-Migrate. For future model changes, create a revision with `flask --app run.py db migrate -m "describe change"`, review it, and apply it with `flask --app run.py db upgrade`. Existing data is not deleted by the app's seed command.

Run the test suite with:

```powershell
python -m pytest -q
```

The included demo payment is not a real payment processor. Venue opening hours are currently 08:00-22:00 in the venue's local time; venue time zones, real refunds, email notifications, and live payment integrations are future extensions.