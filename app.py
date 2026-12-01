from flask import Flask, request, redirect, session, render_template_string, flash
import sqlite3
import hashlib
from datetime import date
from functools import wraps

app = Flask(__name__)
app.secret_key = "student-attendance-admin-key"

# Existing database: keep attendance.db in the same folder as app.py
DB_NAME = "attendance.db"


# ---------------- DATABASE ----------------

def get_db():
    db = sqlite3.connect(DB_NAME)
    db.row_factory = sqlite3.Row
    return db


def password_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()


def setup_database():
    db = get_db()
    c = db.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        roll TEXT UNIQUE NOT NULL,
        class TEXT,
        mobile TEXT,
        department TEXT DEFAULT 'BCA',
        semester TEXT DEFAULT 'I'
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS admins(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        username TEXT UNIQUE,
        password TEXT
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        attend_date TEXT,
        status TEXT
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS activity_attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        activity TEXT,
        attend_date TEXT,
        status TEXT
    )""")

    # Add missing columns without deleting existing records
    student_cols = {
        row["name"] for row in c.execute("PRAGMA table_info(students)")
    }

    if "department" not in student_cols:
        c.execute("ALTER TABLE students ADD COLUMN department TEXT DEFAULT 'BCA'")

    if "semester" not in student_cols:
        c.execute("ALTER TABLE students ADD COLUMN semester TEXT DEFAULT 'I'")

    admin_cols = {
        row["name"] for row in c.execute("PRAGMA table_info(admins)")
    }

    if "name" not in admin_cols:
        c.execute("ALTER TABLE admins ADD COLUMN name TEXT")

    db.commit()
    db.close()


setup_database()


# ---------------- DESIGN ----------------

STYLE = """
<meta name="viewport" content="width=device-width, initial-scale=1">

<style>
*{box-sizing:border-box}

:root{
 --wine:#64264e;
 --wine2:#84385f;
 --cream:#f5f1e9;
 --ink:#30252c;
 --muted:#8b7e85;
 --line:#eee5df;
}

body{
 margin:0;
 background:var(--cream);
 color:var(--ink);
 font-family:Arial,sans-serif;
}

.topbar{
 background:white;
 padding:16px 22px;
 display:flex;
 justify-content:space-between;
 align-items:center;
 box-shadow:0 4px 13px #ddd;
 position:relative;
 z-index:2;
}

.brand{
 color:var(--wine);
 font-weight:800;
 letter-spacing:.5px;
}

.brand small{
 display:block;
 color:var(--muted);
 font-size:10px;
 margin-top:5px;
}

.layout{
 display:flex;
 min-height:calc(100vh - 65px);
}

.sidebar{
 width:235px;
 min-width:235px;
 background:#fff;
 padding:15px;
 box-shadow:4px 0 15px #e7ded8;
}

.adminbox{
 text-align:center;
 background:#f7f0f4;
 color:var(--wine);
 padding:17px;
 border-radius:13px;
 margin-bottom:18px;
 box-shadow:0 4px 8px #e6dce2;
}

.adminbox small{
 display:block;
 color:var(--muted);
 margin-top:5px;
}

.navlink,.menu-title{
 display:block;
 width:100%;
 padding:13px;
 margin:7px 0;
 border:0;
 border-radius:10px;
 background:#faf7f4;
 color:#594650;
 text-decoration:none;
 text-align:left;
 font-weight:bold;
 font-size:13px;
 cursor:pointer;
 box-shadow:0 4px 0 #e7ded8,0 6px 10px #eee;
}

.navlink:hover,.menu-title:hover{
 background:#f0e5ed;
 color:var(--wine);
}

.navlink.active,details[open]>.menu-title{
 background:var(--wine);
 color:white;
 box-shadow:0 4px 0 #3e1731,0 7px 12px #ddd;
}

.menu-links a{
 display:block;
 padding:11px;
 margin:4px 0 4px 9px;
 border-radius:8px;
 text-decoration:none;
 color:#66545e;
 font-size:13px;
}

.menu-links a:hover{
 background:#f1e6ed;
 color:var(--wine);
}

.logout{
 display:block;
 text-align:center;
 padding:13px;
 background:#8b294b;
 color:white;
 text-decoration:none;
 border-radius:10px;
 margin-top:17px;
 box-shadow:0 4px 0 #612037;
}

.content{
 flex:1;
 min-width:0;
 padding:24px;
}

h1{
 font-family:Georgia,serif;
 font-size:38px;
 font-weight:500;
 margin:8px 0;
}

h2,h3{color:var(--wine)}

.eyebrow{
 color:var(--muted);
 font-size:10px;
 letter-spacing:2px;
 font-weight:bold;
}

.subtitle,.muted{
 color:var(--muted);
 font-size:12px;
}

.cards{
 display:grid;
 grid-template-columns:repeat(4,minmax(0,1fr));
 gap:15px;
 margin:22px 0;
}

.card{
 background:white;
 border:1px solid var(--line);
 border-radius:15px;
 padding:19px;
 box-shadow:0 5px 0 #e7ded7,0 9px 18px #e8dfd7;
}

