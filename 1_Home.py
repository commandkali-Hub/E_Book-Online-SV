import streamlit as st
import sqlite3
import os
from PIL import Image

# ✅ ตั้งค่าหน้า
st.set_page_config(page_title="📚 ร้านขาย E-Book ออนไลน์", layout="wide")

# ✅ เส้นทางฐานข้อมูลและโฟลเดอร์ภาพ
DB_PATH = "data/ebooks.db"
os.makedirs("data", exist_ok=True)
os.makedirs("uploads", exist_ok=True)

# -------------------------------------------------
# 🔹 ฟังก์ชันโหลดข้อมูลหนังสือจากฐานข้อมูล
# -------------------------------------------------
def get_books():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            author TEXT,
            price REAL,
            image_path TEXT,
            description TEXT
        )
    """)
    c.execute("SELECT id, title, author, price, image_path, description FROM books")
    books = c.fetchall()
    conn.close()
    return books


# -------------------------------------------------
# 🛒 เพิ่มสินค้าเข้าตะกร้า
# -------------------------------------------------
def add_to_cart(username, book_id, title, price, image_path):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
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

    # 🔹 ตรวจสอบว่ามีหนังสือนี้อยู่แล้วในตะกร้าหรือยัง
    c.execute("SELECT id, quantity FROM cart WHERE username=? AND book_id=? AND status='pending'",
              (username, book_id))
    existing = c.fetchone()
    if existing:
        c.execute("UPDATE cart SET quantity = quantity + 1 WHERE id=?", (existing[0],))
        st.info(f"📘 '{title}' ถูกเพิ่มจำนวนในตะกร้าแล้ว")
    else:
        c.execute(
            "INSERT INTO cart (username, book_id, title, price, image_path, quantity, status) VALUES (?, ?, ?, ?, ?, 1, 'pending')",
            (username, book_id, title, price, image_path)
        )
        st.success(f"✅ เพิ่ม '{title}' ลงในตะกร้าแล้ว!")

    conn.commit()
    conn.close()


# -------------------------------------------------
# 🔹 ฟังก์ชันนับจำนวนสินค้าในตะกร้า
# -------------------------------------------------
def get_cart_count(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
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
    c.execute("SELECT SUM(quantity) FROM cart WHERE username=? AND status='pending'", (username,))
    result = c.fetchone()[0]
    conn.close()
    return result or 0


# -------------------------------------------------
# 🔹 ตรวจสอบขนาดภาพ (เพื่อเรียงลำดับภาพใหญ่ก่อน)
# -------------------------------------------------
def get_image_size(path):
    if path and os.path.exists(path):
        try:
            img = Image.open(path)
            return img.size[0] * img.size[1]
        except Exception:
            return 0
    return 0


# -------------------------------------------------
# 🔹 ส่วนหัวของหน้า
# -------------------------------------------------
st.title("📚 ร้านขาย E-Book ออนไลน์")

# ✅ ส่วนบนแสดงปุ่มดูตะกร้า (พร้อมตัวนับสินค้า)
header_col1, header_col2 = st.columns([3, 1])

with header_col1:
    st.markdown("เลือกชมหนังสือและเพิ่มลงในตะกร้าได้เลย!")

with header_col2:
    if st.session_state.get("logged_in", False):
        username = st.session_state.get("username", "")
        cart_count = get_cart_count(username)
        cart_label = f"🛒 ดูตะกร้า ({cart_count})" if cart_count > 0 else "🛒 ดูตะกร้า"

        if st.button("👤 โปรไฟล์ของคุณ", use_container_width=True):
            st.switch_page("pages/4_Account.py")
        if st.button(cart_label, use_container_width=True):
            st.switch_page("pages/2_My_Cart.py")
        if st.button("📦 กระเป๋าฉัน", use_container_width=True):
            st.switch_page("pages/bag.py")
    else:
        st.info("🔒 กรุณาเข้าสู่ระบบก่อน")

st.markdown("---")


# -------------------------------------------------
# 🔍 ฟังก์ชันค้นหาหนังสือแบบเรียลไทม์
# -------------------------------------------------
search_term = st.text_input("🔍 ค้นหาหนังสือหรือชื่อผู้เขียน", placeholder="พิมพ์ชื่อหนังสือหรือชื่อผู้เขียน...")

books = get_books()

# ✅ กรองผลลัพธ์ตามคำค้นหา
if search_term:
    search_term_lower = search_term.lower()
    books = [
        book for book in books
        if search_term_lower in book[1].lower() or search_term_lower in book[2].lower()
    ]

# -------------------------------------------------
# 🔹 แสดงผลหนังสือ
# -------------------------------------------------
if not books:
    st.warning("❌ ไม่พบหนังสือตามคำค้นหานี้")
else:
    books = sorted(books, key=lambda x: get_image_size(x[4]), reverse=True)
    cols = st.columns(3)

    for index, book in enumerate(books):
        book_id, title, author, price, image_path, description = book
        col = cols[index % 3]

        with col:
            st.markdown(f"### 📖 {title}")
            st.caption(f"✍️ ผู้เขียน: {author}")
            st.markdown(f"💰 **ราคา:** {price:,.2f} บาท")

            # ✅ แสดงภาพ
            if image_path and os.path.exists(image_path):
                st.image(image_path, use_container_width=True)
            else:
                st.markdown(
                    """
                    <div style="border:2px dashed #bbb; border-radius:10px; padding:40px; 
                                text-align:center; color:#777; background-color:#fafafa;">
                        📁 ไม่พบรูปภาพของหนังสือเล่มนี้
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # ✅ ปุ่มแนวนอน
            col1, col2 = st.columns([1, 1])

            with col1:
                with st.expander("📘 ดูรายละเอียดเพิ่มเติม"):
                    st.write(description if description else "ไม่มีรายละเอียดเพิ่มเติม")

            with col2:
                if st.session_state.get("logged_in", False):
                    # ป้องกัน admin เพิ่มสินค้าลงตะกร้า
                    if st.session_state.get("role") != "admin":
                        if st.button("🛒 เพิ่มลงตะกร้า", key=f"add_{book_id}"):
                            username = st.session_state.get("username", "")
                            if not username:
                                st.warning("⚠️ ไม่พบชื่อผู้ใช้ กรุณาเข้าสู่ระบบใหม่")
                            else:
                                add_to_cart(username, book_id, title, price, image_path)
                                st.rerun()
                    else:
                        st.info("🚫 ผู้ดูแลระบบไม่สามารถเพิ่มสินค้าลงตะกร้าได้")
                else:
                    st.info("🔒 กรุณาเข้าสู่ระบบก่อนเพื่อเพิ่มหนังสือลงตะกร้า")

            st.markdown("<hr style='margin: 15px 0; border: 1px solid #eee;'>", unsafe_allow_html=True)
