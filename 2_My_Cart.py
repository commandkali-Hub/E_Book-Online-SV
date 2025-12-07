import streamlit as st
import sqlite3
import os
from PIL import Image
from datetime import date

# สำหรับสร้าง PDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm

# ---------------------------------------------
# 🔧 ตั้งค่า
# ---------------------------------------------
DB_PATH = "data/ebooks.db"
UPLOAD_FOLDER = "data/slips"
QR_PATH = "data/qrcode/payment_qr.png"
SLIP_FOLDER = "data/slips"
REPORT_DB = "data/report_sales.db"

os.makedirs("data", exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SLIP_FOLDER, exist_ok=True)

# ---------------------------------------------
# 🔧 ฟังก์ชันฐานข้อมูล
# ---------------------------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # ตาราง cart
    c.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            book_id INTEGER NOT NULL,
            title TEXT,
            price REAL,
            image_path TEXT,
            quantity INTEGER DEFAULT 1,
            status TEXT DEFAULT 'pending'
        )
    """)

    # ตาราง orders
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT
        )
    """)

    # ตรวจสอบคอลัมน์ที่หายไป
    c.execute("PRAGMA table_info(orders)")
    existing_columns = [col[1] for col in c.fetchall()]
    if "username" not in existing_columns:
        c.execute("ALTER TABLE orders ADD COLUMN username TEXT")
    if "total_price" not in existing_columns:
        c.execute("ALTER TABLE orders ADD COLUMN total_price REAL DEFAULT 0")
    if "status" not in existing_columns:
        c.execute("ALTER TABLE orders ADD COLUMN status TEXT")
    if "payment_slip" not in existing_columns:
        c.execute("ALTER TABLE orders ADD COLUMN payment_slip TEXT")

    conn.commit()
    conn.close()

# -----------------------------------------------------
# 🔧 ฟังก์ชันบันทึกยอดขายลง report_sales.db
# -----------------------------------------------------
def update_sales_report(order_total, total_items):
    conn = sqlite3.connect(REPORT_DB)
    c = conn.cursor()

    # สร้างตารางถ้ายังไม่มี
    c.execute("""
        CREATE TABLE IF NOT EXISTS report_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_type TEXT,
            report_date TEXT,
            total_sales REAL,
            total_orders INTEGER,
            total_items INTEGER,
            avg_order REAL
        )
    """)

    today = date.today().isoformat()

    c.execute("SELECT * FROM report_summary WHERE report_date=?", (today,))
    row = c.fetchone()

    if row:
        new_sales = row[3] + order_total
        new_orders = row[4] + 1
        new_items = row[5] + total_items
        avg_order = new_sales / new_orders

        c.execute("""
            UPDATE report_summary
            SET total_sales=?, total_orders=?, total_items=?, avg_order=?
            WHERE report_date=?
        """, (new_sales, new_orders, new_items, avg_order, today))

    else:
        avg_order = order_total
        c.execute("""
            INSERT INTO report_summary 
            (report_type, report_date, total_sales, total_orders, total_items, avg_order)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ("daily", today, order_total, 1, total_items, avg_order))

    conn.commit()
    conn.close()


# ---------------------------------------------
# โหลดสินค้าในตะกร้า
# ---------------------------------------------
def get_cart_items(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT id, title, price, image_path, quantity 
        FROM cart 
        WHERE username=? AND status='pending'
    """, (username,))
    items = c.fetchall()
    conn.close()
    return items

def update_quantity(cart_id, new_qty):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if new_qty > 0:
        c.execute("UPDATE cart SET quantity=? WHERE id=?", (new_qty, cart_id))
    else:
        c.execute("DELETE FROM cart WHERE id=?", (cart_id,))
    conn.commit()
    conn.close()

