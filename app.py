"""
============================================================================
ALOBOG STORE - GENERAL LEDGER SYSTEM (FULLY ENHANCED V2)
by Debian Works
============================================================================
NEW FEATURES IN V2:
✅ Sales Reports with time/date, qty, category, search bar
✅ Scroll to top/bottom shortcuts on long lists
✅ Delete products functionality (Owner only)
✅ Supplier/Bought Price tracking separate from cost
✅ Daily/Weekly/Monthly/Yearly report filters (sticky header)
✅ Category filtering on products and sales
✅ Enhanced printable receipts with market-style format
✅ Auto-generate expenses from supplier purchases
✅ Live clock in sidebar (already implemented)
✅ Database persistence for all reports
============================================================================
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
import sqlite3
import json
import os
import time
import threading

app = Flask(__name__)
app.secret_key = 'alobog-store-debian-works-2025-v2-enhanced'

# Database file path
DATABASE = 'alobog_store.db'

# Global lock for sale processing
_sale_processing_lock = threading.Lock()
_recent_sales = {}

# ============================================================================
# DATABASE SETUP & INITIALIZATION
# ============================================================================

def get_db():
    """Get database connection with locking prevention"""
    conn = sqlite3.connect(DATABASE, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA foreign_keys=ON')
    return conn

def execute_with_retry(func, max_retries=3, retry_delay=0.1):
    """Execute with retry logic for database locks"""
    for attempt in range(max_retries):
        try:
            return func()
        except sqlite3.OperationalError as e:
            if 'database is locked' in str(e) and attempt < max_retries - 1:
                time.sleep(retry_delay * (attempt + 1))
                continue
            raise
    return None


def init_db():
    """Initialize database with all tables including NEW supplier_price field"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Products table with NEW supplier_price field
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            supplier_price REAL DEFAULT 0,
            stock INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Check if supplier_price column exists, if not add it
    cursor.execute("PRAGMA table_info(products)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'supplier_price' not in columns:
        cursor.execute('ALTER TABLE products ADD COLUMN supplier_price REAL DEFAULT 0')
    
    # Customers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            credit_limit REAL NOT NULL,
            balance REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Sales table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            amount_paid REAL NOT NULL,
            change_amount REAL DEFAULT 0,
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    ''')
    
    # Sale items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            product_category TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # Check if product_category column exists in sale_items, if not add it
    cursor.execute("PRAGMA table_info(sale_items)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'product_category' not in columns:
        cursor.execute('ALTER TABLE sale_items ADD COLUMN product_category TEXT DEFAULT ""')
    
    # Expenses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Chart of Accounts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chart_of_accounts (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            balance REAL DEFAULT 0
        )
    ''')
    
    # General Ledger table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS general_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            account_code TEXT NOT NULL,
            account_name TEXT NOT NULL,
            description TEXT NOT NULL,
            reference TEXT NOT NULL,
            debit REAL DEFAULT 0,
            credit REAL DEFAULT 0,
            FOREIGN KEY (account_code) REFERENCES chart_of_accounts(code)
        )
    ''')
    
    # Check if users exist
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO users (username, password, name, role) VALUES
            (?, ?, ?, ?),
            (?, ?, ?, ?)
        ''', (
            'admin', generate_password_hash('admin123'), 'Owner', 'owner',
            'cashier', generate_password_hash('cashier123'), 'Cashier', 'cashier'
        ))
    
    # Initialize Chart of Accounts if empty
    cursor.execute('SELECT COUNT(*) FROM chart_of_accounts')
    if cursor.fetchone()[0] == 0:
        accounts = [
            # Assets
            ('1000', 'Cash', 'asset', 50000),
            ('1100', 'Accounts Receivable', 'asset', 0),
            ('1200', 'Inventory', 'asset', 100000),
            ('1300', 'Equipment', 'asset', 50000),
            
            # Liabilities
            ('2000', 'Accounts Payable', 'liability', 0),
            ('2100', 'Loans Payable', 'liability', 20000),
            
            # Equity
            ('3000', 'Owner\'s Capital', 'equity', 180000),
            ('3100', 'Retained Earnings', 'equity', 0),
            
            # Revenue
            ('4000', 'Sales Revenue', 'revenue', 0),
            ('4100', 'Service Revenue', 'revenue', 0),
            
            # Expenses
            ('5000', 'Cost of Goods Sold', 'expense', 0),
            ('5100', 'Rent Expense', 'expense', 0),
            ('5200', 'Utilities Expense', 'expense', 0),
            ('5300', 'Salaries Expense', 'expense', 0),
            ('5400', 'Transportation Expense', 'expense', 0),
            ('5500', 'Office Supplies Expense', 'expense', 0),
            ('5600', 'Advertising Expense', 'expense', 0),
            ('5700', 'Repairs Expense', 'expense', 0),
            ('5800', 'Miscellaneous Expense', 'expense', 0),
            ('5900', 'Purchase Expense', 'expense', 0),
        ]
        cursor.executemany('''
            INSERT INTO chart_of_accounts (code, name, type, balance) VALUES (?, ?, ?, ?)
        ''', accounts)
    
    # Initialize sample products if empty (with supplier_price)
    cursor.execute('SELECT COUNT(*) FROM products')
    if cursor.fetchone()[0] == 0:
        products = [
            ('Coca-Cola 1L', 'Beverages', 45.00, 35.00, 33.00, 100),
            ('Lucky Me Pancit Canton', 'Instant Noodles', 12.00, 9.00, 8.00, 200),
            ('Alaska Evap Milk', 'Dairy', 25.00, 20.00, 18.00, 80),
            ('Century Tuna', 'Canned Goods', 35.00, 28.00, 25.00, 150),
            ('Milo Powder 500g', 'Beverages', 180.00, 150.00, 140.00, 50),
            ('Joy Dishwashing', 'Household', 55.00, 45.00, 42.00, 60),
            ('Lucky Me Instant Mami', 'Instant Noodles', 13.00, 10.00, 9.00, 180),
            ('Silver Swan Soy Sauce', 'Condiments', 22.00, 18.00, 16.00, 90),
        ]
        cursor.executemany('''
            INSERT INTO products (name, category, price, cost, supplier_price, stock) VALUES (?, ?, ?, ?, ?, ?)
        ''', products)
    else:
        # Update existing products with supplier_price if it's 0
        cursor.execute('UPDATE products SET supplier_price = cost * 0.9 WHERE supplier_price = 0')
    
    # Initialize sample customers if empty
    cursor.execute('SELECT COUNT(*) FROM customers')
    if cursor.fetchone()[0] == 0:
        customers = [
            ('Maria Santos', '0912-345-6789', 5000.00, 0),
            ('Juan Dela Cruz', '0923-456-7890', 3000.00, 0),
            ('Rosa Garcia', '0934-567-8901', 2000.00, 0),
        ]
        cursor.executemany('''
            INSERT INTO customers (name, phone, credit_limit, balance) VALUES (?, ?, ?, ?)
        ''', customers)
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# ============================================================================
# AUTHENTICATION & DECORATORS
# ============================================================================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def owner_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'owner':
            flash('Access denied. Owner privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================================
# ACCOUNTING HELPER FUNCTIONS
# ============================================================================

def create_journal_entry(entries, description, reference):
    """Create a journal entry with multiple debit/credit entries"""
    conn = get_db()
    cursor = conn.cursor()
    
    for entry in entries:
        cursor.execute('''
            INSERT INTO general_ledger (account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (entry['code'], entry['name'], description, reference, entry.get('debit', 0), entry.get('credit', 0)))
        
        # Update account balance
        if entry.get('debit', 0) > 0:
            cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?',
                         (entry['debit'], entry['code']))
        if entry.get('credit', 0) > 0:
            cursor.execute('UPDATE chart_of_accounts SET balance = balance - ? WHERE code = ?',
                         (entry['credit'], entry['code']))
    
    conn.commit()
    conn.close()

def get_account_balance(code):
    """Get the balance of an account"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT balance FROM chart_of_accounts WHERE code = ?', (code,))
    result = cursor.fetchone()
    conn.close()
    return result['balance'] if result else 0

# ============================================================================
# ROUTES - Authentication
# ============================================================================

@app.route('/')
def index():
    return render_template('splash.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND role = ?', (username, role))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['role'] = user['role']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials or role mismatch!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

# ============================================================================
# ROUTES - Main Pages
# ============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    cursor = conn.cursor()
    
    # Total sales today
    today = datetime.now().strftime('%Y-%m-%d')
    cursor.execute('SELECT COALESCE(SUM(total), 0) as total FROM sales WHERE DATE(sale_date) = ?', (today,))
    total_sales = cursor.fetchone()['total']
    
    # Cash balance
    cash_balance = get_account_balance('1000')
    
    # Total receivables
    total_receivables = get_account_balance('1100')
    
    # Profit (Revenue - Expenses)
    revenue = get_account_balance('4000')
    expenses = get_account_balance('5000')
    profit = revenue - expenses
    
    # Sales data for last 7 days
    sales_data = []
    for i in range(6, -1, -1):
        date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
        cursor.execute('SELECT COALESCE(SUM(total), 0) as total FROM sales WHERE DATE(sale_date) = ?', (date,))
        total = cursor.fetchone()['total']
        sales_data.append({'date': date, 'total': total})
    
    # Recent sales
    cursor.execute('''
        SELECT id, total, payment_method, DATE(sale_date) as date 
        FROM sales ORDER BY sale_date DESC LIMIT 10
    ''')
    recent_sales = cursor.fetchall()
    
    # Low stock products
    cursor.execute('SELECT * FROM products WHERE stock < 20 ORDER BY stock ASC LIMIT 10')
    low_stock = cursor.fetchall()
    
    conn.close()
    
    return render_template('dashboard.html',
                         total_sales=total_sales,
                         cash_balance=cash_balance,
                         total_receivables=total_receivables,
                         profit=profit,
                         sales_data=sales_data,
                         recent_sales=recent_sales,
                         low_stock=low_stock)

@app.route('/pos')
@login_required
def pos():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products WHERE stock > 0 ORDER BY name')
    products = cursor.fetchall()
    cursor.execute('SELECT * FROM customers ORDER BY name')
    customers = cursor.fetchall()
    conn.close()
    return render_template('pos.html', products=products, customers=customers)

@app.route('/inventory')
@login_required
def inventory():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products ORDER BY name')
    products = cursor.fetchall()
    
    # Get unique categories
    cursor.execute('SELECT DISTINCT category FROM products ORDER BY category')
    categories = [row['category'] for row in cursor.fetchall()]
    
    conn.close()
    return render_template('inventory.html', products=products, categories=categories)

@app.route('/customers')
@login_required
def customers():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM customers ORDER BY name')
    customers = cursor.fetchall()
    conn.close()
    return render_template('customers.html', customers=customers)

@app.route('/expenses')
@login_required
@owner_required
def expenses():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM expenses ORDER BY date DESC')
    expenses = cursor.fetchall()
    conn.close()
    return render_template('expenses.html', expenses=expenses)

# ============================================================================
# NEW ROUTE - Sales Reports with Daily/Weekly/Monthly/Yearly filters
# ============================================================================

@app.route('/sales-reports')
@login_required
def sales_reports():
    """Sales reports with time period filtering and category filtering"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get filter parameters
    period = request.args.get('period', 'all')  # all, today, week, month, year
    category = request.args.get('category', 'all')
    search = request.args.get('search', '')
    
    # Base query
    query = '''
        SELECT 
            s.id,
            s.sale_date,
            s.total,
            s.payment_method,
            c.name as customer_name,
            GROUP_CONCAT(si.product_name || ' (' || si.quantity || ')') as items,
            SUM(si.quantity) as total_qty
        FROM sales s
        LEFT JOIN customers c ON s.customer_id = c.id
        LEFT JOIN sale_items si ON s.id = si.sale_id
    '''
    
    where_clauses = []
    params = []
    
    # Period filter
    if period == 'today':
        where_clauses.append('DATE(s.sale_date) = DATE("now")')
    elif period == 'week':
        where_clauses.append('DATE(s.sale_date) >= DATE("now", "-7 days")')
    elif period == 'month':
        where_clauses.append('DATE(s.sale_date) >= DATE("now", "start of month")')
    elif period == 'year':
        where_clauses.append('DATE(s.sale_date) >= DATE("now", "start of year")')
    
    # Category filter
    if category != 'all':
        where_clauses.append('si.product_category = ?')
        params.append(category)
    
    # Search filter
    if search:
        where_clauses.append('(si.product_name LIKE ? OR c.name LIKE ?)')
        params.extend([f'%{search}%', f'%{search}%'])
    
    # Add WHERE clause if any filters
    if where_clauses:
        query += ' WHERE ' + ' AND '.join(where_clauses)
    
    query += ' GROUP BY s.id ORDER BY s.sale_date DESC'
    
    cursor.execute(query, params)
    sales = cursor.fetchall()
    
    # Get categories for filter dropdown
    cursor.execute('SELECT DISTINCT product_category FROM sale_items WHERE product_category != "" ORDER BY product_category')
    categories = [row['product_category'] for row in cursor.fetchall()]
    
    # Calculate summary statistics
    total_sales = sum([sale['total'] for sale in sales])
    total_transactions = len(sales)
    total_items = sum([sale['total_qty'] for sale in sales])
    
    conn.close()
    
    return render_template('sales_reports.html', 
                         sales=sales,
                         categories=categories,
                         current_period=period,
                         current_category=category,
                         current_search=search,
                         total_sales=total_sales,
                         total_transactions=total_transactions,
                         total_items=total_items)

# ============================================================================
# ROUTES - Accounting Reports
# ============================================================================

@app.route('/general-ledger')
@login_required
@owner_required
def general_ledger_view():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get filter parameters
    period = request.args.get('period', 'all')
    
    query = 'SELECT * FROM general_ledger'
    params = []
    
    if period == 'today':
        query += ' WHERE DATE(date) = DATE("now")'
    elif period == 'week':
        query += ' WHERE DATE(date) >= DATE("now", "-7 days")'
    elif period == 'month':
        query += ' WHERE DATE(date) >= DATE("now", "start of month")'
    elif period == 'year':
        query += ' WHERE DATE(date) >= DATE("now", "start of year")'
    
    query += ' ORDER BY date DESC'
    
    cursor.execute(query, params)
    ledger = cursor.fetchall()
    conn.close()
    return render_template('general_ledger.html', ledger=ledger, current_period=period)

@app.route('/chart-of-accounts')
@login_required
@owner_required
def chart_of_accounts_view():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM chart_of_accounts ORDER BY code')
    accounts_list = cursor.fetchall()
    conn.close()
    
    accounts = {}
    for account in accounts_list:
        accounts[account['code']] = {
            'name': account['name'],
            'type': account['type'],
            'balance': account['balance']
        }
    
    return render_template('chart_of_accounts.html', accounts=accounts)

@app.route('/trial-balance')
@login_required
@owner_required
def trial_balance():  # renamed to Account Balances in UI
    conn = get_db()
    cursor = conn.cursor()

    # ----------------------------------------------------------------
    # SAFE RECALCULATION — only update transaction-driven accounts.
    # Manually-set accounts (Equipment, Loans, Owner's Capital,
    # Accounts Payable) are left untouched so owner edits are preserved.
    # ----------------------------------------------------------------

    # Accounts driven purely by transactions — safe to recalculate
    TRANSACTION_ACCOUNTS = {'1000', '1100', '1200', '4000', '4100',
                             '5000', '5100', '5200', '5300', '5400',
                             '5500', '5600', '5700', '5800', '5900'}

    # Reset only transaction-driven accounts
    for code in TRANSACTION_ACCOUNTS:
        cursor.execute('UPDATE chart_of_accounts SET balance = 0 WHERE code = ?', (code,))

    # Replay GL entries for transaction-driven accounts only
    cursor.execute('''
        SELECT account_code,
               SUM(debit)  as total_debit,
               SUM(credit) as total_credit
        FROM general_ledger
        WHERE account_code IN ({})
        GROUP BY account_code
    '''.format(','.join('?' * len(TRANSACTION_ACCOUNTS))),
    list(TRANSACTION_ACCOUNTS))

    for row in cursor.fetchall():
        # Get account type to determine correct sign
        cursor.execute('SELECT type FROM chart_of_accounts WHERE code = ?', (row['account_code'],))
        acct = cursor.fetchone()
        acct_type = acct['type'] if acct else 'asset'
        if acct_type in ('liability', 'equity', 'revenue'):
            net = row['total_credit'] - row['total_debit']
        else:
            net = row['total_debit'] - row['total_credit']
        cursor.execute('UPDATE chart_of_accounts SET balance = ? WHERE code = ?',
                       (net, row['account_code']))

    # Accounts Receivable (1100) — always use live customer balances
    cursor.execute('SELECT COALESCE(SUM(balance), 0) FROM customers')
    ar_balance = cursor.fetchone()[0]
    cursor.execute('UPDATE chart_of_accounts SET balance = ? WHERE code = ?', (ar_balance, '1100'))

    # Retained Earnings (3100) — always = Revenue - Expenses
    sync_retained_earnings(cursor)
    conn.commit()

    cursor.execute('SELECT * FROM chart_of_accounts ORDER BY code')
    accounts = cursor.fetchall()
    conn.close()

    trial_balance = []
    total_debits = 0
    total_credits = 0

    for account in accounts:
        balance = account['balance']
        debit = balance if balance > 0 else 0
        credit = -balance if balance < 0 else 0
        # Include ALL accounts so owner can edit any of them
        trial_balance.append({
            'code': account['code'],
            'name': account['name'],
            'type': account['type'],
            'balance': balance,
            'debit': debit,
            'credit': credit
        })
        total_debits += debit
        total_credits += credit

    # Correct balanced check: Assets = Liabilities + Equity
    total_assets = sum(a['balance'] for a in trial_balance if a['type'] == 'asset')
    total_liabilities = sum(a['balance'] for a in trial_balance if a['type'] == 'liability')
    total_equity = sum(a['balance'] for a in trial_balance if a['type'] == 'equity')
    balanced = abs(total_assets - (total_liabilities + total_equity)) < 0.01

    return render_template('trial_balance.html',
                         trial_balance=trial_balance,
                         total_debits=total_debits,
                         total_credits=total_credits,
                         balanced=balanced)

@app.route('/income-statement')
@login_required
@owner_required
def income_statement():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get period filter
    period = request.args.get('period', 'all')
    
    query_suffix = ''
    if period == 'today':
        query_suffix = ' AND DATE(date) = DATE("now")'
    elif period == 'week':
        query_suffix = ' AND DATE(date) >= DATE("now", "-7 days")'
    elif period == 'month':
        query_suffix = ' AND DATE(date) >= DATE("now", "start of month")'
    elif period == 'year':
        query_suffix = ' AND DATE(date) >= DATE("now", "start of year")'
    
    # Get revenues
    cursor.execute(f'''
        SELECT account_code, account_name, SUM(credit - debit) as amount 
        FROM general_ledger 
        WHERE account_code LIKE "4%"{query_suffix}
        GROUP BY account_code
        HAVING amount != 0
    ''')
    revenues = cursor.fetchall()
    total_revenue = sum([r['amount'] for r in revenues])
    
    # Get expenses
    cursor.execute(f'''
        SELECT account_code, account_name, SUM(debit - credit) as amount 
        FROM general_ledger 
        WHERE account_code LIKE "5%"{query_suffix}
        GROUP BY account_code
        HAVING amount != 0
    ''')
    expenses_list = cursor.fetchall()
    total_expenses = sum([e['amount'] for e in expenses_list])
    
    net_income = total_revenue - total_expenses
    
    conn.close()
    
    revenues = [{'name': r['account_name'], 'amount': r['amount']} for r in revenues]
    expenses_list = [{'name': e['account_name'], 'amount': e['amount']} for e in expenses_list]
    
    return render_template('income_statement.html',
                         revenues=revenues,
                         expenses=expenses_list,
                         total_revenue=total_revenue,
                         total_expenses=total_expenses,
                         net_income=net_income,
                         current_period=period)

@app.route('/balance-sheet')
@login_required
@owner_required
def balance_sheet():
    conn = get_db()
    cursor = conn.cursor()
    
    # Assets
    cursor.execute('''
        SELECT code, name, balance as amount 
        FROM chart_of_accounts 
        WHERE type = "asset" AND balance != 0
        ORDER BY code
    ''')
    assets = cursor.fetchall()
    total_assets = sum([a['amount'] for a in assets])
    
    # Liabilities
    cursor.execute('''
        SELECT code, name, ABS(balance) as amount 
        FROM chart_of_accounts 
        WHERE type = "liability" AND balance != 0
        ORDER BY code
    ''')
    liabilities = cursor.fetchall()
    total_liabilities = sum([l['amount'] for l in liabilities])
    
    # Equity
    cursor.execute('''
        SELECT code, name, ABS(balance) as amount 
        FROM chart_of_accounts 
        WHERE type = "equity" AND balance != 0
        ORDER BY code
    ''')
    equity = cursor.fetchall()
    
    # Net income
    cursor.execute('''
        SELECT SUM(credit - debit) as revenue FROM general_ledger WHERE account_code LIKE "4%"
    ''')
    revenue = cursor.fetchone()['revenue'] or 0
    
    cursor.execute('''
        SELECT SUM(debit - credit) as expenses FROM general_ledger WHERE account_code LIKE "5%"
    ''')
    expenses = cursor.fetchone()['expenses'] or 0
    
    net_income = revenue - expenses
    
    total_equity = sum([e['amount'] for e in equity]) + net_income
    
    conn.close()
    
    return render_template('balance_sheet.html',
                         assets=assets,
                         liabilities=liabilities,
                         equity=equity,
                         total_assets=total_assets,
                         total_liabilities=total_liabilities,
                         total_equity=total_equity,
                         net_income=net_income)

# ============================================================================
# API ENDPOINTS - Sales Processing
# ============================================================================

@app.route('/api/process-sale', methods=['POST'])
@login_required
def process_sale():
    """Process sale with database lock prevention"""
    
    data = request.json
    items = data['items']
    
    # Detect duplicates
    sale_hash = hash(json.dumps(sorted([(i['id'], i['quantity']) for i in items])))
    current_time = time.time()
    
    if sale_hash in _recent_sales and current_time - _recent_sales[sale_hash] < 5:
        return jsonify({
            'success': False, 
            'message': 'Duplicate sale detected. Please wait.'
        })
    
    # Process with lock
    with _sale_processing_lock:
        _recent_sales[sale_hash] = current_time
        
        # Clean up old entries
        for key, timestamp in list(_recent_sales.items()):
            if current_time - timestamp > 10:
                del _recent_sales[key]
        
        # Process sale with retry
        def _process():
            payment_method = data['payment_method']
            amount_paid = data.get('amount_paid', 0)
            customer_id = data.get('customer_id')
            
            conn = get_db()
            cursor = conn.cursor()
            
            # CRITICAL: Use BEGIN IMMEDIATE
            cursor.execute('BEGIN IMMEDIATE')
            
            try:
                # Calculate totals
                total = sum(item['price'] * item['quantity'] for item in items)
                change = amount_paid - total if payment_method == 'cash' else 0
                
                # Validate payment
                if payment_method == 'cash' and amount_paid < total:
                    conn.rollback()
                    return jsonify({'success': False, 'message': 'Insufficient payment'})
                
                if payment_method == 'credit':
                    cursor.execute('SELECT credit_limit, balance FROM customers WHERE id = ?', (customer_id,))
                    customer = cursor.fetchone()
                    if not customer:
                        conn.rollback()
                        return jsonify({'success': False, 'message': 'Customer not found'})
                    if customer['balance'] + total > customer['credit_limit']:
                        conn.rollback()
                        return jsonify({'success': False, 'message': 'Exceeds credit limit'})
                
                # Create sale record
                cursor.execute('''
                    INSERT INTO sales (customer_id, total, payment_method, amount_paid, change_amount)
                    VALUES (?, ?, ?, ?, ?)
                ''', (customer_id, total, payment_method, amount_paid, change))
                
                sale_id = cursor.lastrowid
                
                # Process each item
                total_cost = 0
                for item in items:
                    cursor.execute('SELECT cost, stock, category FROM products WHERE id = ?', (item['id'],))
                    product = cursor.fetchone()
                    
                    # Check stock
                    if product['stock'] < item['quantity']:
                        conn.rollback()
                        return jsonify({'success': False, 'message': f"Insufficient stock for {item['name']}"})
                    
                    item_cost = product['cost'] * item['quantity']
                    total_cost += item_cost
                    
                    # Add sale item with category
                    cursor.execute('''
                        INSERT INTO sale_items (sale_id, product_id, product_name, product_category, quantity, price, cost, subtotal)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (sale_id, item['id'], item['name'], product['category'], item['quantity'], item['price'], 
                          product['cost'], item['price'] * item['quantity']))
                    
                    # Update inventory
                    cursor.execute('UPDATE products SET stock = stock - ? WHERE id = ?',
                                 (item['quantity'], item['id']))
                
                # Create accounting entries (within same transaction!)
                today = datetime.now().strftime('%Y-%m-%d')
                entries = []
                
                if payment_method == 'cash':
                    entries.append({'code': '1000', 'name': 'Cash', 'debit': total})
                else:
                    entries.append({'code': '1100', 'name': 'Accounts Receivable', 'debit': total})
                    cursor.execute('UPDATE customers SET balance = balance + ? WHERE id = ?',
                                 (total, customer_id))
                
                entries.append({'code': '4000', 'name': 'Sales Revenue', 'credit': total})
                entries.append({'code': '5000', 'name': 'Cost of Goods Sold', 'debit': total_cost})
                entries.append({'code': '1200', 'name': 'Inventory', 'credit': total_cost})
                
                # Write journal entries directly
                for entry in entries:
                    cursor.execute('''
                        INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (today, entry['code'], entry['name'], f'Sale #{sale_id}', f'SALE-{sale_id}',
                          entry.get('debit', 0), entry.get('credit', 0)))
                    
                    # For asset/expense accounts: debit increases, credit decreases
                    # For liability/equity/revenue accounts: credit increases, debit decreases
                    cursor.execute('SELECT type FROM chart_of_accounts WHERE code = ?', (entry['code'],))
                    acct = cursor.fetchone()
                    acct_type = acct['type'] if acct else 'asset'
                    if acct_type in ('liability', 'equity', 'revenue'):
                        balance_change = entry.get('credit', 0) - entry.get('debit', 0)
                    else:
                        balance_change = entry.get('debit', 0) - entry.get('credit', 0)
                    cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?',
                                 (balance_change, entry['code']))
                
                # Commit all at once
                sync_retained_earnings(cursor)
                conn.commit()
                
                return jsonify({
                    'success': True,
                    'message': 'Sale completed successfully',
                    'sale_id': sale_id,
                    'change': change
                })
                
            except Exception as e:
                conn.rollback()
                raise
        
        # Execute with retry
        try:
            return execute_with_retry(_process, max_retries=3, retry_delay=0.2)
        except sqlite3.OperationalError as e:
            if 'database is locked' in str(e):
                return jsonify({'success': False, 'message': 'System busy. Please try again.'})
            return jsonify({'success': False, 'message': str(e)})
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)})

@app.route('/api/receipt/<int:sale_id>')
@login_required
def receipt(sale_id):
    """Generate printable receipt"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT s.*, c.name as customer_name
        FROM sales s
        LEFT JOIN customers c ON s.customer_id = c.id
        WHERE s.id = ?
    ''', (sale_id,))
    sale = cursor.fetchone()
    
    cursor.execute('SELECT * FROM sale_items WHERE sale_id = ?', (sale_id,))
    items = cursor.fetchall()
    
    conn.close()
    
    return render_template('receipt.html', sale=sale, items=items)

# ============================================================================
# API ENDPOINTS - Product Management
# ============================================================================

@app.route('/api/add-product', methods=['POST'])
@login_required
@owner_required
def add_product():
    """Add new product with supplier price"""
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        supplier_price = float(data['cost'])  # supplier price same as cost
        
        cursor.execute('''
            INSERT INTO products (name, category, price, cost, supplier_price, stock)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (data['name'], data['category'], float(data['price']), float(data['cost']), 
              supplier_price, int(data['stock'])))
        
        # Record purchase expense if stock > 0
        if int(data['stock']) > 0:
            purchase_amount = supplier_price * int(data['stock'])
            today = datetime.now().strftime('%Y-%m-%d')
            
            # Add expense record
            cursor.execute('''
                INSERT INTO expenses (date, category, description, amount, payment_method)
                VALUES (?, ?, ?, ?, ?)
            ''', (today, 'Purchase', f"Purchase of {data['name']} ({data['stock']} units)", 
                  purchase_amount, 'cash'))
            
            # Create journal entries for purchase
            cursor.execute('''
                INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (today, '1200', 'Inventory', f"Purchase of {data['name']}", 'PURCHASE', purchase_amount, 0))
            
            cursor.execute('''
                INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (today, '1000', 'Cash', f"Purchase of {data['name']}", 'PURCHASE', 0, purchase_amount))
            
            # Update account balances
            cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?',
                         (purchase_amount, '1200'))
            cursor.execute('UPDATE chart_of_accounts SET balance = balance - ? WHERE code = ?',
                         (purchase_amount, '1000'))
        
        sync_retained_earnings(cursor)
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Product added successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/add-stock/<int:product_id>', methods=['POST'])
@login_required
@owner_required
def add_stock(product_id):
    """Add stock to existing product and record purchase expense"""
    try:
        data = request.json
        quantity = int(data['quantity'])
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Get product details
        cursor.execute('SELECT name, supplier_price FROM products WHERE id = ?', (product_id,))
        product = cursor.fetchone()
        
        if not product:
            return jsonify({'success': False, 'message': 'Product not found'})
        
        # Update stock
        cursor.execute('UPDATE products SET stock = stock + ? WHERE id = ?', (quantity, product_id))
        
        # Record purchase expense
        purchase_amount = product['supplier_price'] * quantity
        today = datetime.now().strftime('%Y-%m-%d')
        
        cursor.execute('''
            INSERT INTO expenses (date, category, description, amount, payment_method)
            VALUES (?, ?, ?, ?, ?)
        ''', (today, 'Purchase', f"Restock of {product['name']} ({quantity} units)", 
              purchase_amount, 'cash'))
        
        # Create journal entries
        cursor.execute('''
            INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (today, '1200', 'Inventory', f"Restock of {product['name']}", 'RESTOCK', purchase_amount, 0))
        
        cursor.execute('''
            INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (today, '1000', 'Cash', f"Restock of {product['name']}", 'RESTOCK', 0, purchase_amount))
        
        # Update account balances
        cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?',
                     (purchase_amount, '1200'))
        cursor.execute('UPDATE chart_of_accounts SET balance = balance - ? WHERE code = ?',
                     (purchase_amount, '1000'))
        
        sync_retained_earnings(cursor)
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': f'Added {quantity} units to stock'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/delete-product/<int:product_id>', methods=['DELETE'])
@login_required
@owner_required
def delete_product(product_id):
    """Delete a product (Owner only)"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if product has been sold
        cursor.execute('SELECT COUNT(*) as count FROM sale_items WHERE product_id = ?', (product_id,))
        if cursor.fetchone()['count'] > 0:
            conn.close()
            return jsonify({'success': False, 'message': 'Cannot delete product with sales history'})
        
        # Delete product
        cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Product deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ============================================================================
# API ENDPOINTS - Customer Management
# ============================================================================

@app.route('/api/add-customer', methods=['POST'])
@login_required
def add_customer():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO customers (name, phone, credit_limit, balance)
            VALUES (?, ?, ?, 0)
        ''', (data['name'], data['phone'], float(data['credit_limit'])))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Customer added successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/record-payment/<int:customer_id>', methods=['POST'])
@login_required
def record_payment(customer_id):
    try:
        data = request.json
        amount = float(data['amount'])
        
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT balance, name FROM customers WHERE id = ?', (customer_id,))
        customer = cursor.fetchone()
        
        if not customer:
            return jsonify({'success': False, 'message': 'Customer not found'})
        
        if amount > customer['balance']:
            return jsonify({'success': False, 'message': 'Payment exceeds balance'})
        
        # Update customer balance
        cursor.execute('UPDATE customers SET balance = balance - ? WHERE id = ?', (amount, customer_id))
        
        # Create journal entries
        today = datetime.now().strftime('%Y-%m-%d')
        
        cursor.execute('''
            INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (today, '1000', 'Cash', f"Payment from {customer['name']}", 'PAYMENT', amount, 0))
        
        cursor.execute('''
            INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (today, '1100', 'Accounts Receivable', f"Payment from {customer['name']}", 'PAYMENT', 0, amount))
        
        # Update account balances
        cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?', (amount, '1000'))
        cursor.execute('UPDATE chart_of_accounts SET balance = balance - ? WHERE code = ?', (amount, '1100'))
        
        sync_retained_earnings(cursor)
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Payment recorded successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ============================================================================
# API ENDPOINTS - Expense Management
# ============================================================================

@app.route('/api/add-expense', methods=['POST'])
@login_required
@owner_required
def add_expense():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO expenses (date, category, description, amount, payment_method)
            VALUES (?, ?, ?, ?, ?)
        ''', (data['date'], data['category'], data['description'], 
              float(data['amount']), data['payment_method']))
        
        # Create journal entries
        amount = float(data['amount'])
        
        # Determine expense account code
        expense_code = '5800'  # Miscellaneous by default
        if data['category'] == 'Rent':
            expense_code = '5100'
        elif data['category'] == 'Utilities':
            expense_code = '5200'
        elif data['category'] == 'Salaries':
            expense_code = '5300'
        elif data['category'] == 'Transportation':
            expense_code = '5400'
        elif data['category'] == 'Office Supplies':
            expense_code = '5500'
        elif data['category'] == 'Advertising':
            expense_code = '5600'
        elif data['category'] == 'Repairs':
            expense_code = '5700'
        
        cursor.execute('''
            INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (data['date'], expense_code, f"{data['category']} Expense", data['description'], 'EXPENSE', amount, 0))
        
        # Credit cash or bank
        cash_code = '1000' if data['payment_method'] == 'cash' else '1000'
        cursor.execute('''
            INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (data['date'], cash_code, 'Cash', data['description'], 'EXPENSE', 0, amount))
        
        # Update balances
        cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?', (amount, expense_code))
        cursor.execute('UPDATE chart_of_accounts SET balance = balance - ? WHERE code = ?', (amount, cash_code))
        
        sync_retained_earnings(cursor)
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Expense added successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})



# ============================================================================
# API ENDPOINTS - Account Balance Management (Owner only)
# ============================================================================

@app.route('/api/update-account-balance', methods=['POST'])
@login_required
@owner_required
def update_account_balance():
    """Owner can edit any account balance directly"""
    try:
        data = request.json
        code = data['code']
        new_balance = float(data['balance'])

        conn = get_db()
        cursor = conn.cursor()

        # Get current balance
        cursor.execute('SELECT balance, name FROM chart_of_accounts WHERE code = ?', (code,))
        account = cursor.fetchone()
        if not account:
            conn.close()
            return jsonify({'success': False, 'message': 'Account not found'})

        diff = new_balance - account['balance']

        # Update balance
        cursor.execute('UPDATE chart_of_accounts SET balance = ? WHERE code = ?', (new_balance, code))

        # Record adjustment in general ledger
        today = datetime.now().strftime('%Y-%m-%d')
        if diff != 0:
            cursor.execute('''
                INSERT INTO general_ledger (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (today, code, account['name'], 'Manual balance adjustment by owner', 'ADJ',
                  diff if diff > 0 else 0, -diff if diff < 0 else 0))

        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': f'{account["name"]} balance updated to ₱{new_balance:,.2f}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ============================================================================
# MISSING TABLES - Auto-migrate on startup
# ============================================================================

def migrate_missing_tables():
    """Add any missing tables/columns for refunds, credit history, void status"""
    conn = get_db()
    cursor = conn.cursor()

    # Add status/void columns to sales if missing
    cursor.execute("PRAGMA table_info(sales)")
    sales_cols = [col[1] for col in cursor.fetchall()]
    if 'status' not in sales_cols:
        cursor.execute("ALTER TABLE sales ADD COLUMN status TEXT DEFAULT 'active'")
    if 'voided_at' not in sales_cols:
        cursor.execute("ALTER TABLE sales ADD COLUMN voided_at TIMESTAMP")
    if 'void_reason' not in sales_cols:
        cursor.execute("ALTER TABLE sales ADD COLUMN void_reason TEXT")

    # Refunds table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS refunds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            notes TEXT,
            refund_amount REAL NOT NULL,
            refund_method TEXT NOT NULL,
            processed_by INTEGER NOT NULL,
            processed_by_name TEXT NOT NULL,
            customer_name TEXT,
            refunded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sale_id) REFERENCES sales(id)
        )
    ''')

    # Refund items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS refund_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            refund_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (refund_id) REFERENCES refunds(id)
        )
    ''')

    # Credit transactions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS credit_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            sale_id INTEGER,
            type TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    ''')

    conn.commit()
    conn.close()

# Run migration
migrate_missing_tables()

# ============================================================================
# REFUNDS & VOIDS - Routes
# ============================================================================

@app.route('/refunds')
@login_required
@owner_required
def refunds_view():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT r.*, u.name as processed_by_name,
               COALESCE(c.name, 'Walk-in') as customer_name
        FROM refunds r
        LEFT JOIN users u ON r.processed_by = u.id
        LEFT JOIN sales s ON r.sale_id = s.id
        LEFT JOIN customers c ON s.customer_id = c.id
        ORDER BY r.refunded_at DESC
    ''')
    refunds = cursor.fetchall()
    conn.close()
    return render_template('refunds.html', refunds=refunds)


