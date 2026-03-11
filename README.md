# 🏪 ALOBOG STORE - General Ledger System V2 (FULLY ENHANCED)

## 🎉 What's NEW in Version 2!

This version includes **ALL** your requested features plus many enhancements:

### ✅ NEW FEATURES IMPLEMENTED

1. **📊 Sales Reports Page**
   - Complete sales transaction history
   - Date and time of each sale
   - Quantity and category tracking
   - Search bar for products/customers
   - Scroll to top/bottom shortcuts
   - Export to CSV functionality
   - Print-friendly layout

2. **📅 Daily/Weekly/Monthly/Yearly Filters**
   - Filter all reports by time period
   - Sticky filter bar (stays visible when scrolling)
   - Available on: Sales Reports, General Ledger, Income Statement
   - Real-time date tracking with live clock

3. **🗑️ Delete Products** (Owner Only)
   - Remove products from inventory
   - Protection: Can't delete products with sales history
   - Confirmation dialog before deletion

4. **💰 Supplier/Bought Price Tracking**
   - Separate field for supplier purchase price
   - Automatic expense generation when buying stock
   - "Add Stock" button to restock existing products
   - Purchase expenses recorded in General Ledger
   - Inventory value automatically updated

5. **🏷️ Category Filtering**
   - Filter products by category in Inventory
   - Filter sales by product category in Sales Reports
   - Dropdown category selection

6. **🖨️ Enhanced Printable Receipts**
   - Professional market-style format
   - Print button on each sale
   - Clean layout optimized for thermal printers

7. **⏰ Live Clock in Sidebar** (Already implemented)
   - Real-time clock above logout
   - Shows time and date
   - Updates every second

8. **💾 Database Persistence**
   - All data stored in SQLite database
   - Reports never reset
   - Complete transaction history maintained

## 📋 Complete Feature List

### 💼 Accounting & Finance
- **Double-Entry Bookkeeping** - Automatic debit/credit entries
- **General Ledger** - Complete transaction history (now with period filters)
- **Chart of Accounts** - 20+ pre-configured accounts
- **Trial Balance** - Automatic verification
- **Income Statement** - Profit & Loss (now with period filters)
- **Balance Sheet** - Financial position
- **Automated Journal Entries** - All transactions recorded

### 🛒 Business Operations
- **Point of Sale (POS)** - Modern checkout interface
- **Sales Reports** - NEW! Complete sales analysis
- **Inventory Management** - Stock tracking with supplier prices
- **Delete Products** - NEW! Remove unwanted products
- **Add Stock** - NEW! Restock with automatic expense recording
- **Customer Management** - Credit/Utang system
- **Expense Tracking** - Categorized expenses
- **Purchase Tracking** - NEW! Auto-generated from inventory purchases

### 🎨 Design & UX
- **Professional Dark Theme** - Easy on the eyes
- **Smooth Animations** - Professional feel
- **Responsive Design** - Works on all devices
- **Sticky Filter Bars** - Stay visible while scrolling
- **Scroll Shortcuts** - Quick navigation on long pages
- **Live Clock** - Real-time date and time
- **Alert System** - Auto-fading notifications

### 🔐 Security
- **User Authentication** - Secure login
- **Role-Based Access** - Owner vs Cashier permissions
- **Owner-Only Features** - Protected functions
- **Session Management** - Secure sessions

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Installation

1. **Navigate to the folder**
   ```bash
   cd alobog_enhanced_v2
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   
   Or install manually:
   ```bash
   pip install Flask==3.0.0 Werkzeug==3.0.1
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Open your browser**
   Navigate to: `http://localhost:5000`

5. **Login**
   - **Owner Account**: Username: `admin` / Password: `admin123`
   - **Cashier Account**: Username: `cashier` / Password: `cashier123`

## 📖 How to Use NEW Features

### Sales Reports
1. Go to **Sales Reports** in the sidebar
2. Use filters:
   - **Period**: Today, This Week, This Month, This Year, All Time
   - **Category**: Filter by product category
   - **Search**: Find specific products or customers
3. Click **Export** to download CSV
4. Click **Print** for printable version
5. Use arrow buttons to scroll to top/bottom

### Delete Products
1. Go to **Inventory** (Owner only)
2. Find the product you want to delete
3. Click the red **trash icon**
4. Confirm deletion
5. **Note**: Products with sales history cannot be deleted

### Add Stock (with Supplier Price)
1. Go to **Inventory** (Owner only)
2. Find the product
3. Click the green **+ icon** (Add Stock)
4. Enter quantity to add
5. Review total purchase cost
6. Click **Add Stock**
7. Expense automatically recorded in accounting

### Creating New Products with Supplier Price
1. Go to **Inventory** (Owner only)
2. Click **Add Product**
3. Fill in:
   - Product Name
   - Category
   - Selling Price (what customers pay)
   - Cost Price (for profit calculation)
   - **Supplier Price** (what you pay supplier)
   - Initial Stock
4. If stock > 0, purchase expense is auto-generated
5. Click **Save Product**

### Using Period Filters
1. Go to any report (Sales Reports, General Ledger, Income Statement)
2. Select period from dropdown
3. Report updates automatically
4. Filter stays visible when scrolling (sticky)

## 💡 Important Notes

### Supplier Price vs Cost Price
- **Supplier Price**: What you actually pay the supplier per unit
- **Cost Price**: Average cost used for profit calculations (COGS)
- When you add stock, supplier price is used to calculate purchase expense

### Database
- All data is stored in `alobog_store.db`
- Database persists between server restarts
- No data loss
- Backup the .db file regularly

