import streamlit as st
import sqlite3
import os
from PIL import Image, ImageOps, ImageDraw

# ------------------ เชื่อมต่อฐานข้อมูล ------------------
def get_connection():
    conn = sqlite3.connect("data/ebooks.db")
    return conn

# ------------------ ส่วนหัวหน้า ------------------
st.title("👤 โปรไฟล์ของคุณ")

if st.button("🔙 ย้อนกลับหน้าร้าน", use_container_width=True):
        st.switch_page("pages/1_Home.py")

# ------------------ ตรวจสอบการล็อกอิน ------------------
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.warning("🔒 กรุณาเข้าสู่ระบบก่อนเพื่อดูโปรไฟล์ของคุณ")
    st.stop()

username = st.session_state.get("username", None)
if not username:
    st.warning("⚠️ ไม่พบชื่อผู้ใช้ในระบบ")
    st.stop()

# ------------------ ดึงข้อมูลจากฐานข้อมูล ------------------
conn = get_connection()
c = conn.cursor()

# ตรวจสอบว่ามีคอลัมน์ profile_image หรือไม่
try:
    c.execute("SELECT profile_image FROM users LIMIT 1")
except sqlite3.OperationalError:
    c.execute("ALTER TABLE users ADD COLUMN profile_image TEXT")
    conn.commit()

# ดึงข้อมูลผู้ใช้
c.execute("""
    SELECT fullname, gender, age, phone, email, role, profile_image
    FROM users WHERE username=?
""", (username,))
user = c.fetchone()

if not user:
    st.error("❌ ไม่พบข้อมูลผู้ใช้ในฐานข้อมูล")
    st.stop()

fullname_db, gender_db, age_db, phone_db, email_db, role_db, profile_image = user

# ------------------ ส่วนแสดงโปรไฟล์ ------------------
st.subheader(f"บัญชีของคุณ: {fullname_db} ({username})")
st.caption(f"สถานะ: {'🛠️ ผู้ดูแลระบบ' if role_db == 'admin' else '📚 ผู้ใช้งานทั่วไป'}")

col1, col2 = st.columns([1, 2])

# ------------------ รูปโปรไฟล์ ------------------
with col1:
    st.markdown("### 📸 รูปโปรไฟล์")

    profile_path = profile_image if profile_image and os.path.exists(profile_image) else None

    if profile_path:
        try:
            img = Image.open(profile_path).convert("RGBA")
            size = (200, 200)
            mask = Image.new("L", size, 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0) + size, fill=255)
            img = ImageOps.fit(img, size, centering=(0.5, 0.5))
            img.putalpha(mask)
            st.image(img, width=180, caption="รูปโปรไฟล์ของคุณ")
        except Exception as e:
            st.warning(f"⚠️ แสดงรูปไม่ได้: {e}")
    else:
        st.info("ยังไม่มีรูปโปรไฟล์")

    uploaded_file = st.file_uploader("📷 อัปโหลดรูปใหม่", type=["jpg", "jpeg", "png"])
    if uploaded_file:
        save_dir = "images"
        os.makedirs(save_dir, exist_ok=True)
        save_path = os.path.join(save_dir, f"profile_{username}.png")
        with open(save_path, "wb") as f:
            f.write(uploaded_file.read())
        c.execute("UPDATE users SET profile_image=? WHERE username=?", (save_path, username))
        conn.commit()
        st.success("✅ บันทึกรูปโปรไฟล์เรียบร้อยแล้ว! กรุณารีเฟรชหน้าเพื่อดูผลลัพธ์")

# ------------------ ข้อมูลส่วนตัว ------------------
with col2:
    st.markdown("### ✏️ แก้ไขข้อมูลส่วนตัว")

    new_fullname = st.text_input("ชื่อ-นามสกุล", fullname_db)
    gender_options = ["", "ชาย", "หญิง", "อื่น ๆ"]

    # ✅ ป้องกัน Error "ValueError: not in list"
    gender_index = gender_options.index(gender_db) if gender_db in gender_options else 0

    new_gender = st.selectbox("เพศ", gender_options, index=gender_index)
    new_age = st.number_input("อายุ", min_value=1, max_value=120, value=age_db or 18)
    new_phone = st.text_input("เบอร์โทรศัพท์", phone_db or "")
    new_email = st.text_input("อีเมล", email_db or "")

    st.markdown("---")
    if st.button("💾 บันทึกการเปลี่ยนแปลง", use_container_width=True):
        c.execute("""
            UPDATE users
            SET fullname=?, gender=?, age=?, phone=?, email=?
            WHERE username=?
        """, (new_fullname, new_gender, new_age, new_phone, new_email, username))
        conn.commit()
        st.success("✅ อัปเดตข้อมูลเรียบร้อยแล้ว!")

# ------------------ ปุ่มออกจากระบบ ------------------
st.markdown("---")
if st.button("🚪 ออกจากระบบ", use_container_width=True):
    st.session_state.clear()
    st.rerun()

conn.close()
