import streamlit as st
import sqlite3
import os

DB_PATH = "data/ebooks.db"

st.set_page_config(page_title="📦 กระเป๋าฉัน", layout="wide")
st.title("📦 กระเป๋าฉัน")

# ตรวจสอบว่าผู้ใช้ล็อกอิน
if "username" not in st.session_state:
    st.warning("🔒 กรุณาเข้าสู่ระบบก่อนดูคำสั่งซื้อ")
    st.stop()

username = st.session_state["username"]

# ฟังก์ชันย้อนกลับ
if st.button("🔙 ย้อนกลับหน้าร้าน", use_container_width=True):
        st.switch_page("pages/1_Home.py")

# สร้างโฟลเดอร์ data ถ้ายังไม่มี
os.makedirs("data", exist_ok=True)

# ฟังก์ชันเชื่อมฐานข้อมูล
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    # สร้างตาราง orders และ order_items ถ้ายังไม่มี
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            total_price REAL,
            status TEXT DEFAULT 'รอการตรวจสอบ',
            payment_slip TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            book_id INTEGER,
            title TEXT,
            quantity INTEGER,
            file_path TEXT
        )
    """)
    # ตรวจสอบและเพิ่มคอลัมน์ email และ note อัตโนมัติ
    c = conn.cursor()
    c.execute("PRAGMA table_info(orders)")
    columns = [col[1] for col in c.fetchall()]
    if "email" not in columns:
        c.execute("ALTER TABLE orders ADD COLUMN email TEXT")
    if "note" not in columns:
        c.execute("ALTER TABLE orders ADD COLUMN note TEXT")
    conn.commit()
    return conn

# เปิด connection
conn = get_connection()
c = conn.cursor()

# ดึงคำสั่งซื้อของผู้ใช้
c.execute("SELECT id, status, email, note FROM orders WHERE username=? ORDER BY id DESC", (username,))
orders = c.fetchall()

if not orders:
    st.info("🛍️ ยังไม่มีคำสั่งซื้อ")
else:
    for order in orders:
        order_id, status, email, note = order
        st.markdown("---")
        st.markdown(f"### 🧾 คำสั่งซื้อ #{order_id} | สถานะ: **{status}**")

        # แสดงรายการสินค้าและจำนวน
        c.execute("SELECT title, quantity FROM order_items WHERE order_id=?", (order_id,))
        items = c.fetchall()
        for title, quantity in items:
            st.write(f"- 📖 {title} x{quantity}")

        # ถ้าสถานะอนุมัติแล้ว ให้กรอกอีเมลจัดส่ง
        if status == "อนุมัติ":
            st.markdown("✉️ กรอกอีเมลสำหรับจัดส่งหนังสือตามจำนวนเล่ม ")
            email_inputs = []
            for title, quantity in items:
                for i in range(quantity):
                    key = f"order{order_id}_{title}_{i}"
                    email_val = st.text_input(f"{title} เล่มที่ {i+1}", value=email or "", key=key)
                    email_inputs.append(email_val)

            # ช่องกรอกข้อความเพิ่มเติม
            note_input = st.text_area("📝 ข้อความเพิ่มเติมสำหรับคำสั่งซื้อ", value=note or "", key=f"note_{order_id}")

            if st.button(f"💾 บันทึกคำสั่งซื้อ #{order_id}", key=f"save_{order_id}"):
                # บันทึกอีเมลรวมเป็น string แยกด้วย comma
                email_str = ",".join(email_inputs)
                c.execute("UPDATE orders SET email=?, note=? WHERE id=?", (email_str, note_input, order_id))
                conn.commit()
                st.success(f"✅ บันทึกอีเมลและข้อความสำหรับคำสั่งซื้อ #{order_id} เรียบร้อยแล้ว")
        else:
            st.info("⏳ รอการอนุมัติจากผู้ดูแลระบบ จึงสามารถกรอกอีเมลจัดส่งและข้อความได้")

conn.close()