### Automatic Expense Generation
When you:
- Add a new product with stock > 0
- Add stock to existing products

The system automatically:
- Records purchase expense
- Updates Inventory account (debit)
- Updates Cash account (credit)
- Creates journal entries

## 📁 Project Structure

```
alobog_enhanced_v2/
├── app.py                      # Main application (1000+ lines)
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── alobog_store.db            # SQLite database (created on first run)
├── static/
│   ├── css/
│   │   └── style.css          # Enhanced styles (1400+ lines)
│   ├── js/
│   │   └── main.js            # Client-side JavaScript
│   └── images/
│       ├── logo.png
│       └── logoo.png
└── templates/                  # HTML templates
    ├── base.html              # Base layout with Sales Reports link
    ├── login.html             # Login page
    ├── splash.html            # Splash screen
    ├── dashboard.html         # Main dashboard
    ├── pos.html               # Point of Sale
    ├── sales_reports.html     # NEW! Sales reports with filters
    ├── inventory.html         # Enhanced inventory management
    ├── customers.html         # Customer management
    ├── expenses.html          # Expense tracking
    ├── general_ledger.html    # Enhanced with period filters
    ├── chart_of_accounts.html # Chart of accounts
    ├── trial_balance.html     # Trial balance
    ├── income_statement.html  # Enhanced with period filters
    ├── balance_sheet.html     # Balance sheet
    └── receipt.html           # Enhanced printable receipts
```

## 🎯 User Roles

### Owner (admin)
- ✅ Full access to all features
- ✅ View all financial reports
- ✅ Manage inventory (add/delete/restock products)
- ✅ Record expenses
- ✅ View accounting records
- ✅ Access sales reports with filters

### Cashier
- ✅ Access to POS system
- ✅ View inventory (read-only)
- ✅ Manage customers
- ✅ View sales reports
- ❌ Cannot add/delete products
- ❌ Cannot record expenses
- ❌ Cannot view accounting reports

## 🔧 Troubleshooting

**Port already in use?**
```bash
python app.py --port 5001
```

**Module not found?**
```bash
pip install Flask Werkzeug --break-system-packages
```

**Can't access from other devices?**
App runs on `0.0.0.0` by default, accessible from your network.

**Database locked error?**
This has been fixed with:
- WAL mode enabled
- Transaction retry logic
- Duplicate sale prevention
- Proper connection management

## 📊 Chart of Accounts

### Assets (1000-1999)
- 1000: Cash
- 1100: Accounts Receivable
- 1200: Inventory
- 1300: Equipment

### Liabilities (2000-2999)
- 2000: Accounts Payable
- 2100: Loans Payable

### Equity (3000-3999)
- 3000: Owner's Capital
- 3100: Retained Earnings

### Revenue (4000-4999)
- 4000: Sales Revenue
- 4100: Service Revenue

### Expenses (5000-5999)
- 5000: Cost of Goods Sold
- 5100: Rent Expense
- 5200: Utilities Expense
- 5300: Salaries Expense
- 5400: Transportation Expense
- 5500: Office Supplies Expense
- 5600: Advertising Expense
- 5700: Repairs Expense
- 5800: Miscellaneous Expense
- 5900: Purchase Expense (NEW!)

## 🔒 Security Notes

### Production Deployment
1. Change `app.secret_key` to a random string
2. Use environment variables for sensitive data
3. Enable HTTPS
4. Set `debug=False` in app.py
5. Use a production WSGI server (gunicorn, uWSGI)
6. Regular database backups

### Password Management
- Default passwords should be changed after first login
- Use strong passwords
- Passwords are hashed with Werkzeug's security functions

## 📱 Responsive Design

Works on:
- Desktop computers (1920px+) ✅
- Laptops (1366px+) ✅
- Tablets (768px+) ✅
- Mobile phones (320px+) ✅

## 🎨 Color Palette

- Primary Background: `#0f172a` (Deep Navy)
- Secondary Background: `#1e293b` (Slate)
- Accent Blue: `#3b82f6`
- Accent Green: `#10b981` (Success)
- Accent Red: `#ef4444` (Danger)
- Accent Orange: `#f59e0b` (Warning)
- Accent Purple: `#8b5cf6`

## ✨ Tips & Best Practices

1. **Regular Backups**: Copy `alobog_store.db` file regularly
2. **Stock Management**: Use "Add Stock" button instead of editing manually
3. **Category Consistency**: Use consistent category names for better filtering
4. **Period Filters**: Use time periods to analyze business performance
5. **Sales Reports**: Export to CSV for external analysis
6. **Print Receipts**: Always print receipts for cash transactions

## 📈 Business Insights

Use the new features to:
- Track daily/weekly/monthly sales trends
- Identify best-selling product categories
- Monitor inventory purchase costs
- Analyze profit margins by period
- Export data for accounting software

## 🆘 Support

If you encounter issues:
1. Check the browser console for errors (F12)
2. Check the terminal where Flask is running
3. Verify database file permissions
4. Ensure all dependencies are installed

## 📜 License

Created for educational purposes for Alobog Store.

## 👨‍💻 Development

Built with:
- **Backend**: Flask (Python 3.8+)
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Database**: SQLite 3
- **Icons**: Font Awesome 6.4.0
- **Fonts**: Segoe UI

---

**Version**: 2.0.0 (Fully Enhanced)
**Created**: 2024-2025
**Developer**: Debian Works

🎉 **Enjoy your fully enhanced Alobog Store system!** 🎉