.card.featured{
 background:linear-gradient(145deg,#51203f,#80365e);
 color:white;
}

.card.featured .number,
.card.featured .muted{color:white}

.number{
 font:40px Georgia,serif;
 color:var(--wine);
 margin:12px 0 5px;
}

.panel{
 background:white;
 padding:20px;
 margin:16px 0;
 border-radius:15px;
 border:1px solid var(--line);
 box-shadow:0 5px 0 #e8dfd8,0 9px 18px #e8dfd7;
}

.panel h2,.panel h3{
 font-family:Georgia,serif;
 margin-top:0;
}

.btn,button{
 display:inline-block;
 padding:11px 16px;
 border:0;
 border-radius:9px;
 background:var(--wine);
 color:white;
 text-decoration:none;
 font-weight:bold;
 cursor:pointer;
 box-shadow:0 4px 0 #3d1730,0 6px 10px #ddd;
 margin:4px 3px;
}

button.secondary,.btn.secondary{
 background:#eee6ed;
 color:var(--wine);
 box-shadow:0 4px 0 #d6cbd2;
}

button.danger{
 background:#a43b4d;
 box-shadow:0 4px 0 #762839;
}

input,select{
 width:100%;
 padding:12px;
 border:1px solid #ded5d9;
 border-radius:9px;
 margin:6px 0 14px;
 background:white;
 font-size:14px;
}

label{
 font-size:12px;
 font-weight:bold;
 color:#594751;
}

.form-grid{
 display:grid;
 grid-template-columns:repeat(2,minmax(0,1fr));
 gap:12px;
}

table{
 width:100%;
 border-collapse:collapse;
 font-size:13px;
}

th,td{
 padding:12px 9px;
 border-bottom:1px solid var(--line);
 text-align:left;
}

th{
 background:#f8f2f5;
 color:var(--wine);
}

.table-wrap{overflow-x:auto}

.flash{
 background:#f2e5ed;
 color:var(--wine);
 padding:12px;
 border-radius:9px;
 margin-bottom:12px;
}

.grid2{
 display:grid;
 grid-template-columns:2fr 1fr;
 gap:15px;
}

.quick a{
 display:block;
 padding:13px 4px;
 border-bottom:1px solid var(--line);
 text-decoration:none;
 color:#594751;
}

.loginbox{
 max-width:420px;
 margin:45px auto;
 padding:25px;
 background:white;
 border-radius:17px;
 box-shadow:0 6px 0 #e5dcd6,0 12px 25px #ddd;
}

@media(max-width:850px){
 .cards{grid-template-columns:repeat(2,minmax(0,1fr))}
 .grid2{grid-template-columns:1fr}
}

@media(max-width:620px){
 .layout{display:block}
 .sidebar{
  width:100%;
  min-width:0;
  max-height:330px;
  overflow-y:auto;
 }
 .content{padding:13px}
 .cards{gap:9px}
 .card{padding:13px}
 .number{font-size:30px}
 h1{font-size:31px}
 .form-grid{grid-template-columns:1fr}
 .topbar{padding:13px}
}
</style>
"""


# ---------------- COMMON PAGE ----------------

def page(content, active=""):
    username = session.get("admin", "")

    return render_template_string("""
    <!doctype html>
    <html>
    <head>
    <title>Student Attendance Management</title>
    """ + STYLE + """
    </head>

    <body>

    <header class="topbar">
      <div class="brand">
       JUHARI DEVI GIRLS P.G. COLLEGE
       <small>KANPUR · STUDENT ATTENDANCE MANAGEMENT SYSTEM</small>
      </div>
      <div class="muted">ADMIN · {{username}}</div>
    </header>

    <div class="layout">

      <aside class="sidebar">

        <div class="adminbox">
          <b>ADMIN PANEL</b>
          <small>{{username}}</small>
        </div>

        <a class="navlink {{'active' if active=='dashboard' else ''}}"
           href="/dashboard">⌂ &nbsp; Dashboard</a>

        <details {{'open' if active in ['students','add-student'] else ''}}>
          <summary class="menu-title">♟ &nbsp; Students</summary>
          <div class="menu-links">
            <a href="/students/add">＋ Add Student</a>
            <a href="/students">▤ View / Search Students</a>
          </div>
        </details>

        <details {{'open' if active in ['class-attendance','activity-attendance','history'] else ''}}>
          <summary class="menu-title">▦ &nbsp; Attendance</summary>
          <div class="menu-links">
            <a href="/attendance/class">Class Attendance</a>
            <a href="/attendance/activity">Activity Attendance</a>
            <a href="/attendance/history">Attendance History</a>
          </div>
        </details>

        <details {{'open' if active=='reports' else ''}}>
          <summary class="menu-title">▥ &nbsp; Reports</summary>
          <div class="menu-links">
            <a href="/reports">Attendance Reports</a>
          </div>
        </details>

       
    <details {{'open' if active=='admins' else ''}}>
     <summary class="menu-title">♙ &nbsp; Admin Management</summary>
  <div class="menu-links">
    <a href="/admins">＋ Register New Admin</a>
  </div>
</details>


        <a class="logout" href="/logout">↪ &nbsp; Logout</a>

      </aside>

      <main class="content">

        {% with messages=get_flashed_messages() %}
          {% for msg in messages %}
            <div class="flash">{{msg}}</div>
          {% endfor %}
        {% endwith %}

        {{content|safe}}

      </main>

    </div>
    </body>
    </html>
    """, content=content, username=username, active=active)


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "admin" not in session:
            return redirect("/")
        return function(*args, **kwargs)
    return wrapper


# ---------------- ADMIN LOGIN ----------------

@app.route("/", methods=["GET", "POST"])
def home():

    db = get_db()
    admin_count = db.execute(
        "SELECT COUNT(*) FROM admins"
    ).fetchone()[0]

    heading = "Create First Admin" if admin_count == 0 else "Admin Login"
    message = ""

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            message = "Enter username and password."

        elif admin_count == 0:

            if len(password) < 6:
                message = "Password must contain at least 6 characters."
            else:
                try:
                    db.execute(
                        "INSERT INTO admins(name,username,password) VALUES(?,?,?)",
                        (username, username, password_hash(password))
                    )
                    db.commit()
                    db.close()
                    return redirect("/")
                except sqlite3.IntegrityError:
                    message = "Username already exists."

        else:

            admin = db.execute(
                "SELECT username FROM admins WHERE username=? AND password=?",
                (username, password_hash(password))
            ).fetchone()

            if admin:
                session["admin"] = admin["username"]
                db.close()
                return redirect("/dashboard")

            message = "Incorrect username or password."

    db.close()

    return render_template_string("""
    <!doctype html>
    <html>
    <head>
    <title>Admin Login</title>
    """ + STYLE + """
    </head>
    <body>

    <header class="topbar">
      <div class="brand">
       JUHARI DEVI GIRLS P.G. COLLEGE
       <small>KANPUR · STUDENT ATTENDANCE MANAGEMENT SYSTEM</small>
      </div>
    </header>

    <div class="loginbox">
      <h2 style="text-align:center">{{heading}}</h2>
      <p class="muted" style="text-align:center">Admin access only</p>
      <p style="color:#a33">{{message}}</p>

      <form method="post">
        <label>Username</label>
        <input name="username" required>

        <label>Password</label>
        <input name="password" type="password" required>

        <button style="width:100%">
          {{'REGISTER' if first else 'LOGIN'}}
        </button>
      </form>
    </div>

    </body>
    </html>
    """, heading=heading, message=message, first=(admin_count == 0))


# PART 1 COMPLETE
# Paste PART 2 directly below this line.
# ==========================================================
# PART 2 - DASHBOARD + COMPLETE STUDENT MANAGEMENT
# ==========================================================


# ---------------- DATABASE COMPATIBILITY ----------------

def ensure_column(table, column, definition):
    db = get_db()
    columns = {
        row["name"] for row in
        db.execute(f"PRAGMA table_info({table})").fetchall()
    }

    if column not in columns:
        db.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )

    db.commit()
    db.close()


# Ensure older database versions have the required columns
ensure_column("students", "class", "TEXT")
ensure_column("students", "mobile", "TEXT")
ensure_column("students", "department", "TEXT DEFAULT 'BCA'")
ensure_column("students", "semester", "TEXT DEFAULT 'I'")

ensure_column("attendance", "student_id", "INTEGER")
ensure_column("attendance", "attend_date", "TEXT")
ensure_column("attendance", "status", "TEXT")

ensure_column("activity_attendance", "student_id", "INTEGER")
ensure_column("activity_attendance", "activity", "TEXT")
ensure_column("activity_attendance", "attend_date", "TEXT")
ensure_column("activity_attendance", "status", "TEXT")


# Copy old date column values if an older database used "date"
def copy_old_dates():
    db = get_db()

    for table in ["attendance", "activity_attendance"]:
        columns = {
            row["name"] for row in
            db.execute(f"PRAGMA table_info({table})").fetchall()
        }

        if "date" in columns and "attend_date" in columns:
            db.execute(
                f"""UPDATE {table}
                    SET attend_date = date
                    WHERE attend_date IS NULL OR attend_date = ''"""
            )

    db.commit()
    db.close()


copy_old_dates()


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():

    db = get_db()
    today = date.today().isoformat()

    total_students = db.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    present = db.execute(
        "SELECT COUNT(*) FROM attendance WHERE attend_date=? AND status='Present'",
        (today,)
    ).fetchone()[0]

    absent = db.execute(
        "SELECT COUNT(*) FROM attendance WHERE attend_date=? AND status='Absent'",
        (today,)
    ).fetchone()[0]

    late = db.execute(
        "SELECT COUNT(*) FROM attendance WHERE attend_date=? AND status='Late'",
        (today,)
    ).fetchone()[0]

    total_attendance = present + absent + late

    recent = db.execute("""
        SELECT s.name, s.roll, a.status, a.attend_date
        FROM attendance a
        LEFT JOIN students s ON s.id=a.student_id
        ORDER BY a.id DESC
        LIMIT 6
    """).fetchall()

    db.close()

    content = f"""
    <div class="eyebrow">ADMIN WORKSPACE · {today}</div>

    <h1>Dashboard</h1>
    <p class="subtitle">
      Welcome to your Student Attendance Management System.
      Manage students, attendance and reports from here.
    </p>

    <div class="cards">

      <div class="card featured">
        <div class="muted">Total Students</div>
        <div class="number">{total_students}</div>
        <small>Registered students</small>
      </div>

      <div class="card">
        <div class="muted">Present Today</div>
        <div class="number">{present}</div>
        <small>Class attendance</small>
      </div>

      <div class="card">
        <div class="muted">Absent Today</div>
        <div class="number">{absent}</div>
        <small>Class attendance</small>
      </div>

      <div class="card">
        <div class="muted">Late Today</div>
        <div class="number">{late}</div>
        <small>Class attendance</small>
      </div>

    </div>

    <div class="grid2">

      <div class="panel">
        <div class="eyebrow">RECENT ACTIVITY</div>
        <h2>Latest Attendance</h2>

        <div class="table-wrap">
        <table>
          <tr>
            <th>Student</th>
            <th>Roll No.</th>
            <th>Date</th>
            <th>Status</th>
          </tr>
    """

    if recent:
        for row in recent:
            content += f"""
            <tr>
              <td>{row['name'] or 'Deleted student'}</td>
              <td>{row['roll'] or '-'}</td>
              <td>{row['attend_date'] or '-'}</td>
              <td>{row['status'] or '-'}</td>
            </tr>
            """
    else:
        content += """
        <tr><td colspan="4">No attendance records yet.</td></tr>
        """

    content += """
        </table>
        </div>
      </div>

      <div class="panel quick">
        <div class="eyebrow">QUICK ACCESS</div>
        <h2>Shortcuts</h2>
        <a href="/students/add">＋ Add New Student</a>
        <a href="/students">▤ View Students</a>
        <a href="/attendance/class">▦ Mark Class Attendance</a>
        <a href="/attendance/activity">✦ Activity Attendance</a>
        <a href="/reports">▥ View Reports</a>
      </div>

    </div>
    """

    return page(content, "dashboard")


# ---------------- ADD STUDENT ----------------

@app.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll = request.form.get("roll", "").strip()
        department = request.form.get("department", "").strip()
        custom_department = request.form.get(
            "custom_department", ""
        ).strip()
        semester = request.form.get("semester", "").strip()
        mobile = request.form.get("mobile", "").strip()

        if department == "Other":
            department = custom_department

        if not all([name, roll, department, semester]):
            flash("Please fill all required fields.")
            return redirect("/students/add")

        db = get_db()

        try:
            db.execute("""
                INSERT INTO students
                (name, roll, department, semester, mobile, class)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name, roll, department, semester, mobile, department
            ))

            db.commit()
            flash("Student added successfully!")

        except sqlite3.IntegrityError:
            flash("This roll number already exists.")

        except sqlite3.Error as error:
            flash("Database error: " + str(error))

        finally:
            db.close()

        return redirect("/students/add")

    content = """
    <div class="eyebrow">STUDENT MANAGEMENT</div>
    <h1>Add Student</h1>
    <p class="subtitle">Register a new student in the college database.</p>

    <div class="panel">
      <h2>Student Information</h2>

      <form method="post">

        <div class="form-grid">

          <div>
            <label>Student Name *</label>
            <input name="name" placeholder="Enter full name" required>
          </div>

          <div>
            <label>Roll Number *</label>
            <input name="roll" placeholder="Enter roll number" required>
          </div>

          <div>
            <label>Department *</label>
            <select name="department" id="department" required
                    onchange="showOtherDepartment()">
              <option value="">Select Department</option>
              <option>BCA</option>
              <option>BBA</option>
              <option>B.Com</option>
              <option>Other</option>
            </select>

            <div id="otherDepartment" style="display:none">
              <label>Enter Department Name</label>
              <input name="custom_department"
                     placeholder="Department name">
            </div>
          </div>

          <div>
            <label>Semester *</label>
            <select name="semester" required>
              <option value="">Select Semester</option>
              <option>I</option>
              <option>II</option>
              <option>III</option>
              <option>IV</option>
              <option>V</option>
              <option>VI</option>
            </select>
          </div>

          <div>
            <label>Mobile Number</label>
            <input name="mobile" type="tel"
                   maxlength="15" placeholder="Enter mobile number">
          </div>

        </div>

        <button type="submit">＋ Save Student</button>
        <a class="btn secondary" href="/students">View Students</a>

      </form>
    </div>

    <script>
    function showOtherDepartment(){
      const value = document.getElementById("department").value;
      const box = document.getElementById("otherDepartment");
      box.style.display = value === "Other" ? "block" : "none";
    }
    </script>
    """

    return page(content, "add-student")


