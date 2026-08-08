from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3

app = Flask(__name__)
app.secret_key = "bike_service_secret_key"


# ---------------- DATABASE CONNECTION ---------------- #

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- CREATE TABLES ---------------- #

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # Customers Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            brand TEXT NOT NULL,
            accessory TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL
        )
    ''')

    # Stock Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            accessory TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL
        )
    ''')

    # Contact Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    ''')

    conn.commit()
    conn.close()


init_db()


# ---------------- HOME ---------------- #

@app.route('/')
def home():
    return render_template('home.html')


# ---------------- ACCESSORIES PAGE ---------------- #

@app.route('/accessories')
def accessories():
    conn = get_db_connection()
    stock = conn.execute('SELECT * FROM stock').fetchall()
    conn.close()
    return render_template('accessories.html', stock=stock)


# -------- AJAX ROUTE FOR BRAND FILTER -------- #

@app.route("/get_accessories/<brand_name>")
def get_accessories(brand_name):
    conn = get_db_connection()

    data = conn.execute("""
        SELECT accessory, price, quantity
        FROM stock
        WHERE brand = ?
    """, (brand_name,)).fetchall()

    conn.close()

    return jsonify([dict(row) for row in data])


# ---------------- CUSTOMER ORDER ---------------- #

@app.route('/customer', methods=['GET', 'POST'])
def customer():
    conn = get_db_connection()

    if request.method == 'POST':
        try:
            name = request.form['name']
            phone = request.form['phone']
            brand = request.form['brand']
            accessory = request.form['accessory']
            quantity = int(request.form['quantity'])

            if quantity <= 0:
                flash("Quantity must be greater than 0")
                return redirect(url_for('customer'))

            item = conn.execute(
                'SELECT * FROM stock WHERE brand=? AND accessory=?',
                (brand, accessory)
            ).fetchone()

            if not item:
                flash("Accessory not found in stock!")
            elif item['quantity'] < quantity:
                flash("Not enough stock available!")
            else:
                total_price = item['price'] * quantity

                # Insert customer order
                conn.execute('''
                    INSERT INTO customers 
                    (name, phone, brand, accessory, quantity, total_price) 
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (name, phone, brand, accessory, quantity, total_price))

                # Reduce stock
                conn.execute(
                    'UPDATE stock SET quantity = quantity - ? WHERE id=?',
                    (quantity, item['id'])
                )

                conn.commit()
                flash("Order placed successfully!")

        except Exception as e:
            flash(f"Error: {str(e)}")

    customers = conn.execute('SELECT * FROM customers').fetchall()
    stock = conn.execute('SELECT * FROM stock').fetchall()
    conn.close()

    return render_template('customer.html', customers=customers, stock=stock)


# ---------------- STOCK MANAGEMENT ---------------- #

@app.route('/stock', methods=['GET', 'POST'])
def stock():
    conn = get_db_connection()

    if request.method == 'POST':
        try:
            brand = request.form['brand']
            accessory = request.form['accessory']
            quantity = int(request.form['quantity'])
            price = float(request.form['price'])

            if quantity <= 0 or price <= 0:
                flash("Quantity and price must be greater than 0")
                return redirect(url_for('stock'))

            existing = conn.execute(
                'SELECT * FROM stock WHERE brand=? AND accessory=?',
                (brand, accessory)
            ).fetchone()

            if existing:
                # Update quantity
                conn.execute(
                    'UPDATE stock SET quantity = quantity + ?, price=? WHERE id=?',
                    (quantity, price, existing['id'])
                )
                flash("Stock updated successfully!")
            else:
                # Insert new stock
                conn.execute(
                    'INSERT INTO stock (brand, accessory, quantity, price) VALUES (?, ?, ?, ?)',
                    (brand, accessory, quantity, price)
                )
                flash("New stock added successfully!")

            conn.commit()

        except Exception as e:
            flash(f"Error: {str(e)}")

    stock_data = conn.execute('SELECT * FROM stock').fetchall()
    conn.close()

    return render_template('stock.html', stock=stock_data)


# ---------------- HISTORY ---------------- #


@app.route('/history')
def history():
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row

    history = conn.execute("SELECT * FROM customers").fetchall()
    stock = conn.execute("SELECT * FROM stock").fetchall()

    conn.close()

    return render_template(
        'history.html',
        history=history,   # ✅ matches HTML
        stock=stock
    )


# -------- DELETE CUSTOMER & RESTORE STOCK -------- #

@app.route('/delete_customer/<int:id>')
def delete_customer(id):
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row

    # Get customer details
    customer = conn.execute(
        'SELECT * FROM customers WHERE id = ?',
        (id,)
    ).fetchone()

    if customer:

        # Restore stock quantity
        conn.execute(
            '''
            UPDATE stock
            SET quantity = quantity + ?
            WHERE brand = ? AND accessory = ?
            ''',
            (customer['quantity'], customer['brand'], customer['accessory'])
        )

        # Delete customer record
        conn.execute(
            'DELETE FROM customers WHERE id = ?',
            (id,)
        )

        conn.commit()
        flash("Customer deleted and stock restored successfully!")

    conn.close()
    return redirect(url_for('history'))

# -------- DELETE STOCK -------- #

@app.route('/delete_stock/<int:id>')
def delete_stock(id):
    conn = get_db_connection()

    conn.execute('DELETE FROM stock WHERE id=?', (id,))
    conn.commit()
    conn.close()

    flash("Stock deleted successfully!")
    return redirect(url_for('history'))




# ---------------- CONTACT PAGE ---------------- #

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    conn = get_db_connection()

    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email']
            phone = request.form['phone']

            conn.execute(
                'INSERT INTO contacts (name, email, phone) VALUES (?, ?, ?)',
                (name, email, phone)
            )
            conn.commit()

            flash("Contact saved successfully!")

        except Exception as e:
            flash(f"Error: {str(e)}")

    conn.close()
    return render_template('contact.html')


# ---------------- RUN SERVER ---------------- #

if __name__ == '__main__':
    app.run(debug=True)
