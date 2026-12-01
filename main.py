import os
import sqlite3
from dotenv import load_dotenv
from flask import Flask, render_template, request
from flask_wtf.csrf import CSRFProtect #CSRF protection for forms that change application data
from db import get_db_connection, log_audit_event
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash
from validators import validate_username, validate_password
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask import Flask, render_template, request, session, redirect, url_for
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["FLASK_SECRET_KEY"] # Require a secret key from the environment
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax" #Makes session cookies harder to steal or misuse.
csrf = CSRFProtect(app) #Enable CSRF protection 
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://") #limits the amount of req a user could make.


@app.route("/")
def home():
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute("SELECT role, is_active FROM users WHERE id = ?",(user_id,)).fetchone()

    finally:
        connection.close()

    if user is None or user[1] != 1:  #Reject deleted or disabled accounts.
        session.clear()
        return redirect(url_for("login")) 

    connection = get_db_connection()

    try:
        collections = connection.execute(
        "SELECT id, name, is_public FROM collections WHERE owner_id = ? ORDER BY id DESC",(user_id,)).fetchall()
    finally:
       connection.close()

    return render_template("home.html",collections=collections,is_admin=(user[0] == "admin"))

@app.route("/collections/new", methods=["GET", "POST"])
def new_collection():
    user_id = session.get("user_id")

    if user_id is None:
      return redirect(url_for("login"))

    connection = get_db_connection()

    try:
         user = connection.execute(
          "SELECT is_active FROM users WHERE id = ?",(user_id,)).fetchone()
    finally:
         connection.close()
        
    if user is None or user[0] != 1:  # Stop disabled or deleted users from creating collections.
         session.clear()
         return redirect(url_for("login"))
    
    if request.method == "POST":
        name = request.form.get("name", "").strip()

        if not 1 <= len(name) <= 100:
          return "Collection name must be between 1 and 100 characters.", 400 #giving a check for the collection name in the server.
        
        connection = get_db_connection()

        try:
           connection.execute(
             "INSERT INTO collections (owner_id, name, is_public) VALUES (?, ?, ?)",(user_id, name, 0)) #parameterized
           connection.commit()
        finally:
           connection.close()

        return redirect(url_for("home"))
    return render_template("create_collection.html")

@app.get("/collections/<int:collection_id>")
def view_collection(collection_id):
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute(
            "SELECT is_active FROM users WHERE id = ?",(user_id,)).fetchone()

        collection = None

        if user is not None and user[0] == 1:
            collection = connection.execute(
                "SELECT name FROM collections WHERE id = ? AND owner_id = ?",(collection_id, user_id)).fetchone() # Only allow users to open their own collections
    finally:
        connection.close()

    if user is None or user[0] != 1:
        session.clear()
        return redirect(url_for("login"))

    if collection is None:
        return "Collection not found.", 404
    
    connection = get_db_connection()
    try:
        anime_entries = connection.execute(
            "SELECT title, watch_status, rating, id FROM anime_entries WHERE collection_id = ? ORDER BY id DESC",(collection_id,) ).fetchall()
    finally:
        connection.close()

    return render_template( "collection.html", collection_name=collection[0], collection_id=collection_id, anime_entries=anime_entries )
                                    

@app.route("/collections/<int:collection_id>/anime/new", methods=["GET", "POST"])
def add_anime(collection_id):
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute(
            "SELECT is_active FROM users WHERE id = ?",(user_id,)).fetchone()
        
        collection = connection.execute(
            "SELECT id FROM collections WHERE id = ? AND owner_id = ?",(collection_id, user_id)).fetchone() # again, allow anime to be added to your own collection.
    finally:
        connection.close()

    if user is None or user[0] != 1:
        session.clear()
        return redirect(url_for("login"))

    if collection is None:
        return "Collection not found.", 404

    if request.method == "POST":
        title = request.form.get("title", "").strip() # Check the anime title on the server.
    
        if not 1 <= len(title) <= 150:
             return "Anime title must be between 1 and 150 characters.", 400 

        watch_status = request.form.get("watch_status", "")

        allowed_statuses = {"plan_to_watch", "watching", "completed"}

        if watch_status not in allowed_statuses:   #Only accept valid watch statuses.
            return "Invalid watch status.", 400
        
        rating_input = request.form.get("rating", "").strip()

        rating = None
        if rating_input:
          try:
             rating = int(rating_input)
          except ValueError:
             return "Rating must be a whole number.", 400
          if not 1 <= rating <= 10:
             return "Rating must be between 1 and 10.", 400
        
        connection = get_db_connection()
        try:
            connection.execute(
                "INSERT INTO anime_entries (collection_id, title, watch_status, rating) VALUES (?, ?, ?, ?)",(collection_id, title, watch_status, rating))
            connection.commit()
        finally:
            connection.close()

        return redirect(url_for("view_collection", collection_id=collection_id))
    return render_template("add_anime.html")