# ---------------- VIEW AND SEARCH STUDENTS ----------------

@app.route("/students")
@login_required
def students():

    search = request.args.get("search", "").strip()

    db = get_db()

    if search:
        rows = db.execute("""
            SELECT * FROM students
            WHERE name LIKE ? OR roll LIKE ?
               OR department LIKE ? OR semester LIKE ?
            ORDER BY id DESC
        """, (
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"
        )).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM students ORDER BY id DESC"
        ).fetchall()

    total = db.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    db.close()

    content = f"""
    <div class="eyebrow">STUDENT DIRECTORY</div>
    <h1>Students</h1>
    <p class="subtitle">Search, edit and manage registered students.</p>

    <div class="cards">
      <div class="card featured">
        <div class="muted">Total Registered</div>
        <div class="number">{total}</div>
        <small>Students in database</small>
      </div>
    </div>

    <div class="panel">
      <form method="get">
        <label>Search by name, roll number, department or semester</label>
        <input name="search" value="{search}"
               placeholder="Type to search...">
        <button type="submit">⌕ Search</button>
        <a class="btn secondary" href="/students">Reset</a>
        <a class="btn" href="/students/add">＋ Add Student</a>
      </form>
    </div>

    <div class="panel">
      <h2>Student Records</h2>
      <div class="table-wrap">
      <table>
        <tr>
          <th>Roll No.</th>
          <th>Name</th>
          <th>Department</th>
          <th>Semester</th>
          <th>Mobile</th>
          <th>Actions</th>
        </tr>
    """

    if rows:
        for student in rows:
            sid = student["id"]
            content += f"""
            <tr>
              <td>{student['roll'] or ''}</td>
              <td>{student['name'] or ''}</td>
              <td>{student['department'] or ''}</td>
              <td>{student['semester'] or ''}</td>
              <td>{student['mobile'] or '-'}</td>
              <td>
                <a class="btn secondary"
                   href="/students/edit/{sid}">Edit</a>

                <form method="post"
                      action="/students/delete/{sid}"
                      style="display:inline"
                      onsubmit="return confirm('Delete this student and their attendance records?')">
                  <button class="danger" type="submit">Delete</button>
                </form>
              </td>
            </tr>
            """
    else:
        content += """
        <tr><td colspan="6">No student records found.</td></tr>
        """

    content += """
      </table>
      </div>
    </div>
    """

    return page(content, "students")


