from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'secret123'

# ------------------ DATABASE ------------------

def init_db():

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # USERS TABLE

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            password TEXT
        )
    ''')

    # TRIPS TABLE

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            trip_name TEXT,
            destination TEXT,
            date TEXT,
            budget INTEGER,
            status TEXT DEFAULT 'Upcoming'
        )
    ''')

    # EXPENSE TABLE

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trip_id INTEGER,
            expense_name TEXT,
            amount INTEGER
        )
    ''')

    conn.commit()
    conn.close()

init_db()

# ------------------ HOME ------------------

@app.route('/')
def home():
    return render_template('home.html')

# ------------------ LOGIN ------------------

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            session['user_email'] = email

            return redirect(url_for('dashboard'))

        else:

            return "Invalid Email or Password ❌"

    return render_template('login.html')

# ------------------ REGISTER ------------------

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, password)
        )

        conn.commit()
        conn.close()

        return redirect(url_for('login'))

    return render_template('register.html')

# ------------------ LOGOUT ------------------

@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('home'))

# ------------------ PROFILE ------------------

@app.route('/profile')
def profile():

    if 'user_email' not in session:
        return redirect(url_for('login'))

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # USER

    cursor.execute(
        "SELECT name, email FROM users WHERE email=?",
        (user_email,)
    )

    user = cursor.fetchone()

    # TOTAL TRIPS

    cursor.execute(
        "SELECT COUNT(*) FROM trips WHERE user_email=?",
        (user_email,)
    )

    total_trips = cursor.fetchone()[0]

    # TOTAL BUDGET

    cursor.execute(
        "SELECT SUM(budget) FROM trips WHERE user_email=?",
        (user_email,)
    )

    total_budget = cursor.fetchone()[0]

    if total_budget is None:
        total_budget = 0

    conn.close()

    return render_template(
        'profile.html',
        user=user,
        total_trips=total_trips,
        total_budget=total_budget
    )

# ------------------ DASHBOARD ------------------

@app.route('/dashboard')
def dashboard():

    if 'user_email' not in session:
        return redirect(url_for('login'))

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    sort = request.args.get('sort')
    search = request.args.get('search', '')

    # SORTING

    if sort == 'new':

        cursor.execute(
            """
            SELECT trip_name, destination, date, budget, status
            FROM trips
            WHERE user_email=? AND trip_name LIKE ?
            ORDER BY date DESC
            """,
            (user_email, '%' + search + '%')
        )

    elif sort == 'old':

        cursor.execute(
            """
            SELECT trip_name, destination, date, budget, status
            FROM trips
            WHERE user_email=? AND trip_name LIKE ?
            ORDER BY date ASC
            """,
            (user_email, '%' + search + '%')
        )

    elif sort == 'year':

        cursor.execute(
            """
            SELECT trip_name, destination, date, budget, status
            FROM trips
            WHERE user_email=? AND trip_name LIKE ?
            ORDER BY strftime('%Y', date) DESC
            """,
            (user_email, '%' + search + '%')
        )

    else:

        cursor.execute(
            """
            SELECT trip_name, destination, date, budget, status
            FROM trips
            WHERE user_email=? AND trip_name LIKE ?
            """,
            (user_email, '%' + search + '%')
        )

    trips = cursor.fetchall()

    # SUMMARY

    total_trips = len(trips)

    total_budget = 0
    completed_trips = 0

    for trip in trips:

        total_budget += int(trip[3])

        if trip[4] == 'Completed':
            completed_trips += 1

    # USER NAME

    cursor.execute(
        "SELECT name FROM users WHERE email=?",
        (user_email,)
    )

    user = cursor.fetchone()

    name = user[0] if user else "User"

    conn.close()

    return render_template(
        'dashboard.html',
        trips=trips,
        name=name,
        total_trips=total_trips,
        total_budget=total_budget,
        completed_trips=completed_trips
    )

# ------------------ CREATE TRIP ------------------

@app.route('/create_trip', methods=['GET', 'POST'])
def create_trip():

    if 'user_email' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':

        trip_name = request.form['trip_name']
        destination = request.form['destination']
        date = request.form['date']
        budget = request.form['budget']

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO trips
            (user_email, trip_name, destination, date, budget)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session['user_email'],
                trip_name,
                destination,
                date,
                budget
            )
        )

        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    return render_template('create_trip.html')

# ------------------ DELETE TRIP ------------------

@app.route('/delete_trip/<int:index>')
def delete_trip(index):

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM trips WHERE user_email=?",
        (user_email,)
    )

    trips = cursor.fetchall()

    trip_id = trips[index][0]

    cursor.execute(
        "DELETE FROM trips WHERE id=?",
        (trip_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('dashboard'))

# ------------------ COMPLETE TRIP ------------------

@app.route('/complete_trip/<int:index>')
def complete_trip(index):

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE trips
        SET status='Completed'
        WHERE rowid IN (
            SELECT rowid
            FROM trips
            WHERE user_email=?
            LIMIT 1 OFFSET ?
        )
        """,
        (user_email, index)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('dashboard'))

# ------------------ EDIT TRIP ------------------

@app.route('/edit_trip/<int:index>', methods=['GET', 'POST'])
def edit_trip(index):

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, trip_name, destination, date, budget
        FROM trips
        WHERE user_email=?
        """,
        (user_email,)
    )

    trips = cursor.fetchall()

    trip = trips[index]

    if request.method == 'POST':

        trip_name = request.form['trip_name']
        destination = request.form['destination']
        date = request.form['date']
        budget = request.form['budget']

        cursor.execute(
            """
            UPDATE trips
            SET trip_name=?, destination=?, date=?, budget=?
            WHERE id=?
            """,
            (
                trip_name,
                destination,
                date,
                budget,
                trip[0]
            )
        )

        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    conn.close()

    return render_template(
        'edit_trip.html',
        trip=trip[1:]
    )

# ------------------ VIEW EXPENSES ------------------

@app.route('/view_expenses/<int:index>', methods=['GET', 'POST'])
def view_expenses(index):

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # GET TRIP

    cursor.execute(
        "SELECT id FROM trips WHERE user_email=?",
        (user_email,)
    )

    trips = cursor.fetchall()

    trip_id = trips[index][0]

    # ADD EXPENSE

    if request.method == 'POST':

        expense_name = request.form['expense_name']
        amount = request.form['amount']

        cursor.execute(
            """
            INSERT INTO expenses
            (trip_id, expense_name, amount)
            VALUES (?, ?, ?)
            """,
            (trip_id, expense_name, amount)
        )

        conn.commit()

    # GET BUDGET

    cursor.execute(
        "SELECT budget FROM trips WHERE id=?",
        (trip_id,)
    )

    budget = cursor.fetchone()[0]

    # GET EXPENSES

    cursor.execute(
        """
        SELECT expense_name, amount
        FROM expenses
        WHERE trip_id=?
        """,
        (trip_id,)
    )

    expenses = cursor.fetchall()

    total = sum([e[1] for e in expenses])

    if total > budget:
        status = "Over Budget ❌"
    else:
        status = "Within Budget ✅"

    remaining = budget - total

    conn.close()

    return render_template(
        'expenses.html',
        expenses=expenses,
        total=total,
        budget=budget,
        status=status,
        remaining=remaining
    )

# ------------------ DELETE EXPENSE ------------------

@app.route('/delete_expense/<int:trip_index>/<int:expense_index>')
def delete_expense(trip_index, expense_index):

    user_email = session.get('user_email')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # GET TRIP ID

    cursor.execute(
        "SELECT id FROM trips WHERE user_email=?",
        (user_email,)
    )

    trips = cursor.fetchall()

    trip_id = trips[trip_index][0]

    # GET EXPENSE ID

    cursor.execute(
        "SELECT id FROM expenses WHERE trip_id=?",
        (trip_id,)
    )

    expenses = cursor.fetchall()

    expense_id = expenses[expense_index][0]

    # DELETE

    cursor.execute(
        "DELETE FROM expenses WHERE id=?",
        (expense_id,)
    )

    conn.commit()
    conn.close()

    return redirect(
        url_for(
            'view_expenses',
            index=trip_index
        )
    )

# ------------------ RUN ------------------

if __name__ == '__main__':
    app.run(debug=True)