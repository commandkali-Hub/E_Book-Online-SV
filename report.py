# report.py — ดึงข้อมูลจาก report_sales.db แสดงรายวัน/เดือน/ปี
import streamlit as st
import sqlite3
import pandas as pd
import os
from datetime import date

# --------------------------------------------------------
st.set_page_config(page_title="📈 Sales Report", layout="wide")
st.title("📈 Sales Report Dashboard")

# ตรวจสอบสิทธิ์ admin
if "role" not in st.session_state or st.session_state["role"] != "admin":
    st.error("🚫 Admin access only")
    st.stop()

# Paths
DB_REPORT = "data/report_sales.db"
os.makedirs("data", exist_ok=True)

# --------------------------------------------------------
# สร้างตาราง report_summary ถ้ายังไม่มี
def ensure_report_db():
    conn = sqlite3.connect(DB_REPORT)
    c = conn.cursor()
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
    conn.commit()
    conn.close()

ensure_report_db()

# --------------------------------------------------------
# โหลดข้อมูลจาก report_sales.db
def load_report_data():
    conn = sqlite3.connect(DB_REPORT)
    df = pd.read_sql_query("SELECT * FROM report_summary", conn)
    conn.close()

    if df.empty:
        return pd.DataFrame()

    df["report_date"] = pd.to_datetime(df["report_date"]).dt.date
    df["year"] = df["report_date"].apply(lambda x: x.year)
    df["month"] = df["report_date"].apply(lambda x: x.month)
    df["day"] = df["report_date"]
    return df

# --------------------------------------------------------
# สรุปยอดขายแบบตาราง (รายวัน)
def summarize_sales(df, group_field, label):
    grouped = df.groupby(group_field).agg(
        Total_Sales=("total_sales", "sum"),
        Total_Orders=("total_orders", "sum"),
        Total_Items=("total_items", "sum"),
        Avg_Order_Value=("avg_order", "mean")
    ).reset_index()

    st.subheader(f"📊 รายงานสรุปราย{label}")
    st.dataframe(grouped.style.format({
        "Total_Sales": "{:,.2f}",
        "Avg_Order_Value": "{:,.2f}"
    }))
    return grouped

# --------------------------------------------------------
# หน้าเว็บหลัก
df = load_report_data()

if df.empty:
    st.warning("⚠️ ยังไม่มีข้อมูลยอดขายใน report_sales.db")
    st.stop()

report_type = st.radio(
    "📆 เลือกรูปแบบรายงาน",
    ["รายวัน", "รายเดือน", "รายปี"],
    horizontal=True
)

# ---------------- รายวัน ----------------
if report_type == "รายวัน":
    selected_date = st.date_input("📅 เลือกวัน", date.today())
    filtered_df = df[df["report_date"] == selected_date]

    if filtered_df.empty:
        st.info("ไม่มีข้อมูลในวันที่เลือก")
    else:
        st.success(f"📅 ยอดขายวันที่ {selected_date.strftime('%d/%m/%Y')}")
        summarize_sales(filtered_df, "report_date", "วัน")

# ---------------- รายเดือน ----------------
elif report_type == "รายเดือน":

    selected_year = st.selectbox("📆 เลือกปี", sorted(df["year"].unique(), reverse=True))
    selected_month = st.selectbox("🗓️ เลือกเดือน", range(1, 13))

    filtered_df = df[(df["year"] == selected_year) & (df["month"] == selected_month)]

    if filtered_df.empty:
        st.info("ไม่มีข้อมูลในเดือนที่เลือก")
    else:
        thai_months = ["ม.ค.","ก.พ.","มี.ค.","เม.ย.","พ.ค.","มิ.ย.","ก.ค.",
                       "ส.ค.","ก.ย.","ต.ค.","พ.ย.","ธ.ค."]
        month_name = thai_months[selected_month - 1]

        st.success(f"📆 ยอดขายรวมของเดือน {month_name} ปี {selected_year}")

        # ===== สรุปยอดรวมรายเดือน (เหมือนรายปี) =====
        total_sales = filtered_df["total_sales"].sum()
        total_orders = filtered_df["total_orders"].sum()
        total_items = filtered_df["total_items"].sum()
        avg_order = filtered_df["avg_order"].mean()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💰 ยอดขายรวม (บาท)", f"{total_sales:,.2f}")
        col2.metric("🧾 จำนวนคำสั่งซื้อ", f"{total_orders:,}")
        col3.metric("📦 จำนวนสินค้าทั้งหมด", f"{total_items:,}")
        col4.metric("💵 ยอดเฉลี่ยต่อออเดอร์", f"{avg_order:,.2f}")

        st.markdown("---")

        # ===== ตารางรายวันของเดือนนั้น (คงไว้ตามที่ขอ) =====
        st.info(f"📅 รายงานรายวันของเดือน {month_name}")
        summarize_sales(filtered_df, "report_date", f"วันในเดือน {month_name}")

# ---------------- รายปี ----------------
elif report_type == "รายปี":
    selected_year = st.selectbox("📅 เลือกปี", sorted(df["year"].unique(), reverse=True))
    filtered_df = df[df["year"] == selected_year]

    if filtered_df.empty:
        st.info("ไม่มีข้อมูลในปีที่เลือก")
    else:
        st.success(f"📆 ยอดขายรวมทั้งหมดของปี {selected_year}")

        total_sales = filtered_df["total_sales"].sum()
        total_orders = filtered_df["total_orders"].sum()
        total_items = filtered_df["total_items"].sum()
        avg_order = filtered_df["avg_order"].mean()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💰 ยอดขายรวม (บาท)", f"{total_sales:,.2f}")
        col2.metric("🧾 จำนวนคำสั่งซื้อ", f"{total_orders:,}")
        col3.metric("📦 จำนวนสินค้าทั้งหมด", f"{total_items:,}")
        col4.metric("💵 ยอดเฉลี่ยต่อออเดอร์", f"{avg_order:,.2f}")
