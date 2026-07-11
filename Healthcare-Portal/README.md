# Provincial Healthcare Information Portal

A complete, modern, responsive healthcare information portal built with
**HTML5, CSS3, Vanilla JavaScript, Python/Flask, SQLite**, and an
**AI-powered health assistant chatbot**.

## Features

- Modern responsive UI (glassmorphism, hover effects, scroll animations)
- Home page with hero search, animated statistics, featured hospitals,
  medical services, health news, testimonials, FAQ, emergency contacts,
  map embed, and weather widget
- Hospitals & Doctors directories with detail cards
- Online appointment booking system (stored in SQLite)
- Floating AI chatbot (with a full dedicated chat page) powered by the
  OpenAI API, with a rule-based offline fallback if no API key is set
- Live search across hospitals, doctors, and news
- Dark mode, back-to-top button, loading screen, health tips carousel
- Basic admin dashboard for managing hospitals, doctors, appointments, and news
- REST-style JSON API (`/api/...`) used by the frontend JavaScript

## Project Structure

```
Healthcare-Portal/
├── app.py                 # Main Flask app & routes
├── chatbot.py              # AI chatbot logic (OpenAI + fallback)
├── database.py              # SQLite schema, seed data, helpers
├── requirements.txt
├── .env.example
├── static/
│   ├── css/ (style.css, navbar.css, chatbot.css, responsive.css)
│   ├── js/  (main.js, chatbot.js, animation.js, appointment.js)
│   └── images/
├── templates/
│   ├── base.html (shared layout: navbar, footer, chatbot widget)
│   ├── index.html, hospitals.html, doctors.html, services.html,
│   │   appointment.html, chatbot.html, contact.html, news.html,
│   │   admin.html, 404.html
└── database/
    └── healthcare.db     # created automatically on first run
```

## Setup

1. **Install dependencies** (Python 3.9+ recommended):

   ```bash
   pip install -r requirements.txt
   ```

2. **Configure the AI chatbot (optional)**:

   Copy `.env.example` to `.env` and add your OpenAI API key:

   ```bash
   cp .env.example .env
   ```

   Then load it before running (e.g. with `python-dotenv`, or export the
   variables manually):

   ```bash
   export OPENAI_API_KEY=sk-...
   export OPENAI_MODEL=gpt-4o-mini
   ```

   If no API key is configured, the chatbot automatically falls back to a
   built-in rule-based responder so the site still works out of the box.

3. **Run the app**:

   ```bash
   python app.py
   ```

   The database (`database/healthcare.db`) is created and seeded
   automatically on first run.

4. Visit **http://localhost:5000** in your browser.

## API Endpoints

| Method | Endpoint                  | Description                      |
|--------|----------------------------|-----------------------------------|
| GET    | `/api/hospitals`           | List all hospitals                |
| GET    | `/api/hospitals/<id>`      | Get one hospital                  |
| GET    | `/api/doctors`             | List all doctors                  |
| GET    | `/api/news`                | List all news articles            |
| GET    | `/api/search?q=`           | Live search hospitals/doctors/news|
| POST   | `/api/appointment`         | Book an appointment               |
| POST   | `/chat`                    | Send a message to the AI chatbot  |
| GET    | `/api/chat/history`        | Get current session's chat history|

Admin CRUD endpoints are under `/api/admin/...` (see `app.py`).

## Notes

- Replace the placeholder image filenames in `static/images/` with real
  photos of your province's hospitals, doctors, and news; all templates
  automatically fall back to stock photography if an image is missing.
- This is a demo/reference project. For production use, add proper
  authentication for `/admin`, input sanitization, and HTTPS.