@app.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"]) #limits
def register():
    if request.method == "POST" : 
        print("Registration Form submitted.")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        username_valid, username_error = validate_username(username)
        password_valid, password_error = validate_password(password)

        if not username_valid:
            return render_template("register.html", error=username_error), 400 #check if username valid

        if not password_valid:
            return render_template("register.html", error=password_error), 400 #check if password valid
    
        if password != confirm_password:
            return render_template( "register.html", error="Passwords do not match."), 400 #check if both passwrod match

        password_hash = generate_password_hash(password) #hashin the password

        insert_sql = "INSERT INTO users (username, password_hash) VALUES (?, ?)"

        connection = get_db_connection()

        try:
            connection.execute(insert_sql, (username, password_hash))
            connection.commit()

        except sqlite3.IntegrityError as error:
              if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                 return render_template("register.html", error="Username is already taken."), 409 # Show a message if the username is already taken.
              raise
        
        finally:
            connection.close()
        return render_template("register.html",success="Account created successfully!"), 201

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"]) #to avoid bruteforcing
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = get_db_connection()

        try:
            user = connection.execute("SELECT id, username, password_hash," \
            " role, is_active FROM users WHERE username = ? COLLATE NOCASE",(username,)).fetchone()

        finally:
           connection.close()

        if user is None:
           log_audit_event(None, "login_failed")
           return render_template("login.html", error="Invalid username or password."), 401 #check if the user exists.
        
        if not check_password_hash(user[2], password):
           log_audit_event(user[0], "login_failed") #reecording the incorrect pasword attempts
           return render_template("login.html", error="Invalid username or password."), 401 #check if the password matches the hash

        if user[4] != 1:
           log_audit_event(user[0], "login_disabled") #record the login attempts from disabled accounts
           return render_template("login.html", error="Invalid username or password."), 401 #stops disabled accounts from logging in.
        session.clear()
        session["user_id"] = user[0] 
        log_audit_event(user[0], "login_success")

        return redirect(url_for("home"))

    return render_template("login.html")

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/collections/<int:collection_id>/anime/<int:anime_id>/edit", methods=["GET", "POST"])
def edit_anime(collection_id, anime_id):
    user_id = session.get("user_id")
    if user_id is None:   # Check if the user is logged in.
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute("SELECT is_active FROM users WHERE id = ?",(user_id,)).fetchone()    # Check if the account is still active.

        anime = None

        if user is not None and user[0] == 1: # Only find anime belonging to this user's collection.
            anime =  connection.execute(
                """
                SELECT a.title, a.watch_status, a.rating
                FROM anime_entries a
                JOIN collections c ON a.collection_id = c.id
                WHERE a.id = ? AND c.id = ? AND c.owner_id = ?
                """,
                (anime_id, collection_id, user_id)
            ).fetchone()
    finally:
        connection.close()
  
    if user is None or user[0] != 1:  # Remove the session if the account was disabled or deleted.
        session.clear()
        return redirect(url_for("login"))
    if anime is None:
        return "Anime not found.", 404


    if request.method == "POST":
        title = request.form.get("title", "").strip()
        watch_status = request.form.get("watch_status", "")
        rating_input = request.form.get("rating", "").strip()

        if not 1 <= len(title) <= 150:
            return "Invalid anime title.", 400

        allowed_statuses = {"plan_to_watch", "watching", "completed"}

        if watch_status not in allowed_statuses:
            return "Invalid watch status.", 400

        rating = None

        if rating_input:
            try:
                rating = int(rating_input)
            except ValueError:
                return "Rating must be a whole number.", 400

            if not 1 <= rating <= 10:
                return "Rating must be between 1 and 10.", 400

        connection = get_db_connection()

        try:
            
            connection.execute(
                """
                UPDATE anime_entries
                SET title = ?, watch_status = ?, rating = ?
                WHERE id = ?
                AND collection_id IN (
                    SELECT id FROM collections
                    WHERE id = ? AND owner_id = ?
                )
                """,(title, watch_status, rating, anime_id, collection_id, user_id)) # Update the anime only if the user owns its collection.
            connection.commit()
        finally:
            connection.close()

        return redirect(url_for("view_collection", collection_id=collection_id))

    return render_template("edit_anime.html", anime=anime)

