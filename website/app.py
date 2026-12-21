import os
from functools import wraps
import pymysql
from dotenv import load_dotenv
from flask import Flask, g, session, request, render_template, redirect, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app = Flask(__name__)
app.secret_key = os.urandom(32)


def sql(statement, args=()):
    if 'db' not in g:
        g.db = pymysql.connect(user=os.getenv('DB_USER', 'root'),
                               password=os.getenv('DB_PASSWORD', ''),
                               database='ahly_simple', autocommit=True,
                               cursorclass=pymysql.cursors.DictCursor)
    cursor = g.db.cursor()
    cursor.execute(statement, args)
    return cursor


@app.teardown_appcontext
def close(error):
    if 'db' in g:
        g.db.close()


def role(required):
    def decorator(view):
        @wraps(view)
        def check(**args):
            if 'id' not in session:
                return redirect('/login')
            if session['role'] != required:
                abort(403)
            return view(**args)
        return check
    return decorator


@app.errorhandler(pymysql.IntegrityError)
def duplicate(error):
    flash('Check for a duplicate email, product or promo code.')
    return redirect('/admin' if session.get('role') == 'admin' else '/register')


@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        f = request.form
        sql('INSERT INTO users(full_name,email,password_hash) VALUES (%s,%s,%s)',
            (f['name'].strip(), f['email'].lower(), generate_password_hash(f['password'])))
        return redirect('/login')
    return render_template('auth.html', mode='register')


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = sql('SELECT * FROM users WHERE email=%s', (request.form['email'].lower(),)).fetchone()
        if user and check_password_hash(user['password_hash'], request.form['password']):
            session.clear()
            session.update(id=user['id'], role=user['role'])
            return redirect('/admin' if user['role'] == 'admin' else '/')
        flash('Incorrect email or password.')
    return render_template('auth.html', mode='login')


@app.post('/logout')
def logout():
    session.clear()
    return redirect('/')


@app.route('/account', methods=['GET','POST'])
@role('customer')
def account():
    if request.method == 'POST':
        sql('UPDATE users SET full_name=%s,address=%s WHERE id=%s',
            (request.form['name'], request.form['address'], session['id']))
        flash('Account saved.')
        return redirect('/account')
    user = sql('SELECT * FROM users WHERE id=%s', (session['id'],)).fetchone()
    return render_template('account.html', user=user)


@app.get('/')
def shop():
    q = request.args.get('q', '')
    products = sql('SELECT * FROM products WHERE name LIKE %s', ('%' + q + '%',)).fetchall()
    return render_template('shop.html', products=products, q=q)


@app.post('/cart/<int:product>')
@role('customer')
def change_cart(product):
    key = (session['id'], product)
    qty = int(request.form['qty'])
    if qty == 0:
        sql('DELETE FROM cart WHERE user_id=%s AND product_id=%s', key)
    elif qty > 0:
        sql('''INSERT INTO cart VALUES (%s,%s,%s)
               ON DUPLICATE KEY UPDATE qty=%s''', key + (qty, qty))
    return redirect('/cart')


cart_sql = '''SELECT p.id,p.name,p.price,p.stock,c.qty FROM cart c
              JOIN products p ON p.id=c.product_id WHERE c.user_id=%s'''


@app.get('/cart')
@role('customer')
def cart():
    uid = (session['id'],)
    items = sql(cart_sql, uid).fetchall()
    user = sql('SELECT address FROM users WHERE id=%s', uid).fetchone()
    return render_template('cart.html', items=items, user=user,
                           subtotal=sum(i['price'] * i['qty'] for i in items))


