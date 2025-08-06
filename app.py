from flask import Flask, render_template, request, redirect, url_for, abort
import sqlite3
from datetime import datetime

app = Flask(__name__)
DATABASE = 'database.db'

def init_db():
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS purchases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vendor TEXT,
                    currency TEXT,
                    quantity INTEGER,
                    rate REAL,
                    amount REAL,
                    expenses REAL,
                    date TEXT
                )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    phone TEXT,
                    address TEXT,
                    currency TEXT,
                    rate REAL,
                    quantity INTEGER,
                    amount REAL,
                    status TEXT,
                    comment TEXT,
                    date TEXT
                )''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("SELECT 'Purchase' AS type, vendor AS party, currency, quantity, rate, amount, date FROM purchases")
    purchases = cur.fetchall()
    cur.execute("SELECT 'Sale' AS type, name AS party, currency, quantity, rate, amount, date FROM sales")
    sales = cur.fetchall()
    all_txns = purchases + sales
    all_txns.sort(key=lambda x: datetime.strptime(x[-1], "%Y-%m-%d %H:%M:%S"), reverse=True)
    conn.close()
    return render_template("index.html", transactions=all_txns)

@app.route('/purchase', methods=['GET', 'POST'])
def purchase():
    if request.method == 'POST':
        try:
            vendor = request.form['vendor'].strip()
            currency = request.form['currency'].strip()
            quantity = int(request.form['quantity'])
            rate = round(float(request.form['rate']), 2)
            expenses = float(request.form.get('expenses', 0) or 0)
        except (ValueError, KeyError):
            return "Invalid input. Please check quantity, rate, and expenses fields.", 400

        if not vendor or not currency:
            return "Vendor and currency are required fields.", 400
        if quantity <= 0 or rate < 0 or expenses < 0:
            return "Quantity must be > 0. Rate and expenses cannot be negative.", 400

        amount = round(quantity * rate, 2)
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect(DATABASE)
        cur = conn.cursor()
        cur.execute("""INSERT INTO purchases (vendor, currency, quantity, rate, amount, expenses, date)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (vendor, currency, quantity, rate, amount, expenses, date))
        conn.commit()
        conn.close()
        return redirect(url_for('purchase'))

    return render_template('purchase.html')

@app.route('/sale', methods=['GET', 'POST'])
def sale():
    if request.method == 'POST':
        try:
            name = request.form['name'].strip()
            phone = request.form['phone'].strip()
            address = request.form['address'].strip()
            currency = request.form['currency'].strip()
            quantity = int(request.form['quantity'])
            rate = round(float(request.form['rate']), 2)
            status = request.form['type'].strip()  # matches your form field name
            comment = request.form['comment'].strip()
        except (ValueError, KeyError):
            return "Invalid input. Please check all fields and try again.", 400

        if not name or not currency:
            return "Name and currency are required fields.", 400
        if quantity <= 0 or rate < 0:
            return "Quantity must be > 0. Rate cannot be negative.", 400

        amount = round(quantity * rate, 2)
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect(DATABASE)
        cur = conn.cursor()
        cur.execute("""INSERT INTO sales (name, phone, address, currency, quantity, rate, amount, status, comment, date)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (name, phone, address, currency, quantity, rate, amount, status, comment, date))
        conn.commit()
        conn.close()
        return redirect(url_for('sale'))

    return render_template('sale.html')

@app.route('/stock')
def stock():
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()

    # Total purchases
    cur.execute('''SELECT currency, SUM(quantity), SUM(amount + IFNULL(expenses, 0))
                   FROM purchases GROUP BY currency''')
    purchases = {row[0]: {'qty': row[1], 'cost': row[2]} for row in cur.fetchall()}

    # Total sales
    cur.execute('''SELECT currency, SUM(quantity) FROM sales GROUP BY currency''')
    sales = {row[0]: row[1] for row in cur.fetchall()}

    # Compute stock
    stock_data = []
    for currency, data in purchases.items():
        purchased_qty = data['qty']
        total_cost = data['cost']
        sold_qty = sales.get(currency, 0)
        available_qty = round(purchased_qty - sold_qty, 2)
        avg_rate = round(total_cost / purchased_qty, 2) if purchased_qty else 0

        if available_qty > 0:
            stock_data.append({
                'currency': currency,
                'total_qty': available_qty,
                'avg_rate': avg_rate
            })

    conn.close()
    return render_template('stock.html', stock=stock_data)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
