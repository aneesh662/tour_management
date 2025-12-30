from flask import Flask, render_template, request, redirect, session
import sqlite3, os
from datetime import date
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB = "database.db"

# ================= DATABASE =================
def db():
    return sqlite3.connect(DB)

def column_exists(table, column):
    con = db()
    cols = [c[1] for c in con.execute(f"PRAGMA table_info({table})")]
    con.close()
    return column in cols

def init_db():
    con = db()

    con.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS tours(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        location TEXT,
        price REAL,
        days INTEGER,
        image TEXT,
        persons INTEGER
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        email TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        tour_id INTEGER,
        booking_date TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        amount REAL,
        expense_date TEXT
    )""")

    if not column_exists("expenses", "tour_id"):
        con.execute("ALTER TABLE expenses ADD COLUMN tour_id INTEGER")

    con.execute("""
    CREATE TABLE IF NOT EXISTS other_income(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        amount REAL,
        income_date TEXT
    )""")

    # Default users
    con.execute("""
        INSERT OR IGNORE INTO users (id,username,password,role)
        VALUES (1,'admin','admin123','admin')
    """)
    con.execute("""
        INSERT OR IGNORE INTO users (id,username,password,role)
        VALUES (2,'staff','staff123','staff')
    """)

    con.commit()
    con.close()

# ================= HELPERS =================
def login_required():
    return "user" in session

def admin_only():
    return session.get("role") == "admin"

def staff_only():
    return session.get("role") == "staff"

# ================= LOGIN =================
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        con = db()
        user = con.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (request.form["username"], request.form["password"])
        ).fetchone()
        con.close()

        if user:
            session["user"] = user[1]
            session["role"] = user[3]
            return redirect("/")
        return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ================= DASHBOARD =================
@app.route("/")
def dashboard():
    if not login_required():
        return redirect("/login")
    return render_template(
        "dashboard_admin.html" if admin_only() else "dashboard_user.html"
    )

# ================= TOURS =================
@app.route("/tours")
def tours():
    if not login_required():
        return redirect("/login")
    con = db()
    tours = con.execute("SELECT * FROM tours").fetchall()
    con.close()
    return render_template("tours.html", tours=tours)

@app.route("/add-tour", methods=["GET","POST"])
def add_tour():
    if not admin_only():
        return "Access Denied"

    if request.method == "POST":
        img = request.files["image"]
        filename = secure_filename(img.filename)
        img.save(os.path.join(UPLOAD_FOLDER, filename))

        con = db()
        con.execute("""
            INSERT INTO tours (name,location,price,days,image,persons)
            VALUES (?,?,?,?,?,?)
        """, (
            request.form["name"],
            request.form["location"],
            request.form["price"],
            request.form["days"],
            filename,
            request.form["persons"]
        ))
        con.commit()
        con.close()
        return redirect("/tours")

    return render_template("add_tour.html")

@app.route("/edit-tour/<int:id>", methods=["GET","POST"])
def edit_tour(id):
    if not admin_only():
        return "Access Denied"

    con = db()
    tour = con.execute("SELECT * FROM tours WHERE id=?", (id,)).fetchone()

    if request.method == "POST":
        image = request.files.get("image")
        if image and image.filename:
            filename = secure_filename(image.filename)
            image.save(os.path.join(UPLOAD_FOLDER, filename))
            con.execute("""
                UPDATE tours SET name=?,location=?,price=?,days=?,image=?,persons=?
                WHERE id=?
            """, (
                request.form["name"], request.form["location"],
                request.form["price"], request.form["days"],
                filename, request.form["persons"], id
            ))
        else:
            con.execute("""
                UPDATE tours SET name=?,location=?,price=?,days=?,persons=?
                WHERE id=?
            """, (
                request.form["name"], request.form["location"],
                request.form["price"], request.form["days"],
                request.form["persons"], id
            ))

        con.commit()
        con.close()
        return redirect("/tours")

    con.close()
    return render_template("edit_tour.html", tour=tour)

@app.route("/delete-tour/<int:id>")
def delete_tour(id):
    if not admin_only():
        return "Access Denied"
    con = db()
    con.execute("DELETE FROM tours WHERE id=?", (id,))
    con.commit()
    con.close()
    return redirect("/tours")

# ================= CUSTOMERS =================
@app.route("/customers")
def customers():
    if not login_required():
        return redirect("/login")
    con = db()
    customers = con.execute("SELECT * FROM customers").fetchall()
    con.close()
    return render_template("customers.html", customers=customers)

@app.route("/add-customer", methods=["GET","POST"])
def add_customer():
    if not login_required():
        return redirect("/login")

    if request.method == "POST":
        con = db()
        con.execute("""
            INSERT INTO customers (name,phone,email)
            VALUES (?,?,?)
        """, (
            request.form["name"],
            request.form["phone"],
            request.form["email"]
        ))
        con.commit()
        con.close()
        return redirect("/customers")

    return render_template("add_customer.html")

@app.route("/edit-customer/<int:id>", methods=["GET","POST"])
def edit_customer(id):
    if not admin_only():
        return "Access Denied"

    con = db()
    cust = con.execute("SELECT * FROM customers WHERE id=?", (id,)).fetchone()

    if request.method == "POST":
        con.execute("""
            UPDATE customers SET name=?,phone=?,email=? WHERE id=?
        """, (
            request.form["name"],
            request.form["phone"],
            request.form["email"],
            id
        ))
        con.commit()
        con.close()
        return redirect("/customers")

    con.close()
    return render_template("edit_customer.html", cust=cust)

@app.route("/delete-customer/<int:id>")
def delete_customer(id):
    if not admin_only():
        return "Access Denied"
    con = db()
    con.execute("DELETE FROM customers WHERE id=?", (id,))
    con.commit()
    con.close()
    return redirect("/customers")

# ================= BOOKINGS =================
@app.route("/available-tours")
def available_tours():
    if not staff_only():
        return redirect("/")
    con = db()
    tours = con.execute("SELECT * FROM tours").fetchall()
    con.close()
    return render_template("available_tours.html", tours=tours)

@app.route("/bookings")
def bookings():
    if not login_required():
        return redirect("/login")
    con = db()
    bookings = con.execute("""
        SELECT bookings.id, customers.name, tours.name,
               tours.price, bookings.booking_date
        FROM bookings
        JOIN customers ON customers.id = bookings.customer_id
        JOIN tours ON tours.id = bookings.tour_id
    """).fetchall()
    con.close()
    return render_template("bookings.html", bookings=bookings)

@app.route("/add-booking", methods=["GET","POST"])
def add_booking():
    if not staff_only():
        return redirect("/")

    con = db()
    customers = con.execute("SELECT * FROM customers").fetchall()
    tours = con.execute("SELECT * FROM tours").fetchall()
    selected_tour = request.args.get("tour_id")

    if request.method == "POST":
        con.execute("""
            INSERT INTO bookings (customer_id,tour_id,booking_date)
            VALUES (?,?,?)
        """, (
            request.form["customer_id"],
            request.form["tour_id"],
            date.today()
        ))
        con.commit()
        con.close()
        return redirect("/bookings")

    con.close()
    return render_template(
        "add_booking.html",
        customers=customers,
        tours=tours,
        selected_tour=selected_tour
    )

@app.route("/edit-booking/<int:id>", methods=["GET","POST"])
def edit_booking(id):
    if not admin_only():
        return "Access Denied"

    con = db()
    booking = con.execute(
        "SELECT * FROM bookings WHERE id=?", (id,)
    ).fetchone()
    customers = con.execute("SELECT * FROM customers").fetchall()
    tours = con.execute("SELECT * FROM tours").fetchall()

    if request.method == "POST":
        con.execute("""
            UPDATE bookings SET customer_id=?,tour_id=? WHERE id=?
        """, (
            request.form["customer_id"],
            request.form["tour_id"],
            id
        ))
        con.commit()
        con.close()
        return redirect("/bookings")

    con.close()
    return render_template(
        "edit_booking.html",
        booking=booking,
        customers=customers,
        tours=tours
    )

@app.route("/delete-booking/<int:id>")
def delete_booking(id):
    if not admin_only():
        return "Access Denied"
    con = db()
    con.execute("DELETE FROM bookings WHERE id=?", (id,))
    con.commit()
    con.close()
    return redirect("/bookings")

# ================= ACCOUNTING =================
@app.route("/add-expense", methods=["GET","POST"])
def add_expense():
    if not admin_only():
        return "Access Denied"

    con = db()
    tours = con.execute("SELECT id,name FROM tours").fetchall()

    if request.method == "POST":
        con.execute("""
            INSERT INTO expenses (tour_id,title,amount,expense_date)
            VALUES (?,?,?,?)
        """, (
            request.form["tour_id"],
            request.form["title"],
            request.form["amount"],
            date.today()
        ))
        con.commit()
        con.close()
        return redirect("/accounting-report")

    con.close()
    return render_template("add_expense.html", tours=tours)

@app.route("/add-income", methods=["GET","POST"])
def add_income():
    if not admin_only():
        return "Access Denied"

    if request.method == "POST":
        con = db()
        con.execute("""
            INSERT INTO other_income (title,amount,income_date)
            VALUES (?,?,?)
        """, (
            request.form["title"],
            request.form["amount"],
            date.today()
        ))
        con.commit()
        con.close()
        return redirect("/accounting-report")

    return render_template("add_income.html")

@app.route("/accounting-report")
def accounting_report():
    if not admin_only():
        return "Access Denied"

    con = db()
    revenue = con.execute("""
        SELECT IFNULL(SUM(tours.price),0)
        FROM bookings
        JOIN tours ON tours.id = bookings.tour_id
    """).fetchone()[0]

    expenses = con.execute("""
        SELECT IFNULL(SUM(amount),0) FROM expenses
    """).fetchone()[0]

    other_income = con.execute("""
        SELECT IFNULL(SUM(amount),0) FROM other_income
    """).fetchone()[0]

    con.close()

    net_profit = revenue + other_income - expenses

    return render_template(
        "accounting_report.html",
        revenue=revenue,
        expenses=expenses,
        other_income=other_income,
        net_profit=net_profit
    )
#================= Accounting Report ======
@app.route("/tour-profit-report")
def tour_profit_report():
    if not admin_only():
        return "Access Denied"

    con = db()

    data = con.execute("""
        SELECT
            tours.id,
            tours.name,

            COUNT(bookings.id) AS total_bookings,

            IFNULL(SUM(tours.price), 0) AS revenue,

            (
                SELECT IFNULL(SUM(expenses.amount), 0)
                FROM expenses
                WHERE expenses.tour_id = tours.id
            ) AS expenses,

            (
                IFNULL(SUM(tours.price), 0) -
                (
                    SELECT IFNULL(SUM(expenses.amount), 0)
                    FROM expenses
                    WHERE expenses.tour_id = tours.id
                )
            ) AS profit

        FROM tours
        LEFT JOIN bookings ON bookings.tour_id = tours.id
        GROUP BY tours.id
    """).fetchall()

    con.close()

    return render_template("tour_profit_report.html", data=data)

#========================Invoice================
@app.route("/invoice/<int:id>")
def invoice(id):
    if not login_required():
        return redirect("/login")

    con = db()
    data = con.execute("""
        SELECT
            customers.name,
            customers.phone,
            customers.email,
            tours.name,
            tours.location,
            tours.price,
            bookings.booking_date
        FROM bookings
        JOIN customers ON customers.id = bookings.customer_id
        JOIN tours ON tours.id = bookings.tour_id
        WHERE bookings.id=?
    """, (id,)).fetchone()
    con.close()

    return render_template("invoice.html", d=data)


# ================= RUN =================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
