##Anime Library System

##Project Overview 
Purpose: Its a web app that lets registered users to organize their anime into personal collections

##Technologies 
-Python, flask, SQLite, HTML and Jinja Template
User roles : Regular users and admins
Security Focus: authentication, authorization, input validation, secure database operations and audit login 
Access model: Collections are private to their owners. public sharing has not yet been implemented.

##Application Features

User registration: Unique username, password validation and password hashing
Authentication : Login, logout and session based authentication
Collection Management : Create, view, rename and delete collections 
Anime Management: Create, read, update and delete anime records 
Anime Details: Title, watch status, optional rating and other implemented fields 
User Permissions: Users can access and modify only their own private collection 
Administration: Admin Dashboard, account activation and deactivation 
Audit Logging: Record login attempts and admin account action.

##Security Features 

Password hashing: Werkzug password hashing; plaintext passwords arent stored
Password Policy: 8-64 characters and common passwords checks during the registration
SQL Injection Prevention: SQLite parameterized queries using ? placehodlers
CSRF protection: Flask-WTF CSRF tokens in state-changing forms
Authorization: Database ownsership cheecks before modifying collections or anime
RBAC: server side checks of user and admin privileges
Rate Limiting: Flask limiter thats limited to 5 attempts/ minute and registration 5 attempts/hour
Session Security: server side authorization checks, session clearing on login/logout and configured cookie attributes 
Input Validation: server side checks for usernames, passwords, titles, ratings and statuses
Audit logging: show id, event type and timestamp for specified security events.

##Project Structure
File/folder	Responsibility
main.py: Flask routes, authentication, user actions and authorization
db.py: SQLite connections, database initialization and audit helpers
validators.py: Validation logic for user input
database/schema.sql: Database tables and constraints
templates/: HTML and Jinja templates
instance/	: Local SQLite database storage; excluded from Git
.env: Local secret configuration; excluded from Git
.gitignore: Prevents selected local files from being committed
README.md: Project documentation

##Installation and Setup 
virtual environment 
python -m venv .venv
.\.venv\Scripts\Activate.ps1

##install dependancies
python -m pip install -r requirements.txt

##Generate a secret key 
python -c "import secrets; print(secrets.token_hex(32))"

##Local .env setting
FLASK_SECRET_KEY=YOUR_GENERATED_SECRET

##Initializing the Database 
python -c "from db import init_db; init_db()"
python main.py


##How to use the application 
1 After completing the installation steps, run python main.py and open http://127.0.0.1:5000 in a browser.
2 users can register with a unique username and password by going to http://127.0.0.1:5000/register
3 after you log in authenticated users create collections, rename them, view them and delete them. Collections are private to their owners.
4 users add anime to their collections, update watch status and ratings, and edit or delete existing entries.
5 Administrator accounts can access /admin, view registered users, activate or deactivate regular accounts, and inspect security audit logs.
6 users can log out to end their authenticated session.

##Security Testing and Results
Bandit: 500 lines, zero findings, no files skipped (main.py, validator.py,db.py)
OWASP Zap: 6 alerts: 2 medium, 2 low, 2 informational
IDOR: Other user's collection returned HTTP 404
RBAC: Regular user accessing /admin returned HTTP 403
Rate limiting: Excessive login attempts tested; document HTTP 429 if confirmed

##known limitiations
Finding: Missing Anti-MIME-Sniffing Header
Severity: Low
Recommendation: Configure the X-Content-Type-Options header with the value nosniff.

Finding: Content Security Policy (CSP) Header Not Set
Severity: Medium
Recommendation: Implement a CSP header that restricts content loading to trusted sources.

Finding: Missing Anti-Clickjacking Header
Severity: Medium
Recommendation: Implement X-Frame-Options: DENY or a suitable CSP frame-ancestors directive to prevent unauthorized websites from embedding the application.

Finding: Server Leaks Version Information
Severity: Low
Recommendation: Minimize the server information exposed through HTTP response headers and use a properly configured production server.
