# Anime Library System

## Project Overview

For my Secure Web Development project, I developed an Anime Library using Python Flask and SQLite.

The main idea of the application is to allow users to keep track of anime they have watched or are planning to watch by organising them into collections.

While developing the application, I focused on making sure users could only access their own data and that the application had basic security measures in place. These include password hashing, input validation, CSRF protection, role-based access control and audit logging.

There are two types of accounts: regular users and administrators. Collections are private to their owners.

## Technologies Used

- **Python and Flask:** Used for the backend and application routes.
- **SQLite:** Used to store user accounts, anime collections, anime entries and audit logs.
- **HTML and Jinja2:** Used to create the pages and display information from the database.
- **Werkzeug:** Used for password hashing.
- **Flask-WTF:** Used for CSRF protection.
- **Flask-Limiter:** Used to limit repeated login and registration requests.
- **python-dotenv:** Used to load the application's secret key from an environment file.

## Application Features

The application allows users to:

- Register with a unique username and password.
- Log in and log out.
- Create, view, rename and delete anime collections.
- Add anime to their collections.
- Update anime details, including watch status and ratings.
- Edit or delete anime entries.

I also implemented an administrator dashboard. Admin accounts can view registered users, activate or deactivate regular accounts and view security audit logs.

Regular users cannot access the administrator dashboard or another user's private collections.

## Security Features

I implemented several security measures throughout the development of the application.

**Password Security**

Passwords are hashed using Werkzeug before they are stored in the database. Registration requires passwords to be between 8 and 64 characters, and some common passwords are rejected.

**SQL Injection Prevention**

I used parameterized SQLite queries with `?` placeholders instead of directly including user input in SQL statements.

**CSRF Protection**

Flask-WTF is used to protect forms that make changes to the application, such as creating, editing or deleting records.

**Access Control**

Each collection is linked to its owner in the database. Ownership checks are performed before allowing a user to view or modify collections and anime entries. This helps prevent IDOR vulnerabilities.

**Role-Based Access Control**

The application has regular user and admin roles. Admin routes check the user's role before allowing access.

**Rate Limiting**

Flask-Limiter is used to restrict repeated requests:

- Login: 5 attempts per minute.
- Registration: 5 attempts per hour.

**Session Management**

Flask sessions are used to keep users logged in. Sessions are cleared during login and logout, and protected routes check the user's permissions.

**Input Validation**

I added server-side validation for usernames, passwords, collection names, anime titles, watch statuses and ratings.

**Audit Logging**

The application records events such as successful and failed logins, disabled-account login attempts and administrator actions. The logs include the event type, user ID where available and timestamp.

## Project Structure

| File / Folder | Purpose |
|---|---|
| `main.py` | Contains the Flask routes and main application functions |
| `db.py` | Handles database connections, initialization and audit logging |
| `validators.py` | Contains input validation functions |
| `database/schema.sql` | Contains the database tables and constraints |
| `templates/` | Contains the HTML pages |
| `instance/` | Stores the local SQLite database |
| `.env` | Stores the application secret key |
| `.gitignore` | Excludes local and sensitive files from Git |
| `requirements.txt` | Lists the Python packages needed to run the application |

## Installation and Setup

### 1. Download the project

Clone the repository from GitHub or download it as a ZIP file.

Open the project folder in VS Code.

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Create the database directory
New-Item -ItemType Directory -Force instance
```
Generate a secret key using:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Create a `.env` file in the main project folder and add:

```text
FLASK_SECRET_KEY= YOUR_GENERATED_SECRET(eg. e918739470ddhsfkjhdskh)
```

Replace the placeholder with your generated secret key.

### 5. Initialize the database

```powershell
python -c "from db import init_db; init_db()"
```

### 6. Run the application

```powershell
python main.py
```

Open `http://127.0.0.1:5000` in your browser.

## How to Use the Application

**Regular users**

1. Go to the registration page and create an account.
2. Log in using the account you created.
3. Create a collection for your anime.
4. Add anime to the collection and choose a watch status or rating.
5. You can edit or delete anime entries whenever needed.
6. You can also rename or delete your collections.
7. Log out when you have finished.

**Administrators**

Administrator accounts use the same login page as regular users.
(use this to create an admin acc: python -c "from db import get_db_connection; c = get_db_connection(); r = c.execute('UPDATE users SET role=? WHERE username=? AND role=?', ('admin', 'demo_admin', 'user')); c.commit(); print('Accounts updated:', r.rowcount); c.close()")

After logging in, an administrator can access the admin dashboard to view users, activate or deactivate accounts and check audit logs.

New accounts are registered as regular users by default. Administrator privileges need to be assigned separately in the local database.

## Security Testing

I used Bandit, OWASP ZAP and manual testing to check the security features of the application.

### Bandit (SAST)

I ran Bandit against `main.py`, `db.py` and `validators.py`.

**Results:**
- 500 lines of code scanned.
- 0 Low severity findings.
- 0 Medium severity findings.
- 0 High severity findings.
- No files skipped.

Bandit did not identify any issues in the Python files scanned. However, this does not mean that the application is completely free of security weaknesses.

### OWASP ZAP (DAST)

I used OWASP ZAP to perform passive security testing while interacting with the locally running application.

ZAP identified 6 alerts in total:

| Finding | Severity |
|---|---|
| Content Security Policy Header Not Set | Medium |
| Missing Anti-clickjacking Header | Medium |
| Server Leaks Version Information | Low |
| X-Content-Type-Options Header Missing | Low |
| Authentication Request Identified | Informational |
| Session Management Response Identified | Informational |

The four security warnings were documented as limitations and possible areas for improvement.

### Manual Security Testing

I also tested three of the main security features.

**1. IDOR Testing**

I logged in with a second account and tried to access a collection belonging to another user by changing the collection ID in the URL.

The application returned `404 - Collection not found`.

**2. Role-Based Access Control**

I attempted to access `/admin` while logged in as a regular user.

The application returned `403 - Forbidden`, preventing access to the administrator dashboard.

**3. Login Rate Limiting**

I submitted repeated incorrect login attempts to test whether the application would block excessive requests.

This was used to verify the login rate limit configured using Flask-Limiter.

## Known Limitations

During testing, OWASP ZAP identified a few security headers that were missing from the application.

**Missing Content Security Policy (Medium)**

The application does not currently have a CSP header. Adding one would help control which external resources the browser is allowed to load and provide additional protection against certain attacks, such as XSS.

**Missing Anti-clickjacking Header (Medium)**

The application does not currently configure `X-Frame-Options` or a CSP `frame-ancestors` rule. These could help prevent other websites from embedding the application in frames.

**Missing X-Content-Type-Options Header (Low)**

The application does not include `X-Content-Type-Options: nosniff`. Adding this header would help prevent browsers from incorrectly interpreting the content type of responses.

**Server Version Information Disclosure (Low)**

The server may reveal software information through HTTP response headers. This could provide attackers with information about the server being used.

Other limitations include using Flask's development server, in-memory rate limiting and a limited list of common passwords.

These are areas I would improve if the application were to be deployed publicly.

## References

- Flask Documentation: https://flask.palletsprojects.com/
- Werkzeug Documentation: https://werkzeug.palletsprojects.com/
- Flask-WTF Documentation: https://flask-wtf.readthedocs.io/
- Flask-Limiter Documentation: https://flask-limiter.readthedocs.io/
- SQLite Documentation: https://www.sqlite.org/docs.html
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/
- Bandit Documentation: https://bandit.readthedocs.io/
- OWASP ZAP: https://www.zaproxy.org/