@app.post('/checkout')
@role('customer')
def checkout():
    uid = session['id']
    code = request.form['code'].strip().upper() or None
    address = request.form['address'].strip()
    sql('START TRANSACTION')
    try:
        items = sql(cart_sql + ' FOR UPDATE', (uid,)).fetchall()
        if not items or not address:
            raise ValueError('Check the cart and address.')
        if code and not sql('SELECT code FROM promos WHERE code=%s AND active=1 FOR UPDATE', (code,)).fetchone():
            raise ValueError('Invalid promo code.')
        order = sql('INSERT INTO orders(user_id,address,code) VALUES (%s,%s,%s)',
                    (uid, address, code)).lastrowid
        for item in items:
            if item['qty'] > item['stock']:
                raise ValueError('Not enough stock for ' + item['name'])
            sql('INSERT INTO order_items VALUES (%s,%s,%s,%s)',
                (order, item['id'], item['qty'], item['price']))
            sql('UPDATE products SET stock=stock-%s WHERE id=%s', (item['qty'], item['id']))
        sql('DELETE FROM cart WHERE user_id=%s', (uid,))
        g.db.commit()
    except (ValueError, pymysql.MySQLError) as error:
        g.db.rollback()
        flash(str(error) if isinstance(error, ValueError) else 'Checkout failed.')
        return redirect('/cart')
    flash('Payment successful. Your order has been placed.')
    return redirect('/orders')


@app.get('/orders')
@role('customer')
def orders():
    rows = sql('SELECT * FROM sales WHERE user_id=%s ORDER BY id DESC', (session['id'],))
    return render_template('orders.html', orders=rows.fetchall())


@app.route('/admin', methods=['GET','POST'])
@role('admin')
def admin():
    if request.method == 'POST':
        f = request.form
        action = f['action']
        if action == 'add':
            sql('INSERT INTO products(name,price,stock,supplier_id) VALUES (%s,%s,%s,%s)',
                (f['name'], f['price'], f['stock'], f['supplier']))
        elif action == 'edit':
            sql('UPDATE products SET name=%s,price=%s,stock=%s WHERE id=%s',
                (f['name'], f['price'], f['stock'], f['id']))
        elif action == 'buy':
            sql('INSERT INTO restocks(product_id,qty) VALUES (%s,%s)', (f['id'], f['qty']))
        elif action == 'receive':
            sql('UPDATE restocks SET received=1 WHERE id=%s AND received=0', (f['id'],))
        elif action == 'promo':
            sql('INSERT INTO promos(code,percent_off) VALUES (%s,%s)', (f['code'].strip().upper(), f['rate']))
        elif action == 'toggle':
            sql('UPDATE promos SET active=1-active WHERE code=%s', (f['code'],))
        return redirect('/admin')
    return render_template('admin.html',
        products=sql('SELECT * FROM products ORDER BY id').fetchall(),
        suppliers=sql('SELECT * FROM suppliers').fetchall(),
        promos=sql('SELECT * FROM promos').fetchall(),
        pending=sql(pending_sql).fetchall())


pending_sql = '''
    SELECT r.id, p.name, s.name AS supplier, r.qty
    FROM restocks r
    JOIN products p ON p.id = r.product_id
    JOIN suppliers s ON s.id = p.supplier_id
    WHERE r.received = 0
'''


@app.get('/reports')
@role('admin')
def reports():
    sales = sql('''
        SELECT DATE(ordered_at) AS day_sold, SUM(total) AS amount
        FROM sales
        GROUP BY DATE(ordered_at)
    ''').fetchall()

    customers = sql('''
        SELECT u.full_name, SUM(s.total) AS spent
        FROM users u JOIN sales s ON u.id = s.user_id
        GROUP BY u.id, u.full_name
        ORDER BY spent DESC
    ''').fetchall()

    best = sql('''
        SELECT p.name, SUM(i.qty) AS sold
        FROM products p JOIN order_items i ON p.id = i.product_id
        GROUP BY p.id, p.name
        ORDER BY sold DESC
    ''').fetchall()

    promos = sql('''
        SELECT p.code, COUNT(o.id) AS uses_count
        FROM promos p LEFT JOIN orders o ON o.code = p.code
        GROUP BY p.code
    ''').fetchall()

    pending = sql(pending_sql).fetchall()
    return render_template('reports.html', sales=sales, customers=customers,
                           best=best, pending=pending, promos=promos)


if __name__ == '__main__':
    app.run()
