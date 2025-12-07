import streamlit as st
import sqlite3
import os
from PIL import Image

DB_PATH = "data/ebooks.db"
BOOKS_FOLDER = "data/books"
IMAGES_FOLDER = "data/images"

os.makedirs(BOOKS_FOLDER, exist_ok=True)
os.makedirs(IMAGES_FOLDER, exist_ok=True)

st.set_page_config(page_title="Admin Manage", layout="wide")

# -------------------------------------------------
# 🔐 ตรวจสอบการเข้าสู่ระบบและสิทธิ์
# -------------------------------------------------
if "username" not in st.session_state or "role" not in st.session_state:
    st.warning("🔒 กรุณาเข้าสู่ระบบก่อนเพื่อจัดการคลังหนังสือ")
    st.stop()

if st.session_state["role"] != "admin":
    st.error("🚫 เฉพาะผู้ดูแลระบบเท่านั้นที่เข้าถึงหน้านี้ได้")
    st.stop()

# -------------------------------------------------
# ส่วนหัว พร้อมปุ่มไปหน้า Orders และปุ่มกลับ
# -------------------------------------------------
header_col1, header_col2 = st.columns([3, 1])
with header_col1:
    st.title("📚 จัดการคลังหนังสือ (Admin Only)")
with header_col2:
    if st.button("🧾 คำสั่งซื้อ ", use_container_width=True):
        st.switch_page("pages/Admin_Orders.py")
    if st.button("🔙 ย้อนกลับหน้าร้าน", use_container_width=True):
        st.switch_page("pages/1_Home.py")

# -------------------------------------------------
# ฟังก์ชันเชื่อมฐานข้อมูล
# -------------------------------------------------
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            author TEXT,
            price REAL,
            image_path TEXT,
            description TEXT,
            file_path TEXT
        )
    """)
    conn.commit()
    return conn

# -------------------------------------------------
# ส่วนเพิ่มหนังสือ
# -------------------------------------------------
st.subheader("➕ เพิ่มหนังสือใหม่")
with st.form("add_book_form", clear_on_submit=True):
    title = st.text_input("ชื่อหนังสือ")
    author = st.text_input("ผู้เขียน")
    price = st.number_input("ราคา (บาท)", min_value=0.0, step=1.0)
    description = st.text_area("รายละเอียดหนังสือ")

    uploaded_image = st.file_uploader("📸 อัปโหลดปกหนังสือ", type=["jpg", "jpeg", "png"])
    uploaded_file = st.file_uploader("📘 อัปโหลดไฟล์หนังสือ", type=None)

    submitted = st.form_submit_button("💾 บันทึกข้อมูล")

    if submitted:
        if not title or not author:
            st.warning("⚠️ กรุณากรอกชื่อหนังสือและชื่อผู้เขียน")
        else:
            conn = get_connection()
            c = conn.cursor()

            img_path = None
            file_path = None

            if uploaded_image:
                img_path = os.path.join(IMAGES_FOLDER, uploaded_image.name)
                with open(img_path, "wb") as f:
                    f.write(uploaded_image.read())

            if uploaded_file:
                file_path = os.path.join(BOOKS_FOLDER, uploaded_file.name)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.read())

            c.execute("""
                INSERT INTO books (title, author, price, image_path, description, file_path)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (title, author, price, img_path, description, file_path))
            conn.commit()
            conn.close()
            st.success("✅ เพิ่มหนังสือใหม่เรียบร้อยแล้ว!")
            st.rerun()

# -------------------------------------------------
# แสดงรายการหนังสือทั้งหมด
# -------------------------------------------------
st.subheader("📚 รายการหนังสือทั้งหมด")

conn = get_connection()
c = conn.cursor()
c.execute("SELECT id, title, author, price, image_path, description, file_path FROM books")
books = c.fetchall()
conn.close()

if not books:
    st.info("ยังไม่มีหนังสือในระบบ")