@app.post("/collections/<int:collection_id>/anime/<int:anime_id>/delete")
def delete_anime(collection_id, anime_id):
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute(
            "SELECT is_active FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        deleted = None

        if user is not None and user[0] == 1: # Only delete anime from collections you own.
            deleted = connection.execute(
                """
                DELETE FROM anime_entries
                WHERE id = ?
                AND collection_id IN (
                    SELECT id FROM collections
                    WHERE id = ? AND owner_id = ?
                )
                """,
                (anime_id, collection_id, user_id)
            )
            connection.commit()
    finally:
        connection.close()

    if user is None or user[0] != 1:
        session.clear()
        return redirect(url_for("login"))

    if deleted.rowcount == 0:
        return "Anime not found.", 404

    return redirect(url_for("view_collection", collection_id=collection_id))

@app.get("/admin")
def admin_dashboard():
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute(
            "SELECT role, is_active FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()
    finally:
        connection.close()

    if user is None or user[1] != 1:
        session.clear()
        return redirect(url_for("login"))

    
    if user[0] != "admin":   
        return "Access denied.", 403 # Only admins can access this page.

    connection = get_db_connection()

    try:
        
        users = connection.execute(
            "SELECT id, username, role, is_active FROM users ORDER BY id" #Get the accounts for the admin dashboard.
        ).fetchall()

        audit_events = connection.execute(
            """
            SELECT user_id, event_type, occurred_at
            FROM audit_events
            ORDER BY id DESC
            LIMIT 50
            """
        ).fetchall()
    finally:
        connection.close()

    return render_template("admin.html", users=users, audit_events=audit_events)

@app.post("/admin/users/<int:target_user_id>/deactivate")
def deactivate_user(target_user_id):
    admin_id = session.get("user_id")

    if admin_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        admin = connection.execute(
            "SELECT role, is_active FROM users WHERE id = ?",
            (admin_id,)
        ).fetchone()

        if admin is None or admin[1] != 1:
            session.clear()
            return redirect(url_for("login"))

        
        if admin[0] != "admin":
            return "Access denied.", 403 # Only active admins can manage accounts.

        
        if admin_id == target_user_id:
            return "You cannot deactivate your own account.", 403 # Do not allow admins to disable themselves.

       
        result = connection.execute(
            "UPDATE users SET is_active = 0 WHERE id = ? AND role = 'user' AND is_active = 1",  # Only regular user accounts can be deactivated.
            (target_user_id,)
        )
        connection.commit()

        if result.rowcount == 0:
            return "User not found or cannot be deactivated.", 404

        connection.execute(
            "INSERT INTO audit_events (user_id, event_type) VALUES (?, ?)",
            (admin_id, f"account_deactivated:{target_user_id}")
        )

        connection.commit()

    finally:
        connection.close()

    log_audit_event(admin_id, f"account_deactivated:{target_user_id}") #records what admin disabed the account.

    return redirect(url_for("admin_dashboard"))

@app.post("/admin/users/<int:target_user_id>/activate")
def activate_user(target_user_id):
    admin_id = session.get("user_id")

    if admin_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        admin = connection.execute(
            "SELECT role, is_active FROM users WHERE id = ?",
            (admin_id,)
        ).fetchone()

        if admin is None or admin[1] != 1:
            session.clear()
            return redirect(url_for("login"))

        if admin[0] != "admin":
            return "Access denied.", 403

    
        result = connection.execute(               # Only reactivate disabled regular users.
            """
            UPDATE users
            SET is_active = 1
            WHERE id = ? AND role = 'user' AND is_active = 0
            """,
            (target_user_id,) 
        )
        connection.commit()

        if result.rowcount == 0:
            return "User not found or cannot be activated.", 404
        
        connection.execute(
            "INSERT INTO audit_events (user_id, event_type) VALUES (?, ?)",
            (admin_id, f"account_activated:{target_user_id}")
        )

        connection.commit()

    finally:
        connection.close()

    return redirect(url_for("admin_dashboard"))

@app.post("/collections/<int:collection_id>/rename")
def rename_collection(collection_id):
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    name = request.form.get("name", "").strip()

    if not 1 <= len(name) <= 100:
        return "Collection name must be between 1 and 100 characters.", 400
    connection = get_db_connection()

    try:
        user = connection.execute(
            "SELECT is_active FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None or user[0] != 1:
            session.clear()
            return redirect(url_for("login"))

       
        result = connection.execute(
            "UPDATE collections SET name = ? WHERE id = ? AND owner_id = ?",(name, collection_id, user_id))  # Only rename collections belonging to this user.
        connection.commit()

        if result.rowcount == 0:
            return "Collection not found.", 404

    finally:
        connection.close()

    return redirect(url_for("view_collection", collection_id=collection_id))

@app.post("/collections/<int:collection_id>/delete")
def delete_collection(collection_id):
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        user = connection.execute(
            "SELECT is_active FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None or user[0] != 1:
            session.clear()
            return redirect(url_for("login"))

        
        collection = connection.execute(
            "SELECT id FROM collections WHERE id = ? AND owner_id = ?", # Check that the collection belongs to this user.
            (collection_id, user_id)
        ).fetchone()

        if collection is None:
            return "Collection not found.", 404
        
        connection.execute(
            "DELETE FROM anime_entries WHERE collection_id = ?",(collection_id,)) # Delete its anime before deleting the collection.

        connection.execute(
            "DELETE FROM collections WHERE id = ? AND owner_id = ?",(collection_id, user_id))

        connection.commit()

    finally:
        connection.close()

    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=False)