# AI-Powered College Enquiry Chatbot

A lightweight college-enquiry chatbot built with HTML, CSS, JavaScript, FastAPI, MySQL, and TF-IDF/cosine similarity. It matches questions against FAQs in MySQL and records each enquiry.

> **Important:** The initial FAQ content is generic sample text, not an actual college policy. Replace it with verified information before sharing this app with students.

## Features

- Responsive chat interface with suggested questions.
- FAQ matching across admissions, fees, examinations, departments, and facilities.
- MySQL-backed FAQ storage and enquiry history.
- Unmatched questions receive a clear fallback rather than a guessed answer.
- FastAPI endpoints at `/api/chat` and `/api/health`.

## Run locally

Requirements: Python 3.10+ and Docker with Docker Compose.

1. Start MySQL:

   ```powershell
   docker compose up -d db
   ```

2. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Configure the database. The defaults match `docker-compose.yml`; for other settings, copy `.env.example` to `.env` and set the variables in your shell or IDE launch configuration. The application does not automatically load `.env` files.

   ```powershell
   $env:DB_HOST = "127.0.0.1"
   $env:DB_PORT = "3306"
   $env:DB_NAME = "college_chatbot"
   $env:DB_USER = "college_chatbot"
   $env:DB_PASSWORD = "change-me"
   ```

4. Start the API and web app:

   ```powershell
   uvicorn app.main:app --reload
   ```

5. Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Interactive API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

On first startup, the application creates the `faqs` and `enquiries` tables and inserts sample FAQs. Existing FAQs are preserved; sample questions are inserted only when their question text is not already present.

### Run a local demo without MySQL

For a temporary demo, use Python's built-in SQLite support instead of Docker/MySQL:

```powershell
$env:DB_BACKEND = "sqlite"
uvicorn app.main:app --reload
```

The app creates `data/college_chatbot.sqlite3` automatically. MySQL remains the default backend; open a new PowerShell window or run `Remove-Item Env:DB_BACKEND` before starting the MySQL-backed version.

## Add your college's verified information

Edit `SAMPLE_FAQS` in `app/seed_data.py` before the first run, or add/update rows in the MySQL `faqs` table. Each FAQ has a question, answer, category, and keywords. Include common alternate phrasings in `keywords` to improve matching. An FAQ can be hidden without deleting it by setting `is_active` to `FALSE`.

The chatbot uses TF-IDF with unigrams/bigrams and cosine similarity. Matches below the threshold in `app/nlp.py` return a fallback answer. Tune that threshold only after testing with representative student questions.

## API

- `POST /api/chat` with JSON `{"question":"How do I apply?"}` returns the answer, category, match flag, and similarity score.
- `GET /api/health` verifies that the FAQ database is reachable.
- `enquiries` stores the submitted question, answer, matched FAQ (when any), similarity, and timestamp. Avoid collecting sensitive personal information.

## Production notes

Change the example database credentials, use a managed/secured MySQL instance, configure HTTPS and appropriate request protections, and replace all sample information with verified college content before deployment.
