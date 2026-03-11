# ⚡ QUICK START GUIDE - Alobog Store V2

## 🚀 Get Started in 3 Minutes!

### Step 1: Install Dependencies (30 seconds)
```bash
cd alobog_enhanced_v2
pip install Flask==3.0.0 Werkzeug==3.0.1
```

### Step 2: Run the Application (5 seconds)
```bash
python app.py
```

### Step 3: Open Your Browser (5 seconds)
Go to: **http://localhost:5000**

### Step 4: Login (5 seconds)
**Owner Account**:
- Username: `admin`
- Password: `admin123`

**Cashier Account**:
- Username: `cashier`
- Password: `cashier123`

---

## 🎯 First Things to Try

### 1. Explore Sales Reports (NEW!)
1. Click **Sales Reports** in sidebar
2. Try different filters:
   - Select "Today" to see today's sales
   - Choose a category
   - Search for a product
3. Click **Export** to download CSV
4. Click **Print** to print the report

### 2. Add Stock to Products (NEW!)
1. Go to **Inventory** (as Owner)
2. Find a product with low stock
3. Click the green **+** button
4. Enter quantity (e.g., 50)
5. See the purchase cost calculated
6. Click **Add Stock**
7. ✅ Stock updated AND expense recorded!

### 3. Try Delete Product (NEW!)
1. Go to **Inventory** (as Owner)
2. Click **Add Product** to create a test product
3. Click the red **trash** icon next to it
4. Confirm deletion
5. Product removed!

### 4. Make a Sale
1. Go to **Point of Sale**
2. Click on products to add to cart
3. Choose payment method (Cash or Credit)
4. Enter amount paid (for cash)
5. Click **Complete Sale**
6. View/Print receipt

### 5. View Reports with Time Filters (NEW!)
1. Go to **General Ledger** (Owner only)
2. Select "This Month" from period filter
3. See only this month's transactions
4. Try other periods: Today, Week, Year

---

## 📊 Quick Feature Reference

### Main Pages
| Page | Access | What It Does |
|------|--------|--------------|
| Dashboard | Everyone | Overview, stats, graphs |
| Point of Sale | Everyone | Make sales |
| **Sales Reports** | Everyone | **NEW! View all sales with filters** |
| Inventory | Everyone | View/manage products |
| Customers | Everyone | Manage credit customers |
| Expenses | Owner | Record expenses |
| General Ledger | Owner | All accounting transactions |
| Financial Reports | Owner | Trial Balance, Income Statement, Balance Sheet |

### NEW Features Quick Access

**Sales Reports**:
- Sidebar → Sales Reports
- Filter by period, category, search
- Export to CSV

**Delete Product**:
- Inventory → Red trash icon → Confirm

**Add Stock**:
- Inventory → Green + icon → Enter quantity → Confirm

**Supplier Price**:
- When adding/editing products
- Separate from selling price
- Auto-generates expenses

**Period Filters**:
- Available on Sales Reports, General Ledger, Income Statement
- Dropdown at top: Today, Week, Month, Year, All Time

---

## 💡 Quick Tips

1. **Default Categories**: Beverages, Instant Noodles, Dairy, Canned Goods, Household, Condiments
   - You can add your own when creating products

2. **Supplier Price vs Selling Price**:
   - Supplier Price: What you pay (₱30)
   - Selling Price: What customer pays (₱45)
   - System tracks both separately

3. **Filter Combinations**:
   - You can combine filters! Example:
   - Period: This Week
   - Category: Beverages
   - Search: "Coca"

4. **Export Tips**:
   - Export Sales Reports to CSV
   - Open in Excel/Google Sheets
   - Great for external analysis

5. **Print Receipts**:
   - Every sale has a receipt
   - Click receipt number in Sales Reports
   - Or from POS after sale
   - Print button at top

---

## 🎓 Owner vs Cashier

### Owner Can:
✅ Everything Cashier can do PLUS:
✅ Add/Delete products
✅ Add stock to products
✅ Record expenses
✅ View all accounting reports
✅ See General Ledger
✅ Access Chart of Accounts

### Cashier Can:
✅ Make sales (POS)
✅ View Sales Reports
✅ View inventory (read-only)
✅ Manage customers
✅ Add new customers
✅ Record credit payments

---

## 🔧 Common Tasks

### Add a New Product (Owner)
1. Inventory → Add Product
2. Fill in:
   - Name: "Pineapple Juice 1L"
   - Category: "Beverages"
   - Selling Price: ₱55
   - Cost: ₱45
   - Supplier Price: ₱42
   - Stock: 100
3. Save
4. ✅ Product added AND purchase expense recorded!

### Restock a Product (Owner)
1. Inventory → Find product
2. Click green **+** button
3. Enter quantity: 50
4. See cost: 50 × ₱42 = ₱2,100
5. Confirm
6. ✅ Stock +50 AND expense ₱2,100 recorded!

### Make a Cash Sale
1. POS → Click products
2. Payment: Cash
3. Amount Paid: Enter amount
4. Complete Sale
5. ✅ Sale recorded, receipt available!

### Make a Credit Sale
1. POS → Click products
2. Payment: Credit
3. Select Customer
4. Complete Sale
5. ✅ Added to customer's balance!

### View Today's Sales
1. Sales Reports
2. Period: Today
3. ✅ See all today's transactions!

### Export Sales Data
1. Sales Reports
2. Set desired filters
3. Click **Export**
4. ✅ CSV file downloaded!

---

## ⚠️ Important Notes

### Database
- File: `alobog_store.db`
- Created automatically on first run
- **BACKUP REGULARLY!**
- All data stored here

### Defaults
- 8 sample products included
- 3 sample customers included
- Pre-configured Chart of Accounts
- Two user accounts (admin, cashier)

### First-Time Setup
1. Run app
2. Login as admin
3. Review sample products
4. Add your real products
5. Add your customers
6. Start making sales!

---

## 🆘 Troubleshooting

### "Port 5000 already in use"
```bash
python app.py --port 5001
```
Then go to http://localhost:5001

### "Module not found"
```bash
pip install Flask Werkzeug --break-system-packages
```

### "Can't delete product"
- Product has sales history
- Only delete products never sold

### "Where's the database?"
- Look for `alobog_store.db` in the same folder as `app.py`

### "Lost my data!"
- Stop! Don't restart yet
- Check for `alobog_store.db`
- If exists, data is safe
- If missing, check backups

---

## 🎯 Next Steps

After getting started:
1. ✅ Add your real products
2. ✅ Set correct supplier prices
3. ✅ Add your customers
4. ✅ Make test sales
5. ✅ Try all filters
6. ✅ Export some reports
7. ✅ Print a receipt
8. ✅ Check accounting reports
9. ✅ Backup database
10. ✅ Start using for real!

---

## 📚 Learn More

- **Full Documentation**: See README.md
- **What's New**: See CHANGES.md
- **Chart of Accounts**: Check README.md → Chart of Accounts section
- **Role Permissions**: README.md → User Roles section

---

## 🎉 You're All Set!

You now have a professional, full-featured general ledger system with:
- ✅ Sales tracking
- ✅ Inventory management
- ✅ Automatic accounting
- ✅ Advanced reporting
- ✅ Time period analysis
- ✅ Category filtering
- ✅ Export capabilities
- ✅ And much more!

**Happy selling! 🏪**

---

**Questions?** Read the full README.md
**Issues?** Check CHANGES.md for known limitations
**Version**: 2.0.0 by Debian Works
