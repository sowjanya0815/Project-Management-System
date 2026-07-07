from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "projectmanagement123"

DATABASE = "project_management.db"


# ==========================
# CREATE DATABASE TABLES
# ==========================

def create_tables():

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)

    # Projects Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS projects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_name TEXT NOT NULL,
        description TEXT,
        created_by INTEGER
    )
    """)

    # Tasks Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        task_name TEXT,
        assigned_to TEXT,
        status TEXT,
        due_date TEXT
    )
    """)

    # Comments Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS comments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER,
        username TEXT,
        comment TEXT
    )
    """)

    conn.commit()
    conn.close()


# ==========================
# HOME PAGE
# ==========================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================
# REGISTER
# ==========================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        try:

            cursor.execute(
                """
                INSERT INTO users(username,email,password)
                VALUES(?,?,?)
                """,
                (username, email, password)
            )

            conn.commit()

            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            conn.close()

            return "Email already exists!"

    return render_template("register.html")


# ==========================
# LOGIN
# ==========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT username
            FROM users
            WHERE email=?
            AND password=?
            """,
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            session["user"] = user[0]

            return redirect(url_for("dashboard"))

        else:

            return "Invalid Email or Password!"

    return render_template("login.html")


# ==========================
# LOGOUT
# ==========================

@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect(url_for("home"))
# ==========================
# DASHBOARD
# ==========================

@app.route("/dashboard", methods=["GET"])
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # Get Logged-in User ID
    cursor.execute(
        "SELECT id FROM users WHERE username=?",
        (session["user"],)
    )

    user = cursor.fetchone()

    if not user:
        conn.close()
        return redirect(url_for("logout"))

    user_id = user[0]

    # Search
    search = request.args.get("search", "")

    if search:

        cursor.execute("""
            SELECT id,
                   project_name,
                   description
            FROM projects
            WHERE created_by=?
            AND project_name LIKE ?
        """,
        (user_id, "%" + search + "%"))

    else:

        cursor.execute("""
            SELECT id,
                   project_name,
                   description
            FROM projects
            WHERE created_by=?
        """,
        (user_id,))

    projects = cursor.fetchall()

    # Total Projects
    cursor.execute("""
        SELECT COUNT(*)
        FROM projects
        WHERE created_by=?
    """, (user_id,))

    total_projects = cursor.fetchone()[0]

    # Total Tasks
    cursor.execute("""
        SELECT COUNT(*)
        FROM tasks
        WHERE project_id IN
        (
            SELECT id
            FROM projects
            WHERE created_by=?
        )
    """, (user_id,))

    total_tasks = cursor.fetchone()[0]

    # Completed Tasks
    cursor.execute("""
        SELECT COUNT(*)
        FROM tasks
        WHERE status='Completed'
        AND project_id IN
        (
            SELECT id
            FROM projects
            WHERE created_by=?
        )
    """, (user_id,))

    completed_tasks = cursor.fetchone()[0]

    # Pending Tasks
    cursor.execute("""
        SELECT COUNT(*)
        FROM tasks
        WHERE status='Pending'
        AND project_id IN
        (
            SELECT id
            FROM projects
            WHERE created_by=?
        )
    """, (user_id,))

    pending_tasks = cursor.fetchone()[0]

    # In Progress Tasks
    cursor.execute("""
        SELECT COUNT(*)
        FROM tasks
        WHERE status='In Progress'
        AND project_id IN
        (
            SELECT id
            FROM projects
            WHERE created_by=?
        )
    """, (user_id,))

    progress_tasks = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["user"],
        projects=projects,
        search=search,
        total_projects=total_projects,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        progress_tasks=progress_tasks
    )


# ==========================
# CREATE PROJECT
# ==========================

@app.route("/create_project", methods=["GET", "POST"])
def create_project():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE username=?",
        (session["user"],)
    )

    user_id = cursor.fetchone()[0]

    if request.method == "POST":

        project_name = request.form["project_name"]
        description = request.form["description"]

        cursor.execute("""
            INSERT INTO projects
            (
                project_name,
                description,
                created_by
            )
            VALUES(?,?,?)
        """,
        (
            project_name,
            description,
            user_id
        ))

        conn.commit()
    conn.close()

    flash("Project created successfully!", "success")

    return redirect(url_for("dashboard"))

    conn.close()

    return render_template("create_project.html")


# ==========================
# EDIT PROJECT
# ==========================

