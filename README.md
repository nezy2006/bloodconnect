# BloodConnect Rwanda

A web platform I built to connect blood donors with hospitals and families who urgently need blood in Rwanda. Rwanda needs about 280 units of blood daily but there is no fast digital system to connect donors with those who need it. This platform solves that.

## What it does
- Donors can register, log in, and see their donation history and rewards
- Hospitals or families can post emergency blood requests and get matched with a donor automatically
- A live map shows where mobile blood collection units are located across Rwanda
- Donors earn points and badges for every donation
- Admin panel for managing donors, requests, mobile units, and sending messages to donors

## Tech Stack
- Backend: Python Flask
- Database: SQLite (development)
- Frontend: HTML, CSS, JavaScript
- Maps: Leaflet.js with OpenStreetMap (no API key needed)
- Password security: bcrypt

## How to run it locally

Make sure you have Python 3.10 or higher installed.

**Step 1: Clone the repository**
```bash
git clone <repo-url>
cd bloodconnect
```

**Step 2: Create a virtual environment (optional but recommended)**
```bash
python -m venv venv
venv\Scripts\activate
```
On Mac/Linux use `source venv/bin/activate` instead.

**Step 3: Install the dependencies**
```bash
pip install -r requirements.txt
```

**Step 4: Run the app**
```bash
python app.py
```

**Step 5: Open it in your browser**
```
http://localhost:5000
```

The first time you run it, it automatically creates the database file (`bloodconnect.db`) and fills it with some sample data so the app isn't empty when you open it: 5 mobile blood units placed around Kigali and other provinces, one demo donor account, and one admin account.

## Test accounts

To log in as a donor without registering a new account:
- Email: `demo.donor@bloodconnect.rw`
- Password: `Demo1234`

To get into the admin panel, go to `/admin`:
- Username: `admin`
- Password: `Admin1234`

## Main routes

| Route | What it does |
|---|---|
| `/` | Homepage with the hero section, live map, and stats |
| `/register`, `/login`, `/logout` | Donor sign up and login |
| `/dashboard` | Donor dashboard: points, badges, donation history, matched requests |
| `/request-blood` | Form to submit an emergency blood request |
| `/find-units` | Map and list of all mobile blood units |
| `/education` | Myths and facts, eligibility checklist, FAQ |
| `/api/units` | JSON endpoint the map uses to place pins |
| `/admin` | Admin login and dashboard |

## Project structure

```
bloodconnect/
├── app.py                 (routes and app logic)
├── database.py             (database models)
├── requirements.txt
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── base.html
    ├── index.html
    ├── register.html
    ├── login.html
    ├── dashboard.html
    ├── request_blood.html
    ├── find_units.html
    ├── education.html
    ├── admin_login.html
    ├── admin_dashboard.html
    └── 404.html
```

## How the matching works

When someone submits an emergency blood request, the app looks through all registered donors with the matching blood type and assigns the request to the first one who isn't already matched to another open request. That donor sees it right away on their dashboard and can click "I Am Coming" to accept it, which gives them 10 points and logs a completed donation.

Badge levels are based on total donations: Bronze at 1, Silver at 3, and Gold at 5.

## Things I would add with more time
- Real distance-based matching using GPS instead of just blood type
- Email or SMS notifications instead of showing the OTP on screen
- Switching from SQLite to PostgreSQL for a real deployment
- Automated tests

## Notes
- Sessions expire after 30 minutes of inactivity and you'll be sent back to the login page
- To reset the database, just delete `bloodconnect.db` and run `python app.py` again