# ---------------- EDIT STUDENT ----------------

@app.route("/students/edit/<int:sid>", methods=["GET", "POST"])
@login_required
def edit_student(sid):

    db = get_db()

    student = db.execute(
        "SELECT * FROM students WHERE id=?",
        (sid,)
    ).fetchone()

    if not student:
        db.close()
        flash("Student not found.")
        return redirect("/students")

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll = request.form.get("roll", "").strip()
        department = request.form.get("department", "").strip()
        semester = request.form.get("semester", "").strip()
        mobile = request.form.get("mobile", "").strip()

        if not all([name, roll, department, semester]):
            db.close()
            flash("Please fill all required fields.")
            return redirect(f"/students/edit/{sid}")

        try:
            db.execute("""
                UPDATE students
                SET name=?, roll=?, department=?,
                    semester=?, mobile=?, class=?
                WHERE id=?
            """, (
                name, roll, department, semester,
                mobile, department, sid
            ))

            db.commit()
            flash("Student details updated successfully!")
            db.close()
            return redirect("/students")

        except sqlite3.IntegrityError:
            flash("This roll number is already used.")
            db.close()
            return redirect(f"/students/edit/{sid}")

    db.close()

    content = f"""
    <div class="eyebrow">STUDENT MANAGEMENT</div>
    <h1>Edit Student</h1>

    <div class="panel">
      <h2>Update Student Information</h2>

      <form method="post">

        <label>Student Name *</label>
        <input name="name" value="{student['name'] or ''}" required>

        <label>Roll Number *</label>
        <input name="roll" value="{student['roll'] or ''}" required>

        <label>Department *</label>
        <select name="department" required>
          <option value="BCA" {'selected' if student['department']=='BCA' else ''}>BCA</option>
          <option value="BBA" {'selected' if student['department']=='BBA' else ''}>BBA</option>
          <option value="B.Com" {'selected' if student['department']=='B.Com' else ''}>B.Com</option>
          <option value="Other" {'selected' if student['department']=='Other' else ''}>Other</option>
        </select>

        <label>Semester *</label>
        <select name="semester" required>
          {''.join(f'<option value="{s}" {"selected" if student["semester"]==s else ""}>{s}</option>' for s in ["I","II","III","IV","V","VI"])}
        </select>

        <label>Mobile Number</label>
        <input name="mobile" value="{student['mobile'] or ''}">

        <button type="submit">Save Changes</button>
        <a class="btn secondary" href="/students">Cancel</a>

      </form>
    </div>
    """

    return page(content, "students")


