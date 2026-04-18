from flask import Flask, render_template, request, redirect, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "sap_erp_secret"

COMPANY = "Anil Enterprises Pvt. Ltd."
COMPANY_CODE = "AN01"
PLANT = "AN_P1 — Delhi Plant"
FY = "2025-2026"

def db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS vendors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vendor_code TEXT UNIQUE, name TEXT, contact TEXT,
        city TEXT, gstin TEXT, account_group TEXT DEFAULT "LIEF",
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_code TEXT UNIQUE, name TEXT, contact TEXT,
        city TEXT, gstin TEXT, account_group TEXT DEFAULT "KUNA",
        credit_limit REAL DEFAULT 500000,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS materials(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_code TEXT UNIQUE, name TEXT,
        material_type TEXT DEFAULT "HAWA",
        stock INTEGER DEFAULT 0, price REAL,
        unit TEXT DEFAULT "Nos", reorder_level INTEGER DEFAULT 10,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS purchase_orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        po_number TEXT UNIQUE, vendor_id INTEGER, material_id INTEGER,
        qty INTEGER, unit_price REAL, total REAL,
        status TEXT DEFAULT "GR Posted",
        po_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(vendor_id) REFERENCES vendors(id),
        FOREIGN KEY(material_id) REFERENCES materials(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS sales_orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        so_number TEXT UNIQUE, customer_id INTEGER, material_id INTEGER,
        qty INTEGER, unit_price REAL, total REAL,
        status TEXT DEFAULT "GI Posted",
        so_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(customer_id) REFERENCES customers(id),
        FOREIGN KEY(material_id) REFERENCES materials(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS ledger(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_number TEXT UNIQUE, doc_type TEXT, type TEXT,
        amount REAL, gl_account TEXT, description TEXT,
        reference TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

def next_code(prefix, table):
    conn = db()
    c = conn.cursor()
    c.execute(f"SELECT COUNT(*) as cnt FROM {table}")
    n = c.fetchone()['cnt'] + 1
    conn.close()
    return f"{prefix}{n:04d}"

@app.route('/')
def index():
    conn = db()
    c = conn.cursor()
    c.execute("SELECT * FROM materials ORDER BY name")
    materials = c.fetchall()
    c.execute("SELECT COUNT(*) as cnt FROM vendors"); vendor_count = c.fetchone()['cnt']
    c.execute("SELECT COUNT(*) as cnt FROM customers"); customer_count = c.fetchone()['cnt']
    c.execute("SELECT COUNT(*) as cnt FROM purchase_orders"); po_count = c.fetchone()['cnt']
    c.execute("SELECT COUNT(*) as cnt FROM sales_orders"); so_count = c.fetchone()['cnt']
    c.execute("SELECT COALESCE(SUM(amount),0) as t FROM ledger WHERE type='Payable'"); total_payable = c.fetchone()['t']
    c.execute("SELECT COALESCE(SUM(amount),0) as t FROM ledger WHERE type='Receivable'"); total_receivable = c.fetchone()['t']
    c.execute("SELECT * FROM ledger ORDER BY id DESC LIMIT 5"); recent_ledger = c.fetchall()
    c.execute("SELECT * FROM materials WHERE stock <= reorder_level"); low_stock = c.fetchall()
    conn.close()
    return render_template("index.html", materials=materials,
        vendor_count=vendor_count, customer_count=customer_count,
        po_count=po_count, so_count=so_count,
        total_payable=total_payable, total_receivable=total_receivable,
        recent_ledger=recent_ledger, low_stock=low_stock,
        company=COMPANY, company_code=COMPANY_CODE, plant=PLANT, fy=FY)

@app.route('/vendors', methods=['GET','POST'])
def vendors():
    conn = db()
    c = conn.cursor()
    if request.method == 'POST':
        code = next_code("VEN", "vendors")
        try:
            c.execute("INSERT INTO vendors(vendor_code,name,contact,city,gstin,account_group) VALUES (?,?,?,?,?,?)",
                (code, request.form['name'], request.form['contact'],
                 request.form['city'], request.form['gstin'],
                 request.form.get('account_group','LIEF')))
            conn.commit()
            flash(f"✅ Vendor {code} — {request.form['name']} created successfully!", "success")
        except Exception as e:
            flash(f"Error: {e}", "danger")
    c.execute("SELECT * FROM vendors ORDER BY id DESC")
    vendors = c.fetchall()
    conn.close()
    return render_template("vendors.html", vendors=vendors, company=COMPANY)

@app.route('/vendors/delete/<int:id>')
def delete_vendor(id):
    conn = db()
    conn.execute("DELETE FROM vendors WHERE id=?", (id,))
    conn.commit(); conn.close()
    flash("Vendor deleted.", "info")
    return redirect('/vendors')

@app.route('/customers', methods=['GET','POST'])
def customers():
    conn = db()
    c = conn.cursor()
    if request.method == 'POST':
        code = next_code("CUS", "customers")
        try:
            c.execute("INSERT INTO customers(customer_code,name,contact,city,gstin,account_group,credit_limit) VALUES (?,?,?,?,?,?,?)",
                (code, request.form['name'], request.form['contact'],
                 request.form['city'], request.form['gstin'],
                 request.form.get('account_group','KUNA'),
                 float(request.form.get('credit_limit', 500000))))
            conn.commit()
            flash(f"✅ Customer {code} — {request.form['name']} created successfully!", "success")
        except Exception as e:
            flash(f"Error: {e}", "danger")
    c.execute("SELECT * FROM customers ORDER BY id DESC")
    customers = c.fetchall()
    conn.close()
    return render_template("customers.html", customers=customers, company=COMPANY)

@app.route('/customers/delete/<int:id>')
def delete_customer(id):
    conn = db()
    conn.execute("DELETE FROM customers WHERE id=?", (id,))
    conn.commit(); conn.close()
    flash("Customer deleted.", "info")
    return redirect('/customers')

@app.route('/materials', methods=['GET','POST'])
def materials():
    conn = db()
    c = conn.cursor()
    if request.method == 'POST':
        code = next_code("MAT", "materials")
        try:
            c.execute("INSERT INTO materials(material_code,name,material_type,price,unit,reorder_level) VALUES (?,?,?,?,?,?)",
                (code, request.form['name'], request.form['material_type'],
                 float(request.form['price']), request.form['unit'],
                 int(request.form.get('reorder_level', 10))))
            conn.commit()
            flash(f"✅ Material {code} — {request.form['name']} created!", "success")
        except Exception as e:
            flash(f"Error: {e}", "danger")
    c.execute("SELECT * FROM materials ORDER BY name")
    mats = c.fetchall()
    conn.close()
    return render_template("materials.html", materials=mats, company=COMPANY)

@app.route('/materials/delete/<int:id>')
def delete_material(id):
    conn = db()
    conn.execute("DELETE FROM materials WHERE id=?", (id,))
    conn.commit(); conn.close()
    flash("Material deleted.", "info")
    return redirect('/materials')

@app.route('/purchase', methods=['GET','POST'])
def purchase():
    conn = db()
    c = conn.cursor()
    c.execute("SELECT * FROM vendors ORDER BY name"); vendors = c.fetchall()
    c.execute("SELECT * FROM materials ORDER BY name"); mats = c.fetchall()
    c.execute("""SELECT po.*, v.name as vendor_name, m.name as mat_name, m.unit
        FROM purchase_orders po
        JOIN vendors v ON po.vendor_id=v.id
        JOIN materials m ON po.material_id=m.id
        ORDER BY po.id DESC LIMIT 10""")
    recent_pos = c.fetchall()

    if request.method == 'POST':
        po_num = next_code("PO", "purchase_orders")
        vid = int(request.form['vendor_id'])
        mid = int(request.form['material_id'])
        qty = int(request.form['qty'])
        price = float(request.form['price'])
        total = qty * price
        doc_num = next_code("FI-AP", "ledger")
        c.execute("SELECT * FROM materials WHERE id=?", (mid,)); mat = c.fetchone()
        c.execute("INSERT INTO purchase_orders(po_number,vendor_id,material_id,qty,unit_price,total,status) VALUES (?,?,?,?,?,?,?)",
            (po_num, vid, mid, qty, price, total, "GR Posted"))
        c.execute("UPDATE materials SET stock=stock+?, price=? WHERE id=?", (qty, price, mid))
        c.execute("INSERT INTO ledger(doc_number,doc_type,type,amount,gl_account,description,reference) VALUES (?,?,?,?,?,?,?)",
            (doc_num, "KR", "Payable", total, "500000 — Accounts Payable",
             f"GR: {qty} {mat['unit']} of {mat['name']} @ ₹{price:.2f}", po_num))
        conn.commit()
        flash(f"✅ {po_num} created! Goods Receipt posted. Payable ₹{total:,.2f} recorded in FI (GL: 500000).", "success")
        conn.close()
        return redirect('/purchase')

    conn.close()
    return render_template("purchase.html", vendors=vendors, materials=mats,
                           recent_pos=recent_pos, company=COMPANY)

@app.route('/sale', methods=['GET','POST'])
def sale():
    conn = db()
    c = conn.cursor()
    c.execute("SELECT * FROM customers ORDER BY name"); customers = c.fetchall()
    c.execute("SELECT * FROM materials WHERE stock > 0 ORDER BY name"); mats = c.fetchall()
    c.execute("""SELECT so.*, cu.name as cust_name, m.name as mat_name, m.unit
        FROM sales_orders so
        JOIN customers cu ON so.customer_id=cu.id
        JOIN materials m ON so.material_id=m.id
        ORDER BY so.id DESC LIMIT 10""")
    recent_sos = c.fetchall()

    if request.method == 'POST':
        so_num = next_code("SO", "sales_orders")
        cid = int(request.form['customer_id'])
        mid = int(request.form['material_id'])
        qty = int(request.form['qty'])
        c.execute("SELECT * FROM materials WHERE id=?", (mid,)); mat = c.fetchone()
        if not mat or mat['stock'] < qty:
            flash(f"❌ Insufficient stock! Available: {mat['stock'] if mat else 0} {mat['unit'] if mat else ''}", "danger")
            conn.close()
            return redirect('/sale')
        total = qty * mat['price']
        doc_num = next_code("FI-AR", "ledger")
        c.execute("INSERT INTO sales_orders(so_number,customer_id,material_id,qty,unit_price,total,status) VALUES (?,?,?,?,?,?,?)",
            (so_num, cid, mid, qty, mat['price'], total, "GI Posted"))
        c.execute("UPDATE materials SET stock=stock-? WHERE id=?", (qty, mid))
        c.execute("INSERT INTO ledger(doc_number,doc_type,type,amount,gl_account,description,reference) VALUES (?,?,?,?,?,?,?)",
            (doc_num, "DR", "Receivable", total, "200000 — Accounts Receivable",
             f"GI: Sold {qty} {mat['unit']} of {mat['name']} @ ₹{mat['price']:.2f}", so_num))
        conn.commit()
        flash(f"✅ {so_num} created! Goods Issue posted. Receivable ₹{total:,.2f} recorded in FI (GL: 200000).", "success")
        conn.close()
        return redirect('/sale')

    conn.close()
    return render_template("sales.html", customers=customers, materials=mats,
                           recent_sos=recent_sos, company=COMPANY)

@app.route('/ledger')
def ledger():
    conn = db()
    c = conn.cursor()
    c.execute("SELECT * FROM ledger ORDER BY id DESC"); entries = c.fetchall()
    c.execute("SELECT COALESCE(SUM(amount),0) as t FROM ledger WHERE type='Payable'"); total_payable = c.fetchone()['t']
    c.execute("SELECT COALESCE(SUM(amount),0) as t FROM ledger WHERE type='Receivable'"); total_receivable = c.fetchone()['t']
    conn.close()
    return render_template("ledger.html", entries=entries,
        total_payable=total_payable, total_receivable=total_receivable, company=COMPANY)

@app.route('/reports')
def reports():
    conn = db()
    c = conn.cursor()
    c.execute("""SELECT v.name, v.vendor_code, COUNT(po.id) as po_count,
        COALESCE(SUM(po.total),0) as total_spend
        FROM vendors v LEFT JOIN purchase_orders po ON po.vendor_id=v.id
        GROUP BY v.id ORDER BY total_spend DESC""")
    vendor_report = c.fetchall()
    c.execute("""SELECT cu.name, cu.customer_code, COUNT(so.id) as so_count,
        COALESCE(SUM(so.total),0) as total_revenue
        FROM customers cu LEFT JOIN sales_orders so ON so.customer_id=cu.id
        GROUP BY cu.id ORDER BY total_revenue DESC""")
    customer_report = c.fetchall()
    c.execute("SELECT *, stock*price as value FROM materials ORDER BY value DESC")
    inventory_report = c.fetchall()
    c.execute("SELECT COALESCE(SUM(amount),0) as t FROM ledger WHERE type='Payable'"); tp = c.fetchone()['t']
    c.execute("SELECT COALESCE(SUM(amount),0) as t FROM ledger WHERE type='Receivable'"); tr = c.fetchone()['t']
    conn.close()
    return render_template("reports.html",
        vendor_report=vendor_report, customer_report=customer_report,
        inventory_report=inventory_report,
        total_payable=tp, total_receivable=tr, net=tr-tp,
        company=COMPANY)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
