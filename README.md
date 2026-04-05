# Kriyora

Kriyora is a Flask-based local job matching platform for workers, hirers, and admins.

## Features

- Worker registration, profile creation, job recommendations, applications, and navigation
- Hirer registration, job posting, and job management
- Admin login, search, location filters, and activity monitoring
- TF-IDF + Logistic Regression job category prediction
- Multilingual UI with client-side language switching
- Voice guidance with browser speech synthesis
- Navigation map with current location, route, distance, and travel time

## Run locally

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app:

```bash
python app.py
```

4. Open `http://127.0.0.1:5000`

## Default admin login

- Username: `admin`
- Password: `admin123`

## Notes

- SQLite database is created automatically in `data/kriyora.db`.
- The ML model is trained automatically on first run.
- Map tiles and routing use public OpenStreetMap services, so internet access is required for live navigation.
- `deep-translator` is optional at runtime. If unavailable, job descriptions remain in the original language.