def clear_cart(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM cart WHERE username=? AND status='pending'", (username,))
    conn.commit()
    conn.close()

def save_order(username, total_price, status="รอการตรวจสอบ", slip_path=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO orders (username, total_price, status, payment_slip)
        VALUES (?, ?, ?, ?)
    """, (username, total_price, status, slip_path))
    conn.commit()
    conn.close()


# ---------------------------------------------
# 🔹 ฟังก์ชันสร้างสลิป PDF
# ---------------------------------------------
def generate_order_slip_pdf(username, order_id, items, total_price):
    filename = os.path.join(SLIP_FOLDER, f"order_{order_id}_{username}.pdf")
    c = canvas.Canvas(filename, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width / 2, height - 2*cm, "My E-Book Store")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(2*cm, height - 3*cm, f"Order Slip #{order_id}")
    c.setFont("Helvetica", 12)
    c.drawString(2*cm, height - 3.5*cm, f"Customer: {username}")

    c.drawString(2*cm, height - 4*cm, "Items:")
    y = height - 4.5*cm
    for title, quantity, price in items:
        c.drawString(2.5*cm, y, f"- {title} x{quantity} = {price*quantity:,.2f} THB")
        y -= 0.6*cm

    vat = total_price * 0.07
    grand_total = total_price + vat

    y -= 0.5*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2*cm, y, f"Subtotal: {total_price:,.2f} THB")
    y -= 0.5*cm
    c.drawString(2*cm, y, f"VAT 7%: {vat:,.2f} THB")
    y -= 0.5*cm
    c.drawString(2*cm, y, f"Grand Total: {grand_total:,.2f} THB")

    c.save()
    return filename


# ---------------------------------------------
# 🖥️ หน้า Streamlit
# ---------------------------------------------
st.set_page_config(page_title="🛒 ตะกร้าสินค้า", layout="centered")
st.title("🛒 ตะกร้าสินค้าของคุณ")

init_db()

if "username" not in st.session_state:
    st.warning("🔒 กรุณาเข้าสู่ระบบก่อนเพื่อดูตะกร้าสินค้าของคุณ")
    st.stop()

username = st.session_state["username"]
cart_items = get_cart_items(username)

if not cart_items:
    st.info("🛍️ ยังไม่มีสินค้าในตะกร้า")
    if st.button("🔙 ย้อนกลับหน้าร้าน", use_container_width=True):
        st.switch_page("pages/1_Home.py")
    st.stop()

# ---------------------------------------------
# แสดงสินค้าในตะกร้า
# ---------------------------------------------
st.subheader("📦 รายการสินค้าในตะกร้า")

subtotal = 0
for item in cart_items:
    cart_id, title, price, image_path, quantity = item
    subtotal += price * quantity

    cols = st.columns([1, 3, 2])
    with cols[0]:
        if image_path and os.path.exists(image_path):
            st.image(Image.open(image_path), width=100)
        else:
            st.image("https://via.placeholder.com/120x150?text=No+Image")

    with cols[1]:
        st.markdown(f"**{title}**")
        st.write(f"💰 Price: {price:,.2f} THB")
        st.write(f"📦 Quantity: {quantity}")

    with cols[2]:
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            if st.button("➕", key=f"plus_{cart_id}"):
                update_quantity(cart_id, quantity + 1)
                st.rerun()
        with btn_col2:
            if st.button("➖", key=f"minus_{cart_id}"):
                update_quantity(cart_id, quantity - 1)
                st.rerun()
        with btn_col3:
            if st.button("🗑️", key=f"del_{cart_id}"):
                update_quantity(cart_id, 0)
                st.rerun()

st.markdown(f"### 💵 Subtotal: {subtotal:,.2f} THB")
vat_amount = subtotal * 0.07
grand_total = subtotal + vat_amount
st.markdown(f"### 💵 VAT 7%: {vat_amount:,.2f} THB")
st.markdown(f"### 💵 Grand Total: {grand_total:,.2f} THB")

# ---------------------------------------------
# แสดง QR Code
# ---------------------------------------------
st.subheader("💳 Pay via QR Code")
if os.path.exists(QR_PATH):
    st.image(QR_PATH, width=200, caption="Scan QR to Pay")
else:
    st.info("QR code not available")

# ---------------------------------------------
# Upload Slip
# ---------------------------------------------
st.subheader("💳 Upload Payment Slip (Optional)")
uploaded_slip = st.file_uploader("Select file", type=["png","jpg","jpeg","pdf"])
slip_path = None
if uploaded_slip:
    save_path = os.path.join(UPLOAD_FOLDER, f"{username}_{uploaded_slip.name}")
    with open(save_path, "wb") as f:
        f.write(uploaded_slip.read())
    slip_path = save_path
    st.success("✅ Slip uploaded successfully")

# ---------------------------------------------
# ปุ่มดำเนินการ
# ---------------------------------------------
col1, col2 = st.columns([1,1])
with col1:
    if st.button("🔙 Back to Store", use_container_width=True):
        st.switch_page("pages/1_Home.py")

with col2:
    if st.button("✅ Confirm Order", use_container_width=True):

        # บันทึกคำสั่งซื้อ
        save_order(username, grand_total, status="Pending", slip_path=slip_path)

        # ดึง order_id ล่าสุด
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT id FROM orders WHERE username=? ORDER BY id DESC LIMIT 1", (username,))
        order_id = c.fetchone()[0]
        conn.close()

        # เตรียมข้อมูล PDF
        items = [(item[1], item[4], item[2]) for item in cart_items]

        # สร้าง PDF
        slip_file = generate_order_slip_pdf(username, order_id, items, subtotal)

        # ⛳ บันทึกยอดขายลง report_sales.db
        total_items = sum([item[4] for item in cart_items])
        update_sales_report(grand_total, total_items)

        # ล้างตะกร้า
        clear_cart(username)

        st.success("🎉 Order confirmed! Pending admin approval.")

        with open(slip_file, "rb") as f:
            st.download_button(
                label="📄 Download Order Slip",
                data=f,
                file_name=f"order_{order_id}.pdf",
                mime="application/pdf"
            )

        st.stop() 

