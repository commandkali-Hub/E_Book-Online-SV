import streamlit as st
import sqlite3
import os
from PIL import Image

DB_PATH = "data/ebooks.db"
SLIP_FOLDER = "data/slips"
os.makedirs(SLIP_FOLDER, exist_ok=True)

st.set_page_config(page_title="📦 รายการคำสั่งซื้อ (Admin)", layout="wide")
st.title("📦 รายการคำสั่งซื้อ (Admin)")

# ตรวจสอบสิทธิ์ admin
if "role" not in st.session_state or st.session_state["role"] != "admin":
    st.error("🚫 Admin access only")
    st.stop()

# Trigger รีเฟรชหน้า
if "refresh_trigger" not in st.session_state:
    st.session_state["refresh_trigger"] = 0

def refresh_page():
    st.session_state["refresh_trigger"] += 1

# ปุ่มกลับหน้าหลัก
if st.button("🔙 กลับหน้าหลัก"):
    st.session_state["current_page"] = "home"
    refresh_page()

# เชื่อม DB
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# ตรวจสอบว่าคอลัมน์ price มีหรือไม่
c.execute("PRAGMA table_info(order_items)")
columns = [col[1] for col in c.fetchall()]
has_price = "price" in columns

# ดึงคำสั่งซื้อทั้งหมด
c.execute("SELECT id, username, total_price, status, payment_slip FROM orders ORDER BY id DESC")
orders = c.fetchall()

if not orders:
    st.info("ยังไม่มีคำสั่งซื้อ")
else:
    # ปุ่มลบ Order ทั้งหมด
    if st.button("🗑️ ลบ Order ทั้งหมด"):
        c.execute("DELETE FROM order_items")
        c.execute("DELETE FROM orders")
        conn.commit()
        refresh_page()

    for order in orders:
        order_id, username, total_price, status, payment_slip = order
        st.markdown("---")
        st.markdown(f"### 🧾 Order #{order_id} - ผู้สั่งซื้อ: {username}")
        st.markdown(f"💰 ยอดรวม: {total_price:,.2f} บาท | สถานะ: **{status}**")

        # แสดงรายการสินค้า
        if has_price:
            c.execute("SELECT title, quantity, price FROM order_items WHERE order_id=?", (order_id,))
        else:
            c.execute("SELECT title, quantity FROM order_items WHERE order_id=?", (order_id,))
        items = c.fetchall()

        if items:
            for item in items:
                if has_price:
                    title, quantity, price = item
                    st.write(f"- 📖 {title} x{quantity} = {price*quantity:,.2f} บาท")
                else:
                    title, quantity = item
                    st.write(f"- 📖 {title} x{quantity}")
        else:
            st.write("❌ ไม่มีสินค้าในคำสั่งซื้อนี้")

        # แสดงสลิป
        if payment_slip and os.path.exists(payment_slip):
            ext = os.path.splitext(payment_slip)[1].lower()
            if ext in [".png", ".jpg", ".jpeg"]:
                st.image(payment_slip, width=250, caption="สลิปโอนเงิน")
            elif ext == ".pdf":
                st.markdown(f"[📄 ดาวน์โหลด PDF สลิป]({payment_slip})")
        else:
            st.info("ยังไม่มีสลิปโอนเงิน")

        # ปุ่มอนุมัติ / ปฏิเสธ / ลบ
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button(f"✅ อนุมัติ Order #{order_id}", key=f"approve_{order_id}"):
                c.execute("UPDATE orders SET status='อนุมัติ' WHERE id=?", (order_id,))
                conn.commit()
                refresh_page()
        with col2:
            if st.button(f"❌ ปฏิเสธ Order #{order_id}", key=f"reject_{order_id}"):
                c.execute("UPDATE orders SET status='ปฏิเสธ' WHERE id=?", (order_id,))
                conn.commit()
                refresh_page()
        with col3:
            if st.button(f"🗑️ ลบ Order #{order_id}", key=f"delete_{order_id}"):
                c.execute("DELETE FROM order_items WHERE order_id=?", (order_id,))
                c.execute("DELETE FROM orders WHERE id=?", (order_id,))
                conn.commit()
                refresh_page()

conn.close()
