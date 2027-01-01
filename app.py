from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'college-project-secret'

def get_db():
    conn = sqlite3.connect('food.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            price INTEGER,
            category TEXT,
            image TEXT
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            phone TEXT,
            address TEXT,
            items TEXT,
            total INTEGER,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    conn.commit()
    count = conn.execute('SELECT COUNT(*) FROM menu').fetchone()[0]
    if count == 0:
        foods = [
            ('Chicken Biryani', 180, 'Biryani', 'https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=400'),
            ('Veg Fried Rice', 120, 'Chinese', 'https://images.unsplash.com/photo-1512058564366-18510be2db19?w=400'),
            ('Paneer Butter Masala', 160, 'Veg', 'https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=400'),
            ('Chicken Burger', 99, 'Fast Food', 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400'),
            ('Margherita Pizza', 199, 'Fast Food', 'https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=400'),
            ('Masala Dosa', 70, 'South Indian', 'https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=400'),
        ]
        conn.executemany('INSERT INTO menu (name, price, category, image) VALUES (?,?,?,?)', foods)
        conn.commit()
    conn.close()

init_db()

@app.route('/')
def home():
    conn = get_db()
    foods = conn.execute('SELECT * FROM menu').fetchall()
    conn.close()
    cart_count = len(session.get('cart', {}))
    return render_template('index.html', foods=foods, cart_count=cart_count)

@app.route('/add_to_cart/<int:food_id>')
def add_to_cart(food_id):
    cart = session.get('cart', {})
    cart[str(food_id)] = cart.get(str(food_id), 0) + 1
    session['cart'] = cart
    return redirect('/')

@app.route('/cart')
def cart():
    cart = session.get('cart', {})
    conn = get_db()
    items = []
    total = 0
    for food_id, qty in cart.items():
        food = conn.execute('SELECT * FROM menu WHERE id=?', (food_id,)).fetchone()
        if food:
            subtotal = food['price'] * qty
            total += subtotal
            items.append({'food': food, 'qty': qty, 'subtotal': subtotal})
    conn.close()
    return render_template('cart.html', items=items, total=total, checkout=False)

@app.route('/remove/<int:food_id>')
def remove(food_id):
    cart = session.get('cart', {})
    cart.pop(str(food_id), None)
    session['cart'] = cart
    return redirect('/cart')

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        address = request.form['address']
        cart = session.get('cart', {})
        conn = get_db()
        items_text = ""
        total = 0
        for food_id, qty in cart.items():
            food = conn.execute('SELECT * FROM menu WHERE id=?', (food_id,)).fetchone()
            items_text += f"{food['name']} x {qty}, "
            total += food['price'] * qty
        conn.execute('INSERT INTO orders (customer_name, phone, address, items, total) VALUES (?,?,?,?,?)',
                     (name, phone, address, items_text, total))
        conn.commit()
        conn.close()
        session['cart'] = {}
        return redirect('/orders')
    cart = session.get('cart', {})
    conn = get_db()
    total = 0
    for food_id, qty in cart.items():
        food = conn.execute('SELECT * FROM menu WHERE id=?', (food_id,)).fetchone()
        if food:
            total += food['price'] * qty
    conn.close()
    return render_template('cart.html', items=[], total=total, checkout=True)

@app.route('/orders')
def orders():
    conn = get_db()
    all_orders = conn.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('orders.html', orders=all_orders)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        category = request.form['category']
        image = request.form['image']
        conn = get_db()
        conn.execute('INSERT INTO menu (name, price, category, image) VALUES (?,?,?,?)', (name, price, category, image))
        conn.commit()
        conn.close()
        return redirect('/')
    return render_template('admin.html')

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)