@app.route('/api/sale/<int:sale_id>/details')
@login_required
def get_sale_details(sale_id):
    """Get sale items for refund modal"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM sales WHERE id = ?', (sale_id,))
        sale = cursor.fetchone()
        if not sale:
            conn.close()
            return jsonify({'success': False, 'message': 'Sale not found'})

        cursor.execute('SELECT * FROM sale_items WHERE sale_id = ?', (sale_id,))
        items = cursor.fetchall()
        conn.close()

        return jsonify({
            'success': True,
            'sale': dict(sale),
            'items': [dict(i) for i in items]
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/refund/<int:sale_id>', methods=['POST'])
@login_required
@owner_required
def process_refund(sale_id):
    """Void a sale and process refund"""
    try:
        data = request.json
        reason = data.get('reason', 'Defective')
        notes = data.get('notes', '')

        conn = get_db()
        cursor = conn.cursor()

        # Get sale
        cursor.execute('SELECT * FROM sales WHERE id = ?', (sale_id,))
        sale = cursor.fetchone()
        if not sale:
            conn.close()
            return jsonify({'success': False, 'message': 'Sale not found'})
        if sale['status'] == 'voided':
            conn.close()
            return jsonify({'success': False, 'message': 'Sale already voided'})

        # Get sale items
        cursor.execute('SELECT * FROM sale_items WHERE sale_id = ?', (sale_id,))
        items = cursor.fetchall()

        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        today = datetime.now().strftime('%Y-%m-%d')

        # Restore stock for each item
        for item in items:
            cursor.execute('UPDATE products SET stock = stock + ? WHERE id = ?',
                           (item['quantity'], item['product_id']))

        # Mark sale as voided
        cursor.execute('''
            UPDATE sales SET status = 'voided', voided_at = ?, void_reason = ?
            WHERE id = ?
        ''', (now, reason, sale_id))

        # Reverse journal entries
        refund_amount = sale['total']
        if sale['payment_method'] == 'cash':
            # Reverse: debit Sales Revenue, credit Cash
            cursor.execute('''INSERT INTO general_ledger
                (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, '4000', 'Sales Revenue', ?, ?, ?, 0)
            ''', (today, f'VOID Sale #{sale_id} - {reason}', f'VOID-{sale_id}', refund_amount))
            cursor.execute('''INSERT INTO general_ledger
                (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, '1000', 'Cash', ?, ?, 0, ?)
            ''', (today, f'VOID Sale #{sale_id} - Refund issued', f'VOID-{sale_id}', refund_amount))
        else:
            # Credit sale - reverse AR
            cursor.execute('''INSERT INTO general_ledger
                (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, '4000', 'Sales Revenue', ?, ?, ?, 0)
            ''', (today, f'VOID Credit Sale #{sale_id} - {reason}', f'VOID-{sale_id}', refund_amount))
            cursor.execute('''INSERT INTO general_ledger
                (date, account_code, account_name, description, reference, debit, credit)
                VALUES (?, '1100', 'Accounts Receivable', ?, ?, 0, ?)
            ''', (today, f'VOID Credit Sale #{sale_id}', f'VOID-{sale_id}', refund_amount))
            # Reduce customer balance
            if sale['customer_id']:
                cursor.execute('UPDATE customers SET balance = balance - ? WHERE id = ?',
                               (refund_amount, sale['customer_id']))
                cursor.execute('''INSERT INTO credit_transactions
                    (customer_id, sale_id, type, amount, description, date)
                    VALUES (?, ?, 'payment', ?, ?, ?)
                ''', (sale['customer_id'], sale_id,
                      refund_amount, f'VOID/Refund - {reason}', now))

        # Reverse COGS
        total_cost = sum(i['cost'] * i['quantity'] for i in items)
        cursor.execute('''INSERT INTO general_ledger
            (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, '1200', 'Inventory', ?, ?, ?, 0)
        ''', (today, f'VOID Sale #{sale_id} - Stock restored', f'VOID-{sale_id}', total_cost))
        cursor.execute('''INSERT INTO general_ledger
            (date, account_code, account_name, description, reference, debit, credit)
            VALUES (?, '5000', 'Cost of Goods Sold', ?, ?, 0, ?)
        ''', (today, f'VOID Sale #{sale_id} - COGS reversed', f'VOID-{sale_id}', total_cost))

        # Update account balances
        update_account_balance_direct(cursor, '4000', -refund_amount)
        update_account_balance_direct(cursor, '1200', total_cost)
        update_account_balance_direct(cursor, '5000', -total_cost)
        if sale['payment_method'] == 'cash':
            update_account_balance_direct(cursor, '1000', -refund_amount)
        else:
            update_account_balance_direct(cursor, '1100', -refund_amount)

        # Get customer name
        customer_name = 'Walk-in'
        if sale['customer_id']:
            cursor.execute('SELECT name FROM customers WHERE id = ?', (sale['customer_id'],))
            c = cursor.fetchone()
            if c:
                customer_name = c['name']

        # Record refund
        cursor.execute('''INSERT INTO refunds
            (sale_id, reason, notes, refund_amount, refund_method, processed_by, processed_by_name, customer_name, refunded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (sale_id, reason, notes, refund_amount,
              sale['payment_method'], session['user_id'], session['name'],
              customer_name, now))

        refund_id = cursor.lastrowid
        for item in items:
            cursor.execute('''INSERT INTO refund_items
                (refund_id, product_id, product_name, quantity, price, subtotal)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (refund_id, item['product_id'], item['product_name'],
                  item['quantity'], item['price'], item['subtotal']))

        sync_retained_earnings(cursor)
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': f'Sale #{sale_id} voided and refund of ₱{refund_amount:,.2f} processed.'})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


def update_account_balance_direct(cursor, code, delta):
    """Helper to update account balance by delta"""
    cursor.execute('UPDATE chart_of_accounts SET balance = balance + ? WHERE code = ?', (delta, code))


def sync_retained_earnings(cursor):
    """Auto-update Retained Earnings (3100) = Revenue - Expenses in real-time."""
    cursor.execute("SELECT COALESCE(SUM(balance), 0) FROM chart_of_accounts WHERE type = 'revenue'")
    total_revenue = cursor.fetchone()[0]
    cursor.execute("SELECT COALESCE(SUM(balance), 0) FROM chart_of_accounts WHERE type = 'expense'")
    total_expenses = cursor.fetchone()[0]
    cursor.execute("UPDATE chart_of_accounts SET balance = ? WHERE code = '3100'", (total_revenue - total_expenses,))


# ============================================================================
# CREDIT HISTORY - Route
# ============================================================================

@app.route('/api/credit-history/<int:customer_id>')
@login_required
def get_credit_history(customer_id):
    """Get dated credit transaction history for a customer"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM customers WHERE id = ?', (customer_id,))
        customer = cursor.fetchone()
        if not customer:
            conn.close()
            return jsonify({'success': False, 'message': 'Customer not found'})

        cursor.execute('''
            SELECT * FROM credit_transactions
            WHERE customer_id = ?
            ORDER BY date DESC
        ''', (customer_id,))
        transactions = cursor.fetchall()
        conn.close()

        return jsonify({
            'success': True,
            'customer': {
                'id': customer['id'],
                'name': customer['name'],
                'credit_limit': customer['credit_limit'],
                'balance': customer['balance']
            },
            'transactions': [dict(t) for t in transactions]
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


# ============================================================================
# CLEAR DATA - Routes (Owner Only)
# ============================================================================

@app.route('/clear-data')
@owner_required
def clear_data_view():
    """Clear Data management page"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM sales WHERE (status IS NULL OR status != 'voided')")
    sales_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM expenses")
    expenses_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM refunds")
    refunds_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM customers")
    customers_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM general_ledger")
    ledger_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM products")
    products_count = cursor.fetchone()[0]
    cursor.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE (status IS NULL OR status != 'voided')")
    sales_total = cursor.fetchone()[0]
    cursor.execute("SELECT COALESCE(SUM(amount),0) FROM expenses")
    expenses_total = cursor.fetchone()[0]
    conn.close()
    return render_template('clear_data.html',
        sales_count=sales_count, expenses_count=expenses_count,
        refunds_count=refunds_count, customers_count=customers_count,
        ledger_count=ledger_count, products_count=products_count,
        sales_total=sales_total, expenses_total=expenses_total)


@app.route('/api/clear-data', methods=['POST'])
@owner_required
def clear_data():
    """Clear specific or all data — owner only"""
    data = request.get_json()
    target = data.get('target')  # 'sales','expenses','refunds','customers','ledger','products','all'
    confirmation = data.get('confirmation', '')

    if confirmation != 'CONFIRM':
        return jsonify({'success': False, 'message': 'Invalid confirmation. Type CONFIRM exactly.'})

    PROTECTED_ACCOUNTS = ['1300', '2000', '2100', '3000']

    try:
        conn = get_db()
        cursor = conn.cursor()

        def reset_transaction_accounts(cursor):
            """Reset all auto-calculated account balances to 0"""
            cursor.execute("""
                UPDATE chart_of_accounts SET balance = 0
                WHERE code NOT IN ('1300','2000','2100','3000')
            """)

        if target == 'sales':
            cursor.execute("DELETE FROM sale_items")
            cursor.execute("DELETE FROM sales")
            # Reset sales-related accounts
            cursor.execute("UPDATE chart_of_accounts SET balance = 0 WHERE code IN ('1000','1100','4000','4100','5000')")
            # Reset customer balances
            cursor.execute("UPDATE customers SET balance = 0")
            cursor.execute("DELETE FROM credit_transactions")
            sync_retained_earnings(cursor)
            message = "All sales, receipts, and related ledger data cleared."

        elif target == 'expenses':
            cursor.execute("DELETE FROM expenses")
            cursor.execute("UPDATE chart_of_accounts SET balance = 0 WHERE type = 'expense'")
            sync_retained_earnings(cursor)
            message = "All expense records cleared."

        elif target == 'refunds':
            cursor.execute("DELETE FROM refund_items")
            cursor.execute("DELETE FROM refunds")
            cursor.execute("UPDATE sales SET status = NULL, voided_at = NULL, void_reason = NULL WHERE status = 'voided'")
            message = "All refund and void records cleared."

        elif target == 'customers':
            cursor.execute("DELETE FROM credit_transactions")
            cursor.execute("UPDATE customers SET balance = 0")
            cursor.execute("UPDATE chart_of_accounts SET balance = 0 WHERE code = '1100'")
            sync_retained_earnings(cursor)
            message = "All customer balances and credit history cleared. Customer records kept."

        elif target == 'ledger':
            cursor.execute("DELETE FROM general_ledger")
            reset_transaction_accounts(cursor)
            sync_retained_earnings(cursor)
            message = "General Ledger cleared. Account balances reset."

        elif target == 'products':
            cursor.execute("UPDATE products SET stock = 0")
            cursor.execute("UPDATE chart_of_accounts SET balance = 0 WHERE code = '1200'")
            message = "All product stock counts reset to 0."

        elif target == 'all':
            # Nuclear option — reset everything except users and base account structure
            cursor.execute("DELETE FROM sale_items")
            cursor.execute("DELETE FROM sales")
            cursor.execute("DELETE FROM expenses")
            cursor.execute("DELETE FROM refund_items")
            cursor.execute("DELETE FROM refunds")
            cursor.execute("DELETE FROM general_ledger")
            cursor.execute("DELETE FROM credit_transactions")
            cursor.execute("UPDATE customers SET balance = 0")
            cursor.execute("UPDATE products SET stock = 0")
            reset_transaction_accounts(cursor)
            sync_retained_earnings(cursor)
            message = "ALL data cleared. System reset to clean state. User accounts and product list preserved."

        else:
            conn.close()
            return jsonify({'success': False, 'message': 'Unknown clear target.'})

        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': message})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


# ============================================================================
# RUN APPLICATION
# ============================================================================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