# ---------------- DELETE STUDENT ----------------

@app.route("/students/delete/<int:sid>", methods=["POST"])
@login_required
def delete_student(sid):

    db = get_db()

    db.execute(
        "DELETE FROM attendance WHERE student_id=?",
        (sid,)
    )

    db.execute(
        "DELETE FROM activity_attendance WHERE student_id=?",
        (sid,)
    )

    db.execute(
        "DELETE FROM students WHERE id=?",
        (sid,)
    )

    db.commit()
    db.close()

    flash("Student and related attendance records deleted.")
    return redirect("/students")


# PART 2 COMPLETE
# Paste PART 3 directly below this line.
# ==========================================================
# PART 3 - ATTENDANCE + HISTORY + REPORTS + SETTINGS
# ==========================================================


# ---------------- MARK ATTENDANCE ----------------

@app.route("/attendance/<kind>", methods=["GET", "POST"])
@login_required
def mark_attendance(kind):

    if kind not in ("class", "activity"):
        return redirect("/dashboard")

    is_activity = kind == "activity"

    table = "activity_attendance" if is_activity else "attendance"

    selected_date = request.values.get(
        "attend_date", date.today().isoformat()
    )

    activity = request.values.get(
        "activity", "Cultural Activities"
    )

    activity_options = [
        "Cultural Activities",
        "Sports Activities",
        "Seminar",
        "Workshop",
        "College Events",
        "Other Activities"
    ]

    db = get_db()

    students_list = db.execute(
        "SELECT id,name,roll,department,semester FROM students ORDER BY name"
    ).fetchall()

    # Save attendance
    if request.method == "POST":

        try:
            date.fromisoformat(selected_date)
        except ValueError:
            db.close()
            flash("Please select a valid date.")
            return redirect("/attendance/" + kind)

        if is_activity and activity not in activity_options:
            activity = "Other Activities"

        custom_activity = request.form.get(
            "custom_activity", ""
        ).strip()

        if is_activity and activity == "Other Activities":
            if custom_activity:
                activity = custom_activity

        try:
            for student in students_list:

                status = request.form.get(
                    f"status_{student['id']}", "Present"
                )

                if status not in ["Present", "Absent", "Late"]:
                    status = "Present"

                if is_activity:

                    db.execute("""
                        DELETE FROM activity_attendance
                        WHERE student_id=?
                        AND attend_date=?
                        AND activity=?
                    """, (
                        student["id"], selected_date, activity
                    ))

                    db.execute("""
                        INSERT INTO activity_attendance
                        (student_id, activity, attend_date, status)
                        VALUES (?, ?, ?, ?)
                    """, (
                        student["id"], activity,
                        selected_date, status
                    ))

                else:

                    db.execute("""
                        DELETE FROM attendance
                        WHERE student_id=? AND attend_date=?
                    """, (
                        student["id"], selected_date
                    ))

                    db.execute("""
                        INSERT INTO attendance
                        (student_id, attend_date, status)
                        VALUES (?, ?, ?)
                    """, (
                        student["id"], selected_date, status
                    ))

            db.commit()
            flash("Attendance saved successfully!")

        except sqlite3.Error as error:
            db.rollback()
            flash("Unable to save attendance: " + str(error))

        finally:
            db.close()

        if is_activity:
            return redirect(
                "/attendance/activity?attend_date="
                + selected_date
            )

        return redirect(
            "/attendance/class?attend_date=" + selected_date
        )

    # Load already saved attendance
    if is_activity:

        saved = db.execute("""
            SELECT student_id,status
            FROM activity_attendance
            WHERE attend_date=? AND activity=?
        """, (
            selected_date, activity
        )).fetchall()

    else:

        saved = db.execute("""
            SELECT student_id,status
            FROM attendance
            WHERE attend_date=?
        """, (
            selected_date,
        )).fetchall()

    saved_status = {
        row["student_id"]: row["status"]
        for row in saved
    }

    db.close()

    rows = ""

    for student in students_list:

        sid = student["id"]

        current_status = saved_status.get(
            sid, "Present"
        )

        options = ""

        for status in ["Present", "Absent", "Late"]:

            selected = (
                "selected"
                if current_status == status
                else ""
            )

            options += (
                f'<option value="{status}" {selected}>'
                f'{status}</option>'
            )

        rows += f"""
        <tr>
          <td>{student['name']}</td>
          <td>{student['roll']}</td>
          <td>{student['department'] or '-'}</td>
          <td>
            <select name="status_{sid}">
              {options}
            </select>
          </td>
        </tr>
        """

    if not rows:
        rows = """
        <tr>
          <td colspan="4">
            No students found. Please add students first.
          </td>
        </tr>
        """

    activity_html = ""

    if is_activity:

        activity_options_html = ""

        for option in activity_options:

            selected = (
                "selected"
                if activity == option
                else ""
            )

            activity_options_html += (
                f'<option value="{option}" {selected}>'
                f'{option}</option>'
            )

        activity_html = f"""
        <label>Activity Category</label>

        <select name="activity" id="activity"
                onchange="showCustomActivity()">
          {activity_options_html}
        </select>

        <div id="customActivity" style="display:none">
          <label>Other Activity Name</label>
          <input name="custom_activity"
                 placeholder="Enter activity name">
        </div>

        <script>
        function showCustomActivity(){{
          const value = document.getElementById("activity").value;
          document.getElementById("customActivity").style.display =
            value === "Other Activities" ? "block" : "none";
        }}
        showCustomActivity();
        </script>
        """

    heading = (
        "Activity Attendance"
        if is_activity
        else "Class Attendance"
    )

    content = f"""
    <div class="eyebrow">ATTENDANCE MANAGEMENT</div>

    <h1>{heading}</h1>

    <p class="subtitle">
      Select date and mark each student's attendance.
    </p>

    <div class="panel">

      <form method="post">

        <label>Attendance Date</label>

        <input type="date"
               name="attend_date"
               value="{selected_date}"
               required>

        {activity_html}

        <div class="table-wrap">

        <table>
          <tr>
            <th>Student Name</th>
            <th>Roll Number</th>
            <th>Department</th>
            <th>Status</th>
          </tr>

          {rows}

        </table>

        </div>

        <br>

        <button type="button" class="secondary"
          onclick="setAll('Present')">
          All Present
        </button>

        <button type="button" class="secondary"
          onclick="setAll('Absent')">
          All Absent
        </button>

        <button type="button" class="secondary"
          onclick="setAll('Late')">
          All Late
        </button>

        <br><br>

        <button type="submit">
          Save Attendance
        </button>

      </form>

    </div>

    <script>
    function setAll(value){{
      document.querySelectorAll(
        'select[name^="status_"]'
      ).forEach(function(element){{
        element.value = value;
      }});
    }}
    </script>
    """

    active = (
        "activity-attendance"
        if is_activity
        else "class-attendance"
    )

    return page(content, active)