else:
    for book in books:
        book_id, title, author, price, image_path, description, file_path = book

        with st.container():
            cols = st.columns([1, 2])
            with cols[0]:
                if image_path and os.path.exists(image_path):
                    st.image(Image.open(image_path), width=120)
                else:
                    st.image("https://via.placeholder.com/120x160?text=No+Cover")

            with cols[1]:
                st.markdown(f"### {title}")
                st.markdown(f"✍️ ผู้เขียน: **{author}**")
                st.markdown(f"💰 ราคา: **{price:.2f} บาท**")
                st.markdown(f"📝 รายละเอียด: {description or '-'}")

                st.write("")
                btn_col1, btn_col2, btn_col3 = st.columns(3)

                # 📖 เปิดดูหนังสือ
                with btn_col1:
                    if file_path and os.path.exists(file_path):
                        with open(file_path, "rb") as f:
                            st.download_button(
                                "📖 เปิดดูหนังสือ",
                                f,
                                file_name=os.path.basename(file_path),
                                use_container_width=True
                            )
                    else:
                        st.button("❌ ไม่มีไฟล์หนังสือ", disabled=True, use_container_width=True)

                # ✏️ แก้ไข
                with btn_col2:
                    if st.button("✏️ แก้ไข", key=f"edit_{book_id}", use_container_width=True):
                        st.session_state["edit_book_id"] = book_id
                        st.session_state["edit_mode"] = True
                        st.rerun()

                # 🗑️ ลบ
                with btn_col3:
                    if st.button("🗑️ ลบ", key=f"delete_{book_id}", use_container_width=True):
                        conn = get_connection()
                        c = conn.cursor()
                        c.execute("DELETE FROM books WHERE id=?", (book_id,))
                        conn.commit()
                        conn.close()
                        st.warning(f"🗑️ ลบหนังสือ '{title}' แล้ว")
                        st.rerun()

# -------------------------------------------------
# ส่วนแก้ไขหนังสือ
# -------------------------------------------------
if st.session_state.get("edit_mode"):
    edit_id = st.session_state.get("edit_book_id")
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT title, author, price, description FROM books WHERE id=?", (edit_id,))
    data = c.fetchone()
    conn.close()

    if data:
        st.markdown("---")
        st.subheader("✏️ แก้ไขข้อมูลหนังสือ")

        new_title = st.text_input("ชื่อหนังสือ", data[0])
        new_author = st.text_input("ผู้เขียน", data[1])
        new_price = st.number_input("ราคา (บาท)", value=data[2], step=1.0)
        new_description = st.text_area("รายละเอียดหนังสือ", data[3])

        col_save, col_cancel = st.columns([1, 1])
        with col_save:
            if st.button("💾 บันทึกการแก้ไข", use_container_width=True):
                conn = get_connection()
                c = conn.cursor()
                c.execute("""
                    UPDATE books
                    SET title=?, author=?, price=?, description=?
                    WHERE id=?
                """, (new_title, new_author, new_price, new_description, edit_id))
                conn.commit()
                conn.close()
                st.success("✅ แก้ไขข้อมูลสำเร็จแล้ว!")
                st.session_state["edit_mode"] = False
                st.rerun()

        with col_cancel:
            if st.button("❌ ยกเลิก", use_container_width=True):
                st.session_state["edit_mode"] = False
                st.rerun()

# -------------------------------------------------------------
# 🧾 ส่วนเพิ่ม QR Code สำหรับชำระเงิน (หลังยืนยันคำสั่งซื้อ)
# -------------------------------------------------------------
st.markdown("---")
st.subheader("💳 จัดการ QR Code สำหรับชำระเงิน")

# ที่เก็บ QR Code
QR_FOLDER = "data/qrcode"
os.makedirs(QR_FOLDER, exist_ok=True)
QR_FILE_PATH = os.path.join(QR_FOLDER, "payment_qr.png")

# ตรวจสอบว่ามี QR อยู่แล้วหรือไม่
if os.path.exists(QR_FILE_PATH):
    st.image(QR_FILE_PATH, caption="QR Code สำหรับชำระเงิน", width=200)
else:
    st.info("ยังไม่มี QR Code สำหรับชำระเงินในระบบ")

# ฟอร์มอัปโหลด QR ใหม่
with st.form("upload_qr_form"):
    uploaded_qr = st.file_uploader("📤 อัปโหลด QR Code ใหม่ (PNG / JPG)", type=["png", "jpg", "jpeg"])
    submitted_qr = st.form_submit_button("💾 บันทึก QR Code")

    if submitted_qr:
        if uploaded_qr:
            with open(QR_FILE_PATH, "wb") as f:
                f.write(uploaded_qr.read())
            st.success("✅ อัปโหลด QR Code สำเร็จแล้ว!")
            st.image(QR_FILE_PATH, caption="QR Code ล่าสุด", width=200)
        else:
            st.warning("⚠️ กรุณาเลือกไฟล์ก่อนอัปโหลด")

# ปุ่มลบ QR Code เดิม
if os.path.exists(QR_FILE_PATH):
    if st.button("🗑️ ลบ QR Code ปัจจุบัน"):
        os.remove(QR_FILE_PATH)
        st.warning("QR Code ถูกลบเรียบร้อยแล้ว")
        st.rerun()
