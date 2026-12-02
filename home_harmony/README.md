# Home Harmony — Smart Home Organization System

A full-stack capstone starter application for organizing household tasks, groceries, expenses, inventory, rooms, meals and maintenance.

## Features
- User registration and login with hashed passwords and JWT authentication
- Personal records stored in SQLite (one database, separated by user)
- Create, edit, complete and delete records
- Dashboard statistics and expense summary
- Responsive interface with search and module filters
- Modules: tasks, groceries, expenses, inventory, rooms, meals and maintenance

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment:
   - Windows: `py -m venv venv` then `venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install packages: `pip install -r requirements.txt`
5. Start the app: `python app.py`
6. Open `http://127.0.0.1:5000`

Register a new account to start. Your data is saved in `instance/home_harmony.db`.

## Project structure
```
home_harmony/
  app.py
  requirements.txt
  README.md
  static/
    index.html
    style.css
    app.js
```

## API overview
- `POST /api/register` — create account
- `POST /api/login` — sign in
- `GET /api/profile` — current profile
- `GET /api/items` — list current user's records
- `POST /api/items` — add record
- `PATCH /api/items/<id>` — update record
- `DELETE /api/items/<id>` — delete record

## Notes for submission
This is a functional local capstone prototype. For public deployment, set a strong `SECRET_KEY`, use HTTPS, configure production database hosting, disable Flask debug mode, and add CSRF/rate-limiting, email verification and automated tests. AI recommendations are not connected to a paid AI API in this offline-ready version.