# ---------------- ATTENDANCE HISTORY ----------------

@app.route("/attendance/history")
@login_required
def attendance_history():

    kind = request.args.get("kind", "class")

    if kind not in ["class", "activity"]:
        kind = "class"

    db = get_db()

    if kind == "activity":

        records = db.execute("""
            SELECT
                a.attend_date,
                s.name,
                s.roll,
                a.activity,
                a.status
            FROM activity_attendance a
            LEFT JOIN students s
            ON s.id=a.student_id
            ORDER BY a.attend_date DESC, a.id DESC
            LIMIT 500
        """).fetchall()

    else:

        records = db.execute("""
            SELECT
                a.attend_date,
                s.name,
                s.roll,
                a.status
            FROM attendance a
            LEFT JOIN students s
            ON s.id=a.student_id
            ORDER BY a.attend_date DESC, a.id DESC
            LIMIT 500
        """).fetchall()

    db.close()

    content = """
    <div class="eyebrow">ATTENDANCE RECORDS</div>

    <h1>Attendance History</h1>

    <div class="panel">

      <a class="btn" href="/attendance/history?kind=class">
        Class History
      </a>

      <a class="btn secondary"
         href="/attendance/history?kind=activity">
        Activity History
      </a>

      <br><br>

      <div class="table-wrap">

      <table>
        <tr>
          <th>Date</th>
          <th>Student</th>
          <th>Roll Number</th>
          <th>Type / Activity</th>
          <th>Status</th>
        </tr>
    """

    if records:

        for record in records:

            activity_name = (
                record["activity"]
                if kind == "activity"
                else "Class"
            )

            content += f"""
            <tr>
              <td>{record['attend_date'] or '-'}</td>
              <td>{record['name'] or 'Student not found'}</td>
              <td>{record['roll'] or '-'}</td>
              <td>{activity_name or '-'}</td>
              <td>{record['status'] or '-'}</td>
            </tr>
            """

    else:

        content += """
        <tr>
          <td colspan="5">No attendance records available.</td>
        </tr>
        """

    content += """
      </table>

      </div>
    </div>
    """

    return page(content, "history")