@app.route("/edit_project/<int:project_id>", methods=["GET", "POST"])
def edit_project(project_id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    if request.method == "POST":

        project_name = request.form["project_name"]
        description = request.form["description"]

        cursor.execute("""
            UPDATE projects
            SET project_name=?,
                description=?
            WHERE id=?
        """,
        (
            project_name,
            description,
            project_id
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    cursor.execute("""
        SELECT project_name,
               description
        FROM projects
        WHERE id=?
    """,
    (project_id,))

    project = cursor.fetchone()

    conn.close()

    return render_template(
        "edit_project.html",
        project=project,
        project_id=project_id
    )


# ==========================
# DELETE PROJECT
# ==========================

@app.route("/project/<int:project_id>")
def project_details(project_id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id,
               project_name,
               description
        FROM projects
        WHERE id=?
    """, (project_id,))

    project = cursor.fetchone()

    cursor.execute("""
        SELECT id,
               task_name,
               assigned_to,
               status,
               due_date
        FROM tasks
        WHERE project_id=?
    """, (project_id,))

    tasks = cursor.fetchall()

    # Statistics
    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task[3] == "Completed")
    pending_tasks = sum(1 for task in tasks if task[3] == "Pending")
    progress_tasks = sum(1 for task in tasks if task[3] == "In Progress")

    conn.close()

    return render_template(
        "project_details.html",
        project=project,
        tasks=tasks,
        project_id=project_id,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        progress_tasks=progress_tasks
    )

# ==========================
# ADD TASK
# ==========================

@app.route("/add_task/<int:project_id>", methods=["GET", "POST"])
def add_task(project_id):

    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        task_name = request.form["task_name"]
        assigned_to = request.form["assigned_to"]
        status = request.form["status"]
        due_date = request.form["due_date"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO tasks(
                project_id,
                task_name,
                assigned_to,
                status,
                due_date
            )
            VALUES(?,?,?,?,?)
        """,
        (
            project_id,
            task_name,
            assigned_to,
            status,
            due_date
        ))

        conn.commit()
        conn.close()
        flash("Task added successfully!", "success")
        return redirect(url_for("project_details", project_id=project_id))

    return render_template(
        "add_task.html",
        project_id=project_id
    )


# ==========================
# EDIT TASK
# ==========================

@app.route("/edit_task/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    if request.method == "POST":

        task_name = request.form["task_name"]
        assigned_to = request.form["assigned_to"]
        status = request.form["status"]
        due_date = request.form["due_date"]

        cursor.execute("""
            UPDATE tasks
            SET task_name=?,
                assigned_to=?,
                status=?,
                due_date=?
            WHERE id=?
        """,
        (
            task_name,
            assigned_to,
            status,
            due_date,
            task_id
        ))

        conn.commit()

        cursor.execute(
            "SELECT project_id FROM tasks WHERE id=?",
            (task_id,)
        )

        project_id = cursor.fetchone()[0]

        conn.close()
        flash("Task updated successfully!", "info")
        return redirect(url_for("project_details", project_id=project_id))

    cursor.execute("""
        SELECT task_name,
               assigned_to,
               status,
               due_date,
               project_id
        FROM tasks
        WHERE id=?
    """,
    (task_id,))

    task = cursor.fetchone()

    conn.close()

    return render_template(
        "edit_task.html",
        task=task,
        task_id=task_id
    )
# ==========================
# DELETE TASK
# ==========================

@app.route("/delete_task/<int:task_id>")
def delete_task(task_id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT project_id FROM tasks WHERE id=?",
        (task_id,)
    )

    result = cursor.fetchone()

    if result:
        project_id = result[0]

        cursor.execute(
            "DELETE FROM tasks WHERE id=?",
            (task_id,)
        )

        conn.commit()

        conn.close()
        flash("Task deleted successfully!", "warning")
        return redirect(url_for("project_details", project_id=project_id))

    conn.close()

    return redirect(url_for("dashboard"))


# ==========================
# PROFILE
# ==========================

@app.route("/profile")
def profile():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT username,
               email
        FROM users
        WHERE username=?
    """,
    (session["user"],))

    user = cursor.fetchone()

    conn.close()

    return render_template(
    "profile.html",
    username=user[0],
    email=user[1]
)

# ==========================
# CHANGE PASSWORD
# ==========================

@app.route("/change_password", methods=["GET", "POST"])
def change_password():

    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT password FROM users WHERE username=?",
            (session["user"],)
        )

        password = cursor.fetchone()

        if password and password[0] == current_password:

            cursor.execute(
                "UPDATE users SET password=? WHERE username=?",
                (new_password, session["user"])
            )

            conn.commit()
            conn.close()

            return redirect(url_for("profile"))

        conn.close()

        return "<h3>Current Password is Incorrect!</h3>"

    return render_template("change_password.html")


# ==========================
# ABOUT
# ==========================

@app.route("/about")
def about():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("about.html")


# ==========================
# CONTACT
# ==========================

@app.route("/contact")
def contact():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("contact.html")


# ==========================
# RUN APPLICATION
# ==========================

if __name__ == "__main__":

    create_tables()

    app.run(debug=True)