# ---------------- ATTENDANCE REPORTS ----------------

@app.route("/reports")
@login_required
def reports():

    db = get_db()

    records = db.execute("""
        SELECT
            s.id,
            s.name,
            s.roll,

            COUNT(a.id) AS total,

            SUM(
                CASE WHEN a.status='Present'
                THEN 1 ELSE 0 END
            ) AS present,

            SUM(
                CASE WHEN a.status='Absent'
                THEN 1 ELSE 0 END
            ) AS absent,

            SUM(
                CASE WHEN a.status='Late'
                THEN 1 ELSE 0 END
            ) AS late

        FROM students s

        LEFT JOIN attendance a
        ON s.id=a.student_id

        GROUP BY s.id

        ORDER BY s.name
    """).fetchall()

    activity_count = db.execute(
        "SELECT COUNT(*) FROM activity_attendance"
    ).fetchone()[0]

    db.close()

    total_students = len(records)
    body = ""

    for student in records:

        total = student["total"] or 0
        present = student["present"] or 0
        absent = student["absent"] or 0
        late = student["late"] or 0

        attended = present + late

        percentage = (
            round(attended * 100 / total, 1)
            if total > 0
            else 0
        )

        body += f"""
        <tr>
          <td>{student['name']}</td>
          <td>{student['roll']}</td>
          <td>{total}</td>
          <td>{present}</td>
          <td>{absent}</td>
          <td>{late}</td>
          <td><b>{percentage}%</b></td>
        </tr>
        """

    if not body:
        body = """
        <tr>
          <td colspan="7">No student records available.</td>
        </tr>
        """

    content = f"""
    <div class="eyebrow">ANALYTICS AND PERFORMANCE</div>

    <h1>Attendance Reports</h1>

    <p class="subtitle">
      Student-wise attendance summary and percentage.
    </p>

    <div class="cards">

      <div class="card featured">
        <div class="muted">Total Students</div>
        <div class="number">{total_students}</div>
      </div>

      <div class="card">
        <div class="muted">Activity Records</div>
        <div class="number">{activity_count}</div>
      </div>

    </div>

    <div class="panel">

      <h2>Student Attendance Summary</h2>

      <p class="muted">
        Percentage = (Present + Late) ÷ Total class attendance × 100.
        Activity attendance is reported separately in the history section.
      </p>

      <div class="table-wrap">

      <table>

        <tr>
          <th>Student</th>
          <th>Roll No.</th>
          <th>Total</th>
          <th>Present</th>
          <th>Absent</th>
          <th>Late</th>
          <th>Percentage</th>
        </tr>

        {body}

      </table>

      </div>

    </div>
    """

    return page(content, "reports")


# ---------------- ADMIN SETTINGS ----------------

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():

    db = get_db()

    admin = db.execute(
        "SELECT * FROM admins WHERE username=?",
        (session["admin"],)
    ).fetchone()

    if request.method == "POST":

        current_password = request.form.get(
            "current_password", ""
        )

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not admin:
            flash("Admin account not found.")

        elif password_hash(current_password) != admin["password"]:
            flash("Current password is incorrect.")

        elif len(new_password) < 6:
            flash("New password must be at least 6 characters.")

        elif new_password != confirm_password:
            flash("New passwords do not match.")

        else:

            db.execute("""
                UPDATE admins
                SET password=?
                WHERE username=?
            """, (
                password_hash(new_password),
                session["admin"]
            ))

            db.commit()

            flash("Password changed successfully!")

    db.close()

    content = f"""
    <div class="eyebrow">ADMINISTRATION</div>

    <h1>Settings</h1>

    <div class="panel">

      <h2>Admin Profile</h2>

      <p><b>Username:</b> {session['admin']}</p>

      <p class="muted">
        Only the administrator can access this system.
      </p>

    </div>

    <div class="panel">

      <h2>Change Password</h2>

      <form method="post">

        <label>Current Password</label>
        <input type="password"
               name="current_password"
               required>

        <label>New Password</label>
        <input type="password"
               name="new_password"
               minlength="6"
               required>

        <label>Confirm New Password</label>
        <input type="password"
               name="confirm_password"
               minlength="6"
               required>

        <button type="submit">
          Update Password
        </button>

      </form>

    </div>
    """

    return page(content, "settings")


# ---------------- LOGOUT ----------------

@app.route("/logout")
@login_required
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect("/")


# ---------------- ADMIN MANAGEMENT ----------------

@app.route("/admins", methods=["GET", "POST"])
@login_required
def admin_management():

    db = get_db()
    message = ""

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not name or not username or not password:
            message = "Please fill all fields."

        elif len(password) < 6:
            message = "Password must contain at least 6 characters."

        elif password != confirm:
            message = "Passwords do not match."

        else:
            try:
                db.execute("""
                    INSERT INTO admins(name, username, password)
                    VALUES (?, ?, ?)
                """, (name, username, password_hash(password)))

                db.commit()
                flash("New Admin registered successfully!")
                db.close()
                return redirect("/admins")

            except sqlite3.IntegrityError:
                message = "This username already exists."

    admins = db.execute("""
        SELECT id, name, username
        FROM admins
        ORDER BY id
    """).fetchall()

    db.close()

    rows = ""

    for admin in admins:
        rows += f"""
        <tr>
          <td>{admin['name'] or '-'}</td>
          <td>{admin['username']}</td>
          <td>
            <form method="post"
                  action="/admins/delete/{admin['id']}"
                  onsubmit="return confirm('Delete this admin?')">
              <button class="danger" type="submit">
                Delete
              </button>
            </form>
          </td>
        </tr>
        """

    content = f"""
    <div class="eyebrow">ADMINISTRATION</div>
    <h1>Admin Management</h1>

    <div class="panel">
      <h2>Register New Admin</h2>

      <p style="color:#a33">{message}</p>

      <form method="post">

        <label>Full Name</label>
        <input name="name" required>

        <label>Username</label>
        <input name="username" required>

        <label>Password</label>
        <input type="password" name="password"
               minlength="6" required>

        <label>Confirm Password</label>
        <input type="password" name="confirm"
               minlength="6" required>

        <button type="submit">
          Register Admin
        </button>

      </form>
    </div>

    <div class="panel">
      <h2>Registered Admins</h2>

      <div class="table-wrap">
        <table>
          <tr>
            <th>Name</th>
            <th>Username</th>
            <th>Action</th>
          </tr>
          {rows}
        </table>
      </div>
    </div>
    """

    return page(content, "admins")


@app.route("/admins/delete/<int:admin_id>", methods=["POST"])
@login_required
def delete_admin(admin_id):

    db = get_db()

    admin = db.execute(
        "SELECT * FROM admins WHERE id=?",
        (admin_id,)
    ).fetchone()

    count = db.execute(
        "SELECT COUNT(*) FROM admins"
    ).fetchone()[0]

    if not admin:
        flash("Admin not found.")

    elif admin["username"] == session["admin"]:
        flash("You cannot delete your own account.")

    elif count <= 1:
        flash("At least one Admin account must remain.")

    else:
        db.execute(
            "DELETE FROM admins WHERE id=?",
            (admin_id,)
        )
        db.commit()
        flash("Admin deleted successfully.")

    db.close()

    return redirect("/admins")

# ---------------- START APPLICATION ----------------

if __name__ == "__main__":

    print("Student Attendance Management System")
    print("Open this address in your mobile browser:")
    print("http://127.0.0.1:5000")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )