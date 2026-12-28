import streamlit as st
import sqlite3
from datetime import datetime
import pandas as pd

st.set_page_config(page_title="LANANG JAGAD ONE", page_icon="🌐", layout="wide")

DB = "lanang_jagad_one.db"

def connect():
    return sqlite3.connect(DB, check_same_thread=False)

def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                listing_type TEXT NOT NULL,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                quantity TEXT,
                location TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                whatsapp TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Menunggu pemeriksaan'
            )
        """)
        conn.commit()

def get_listings(listing_type=None, category=None, search=""):
    query = "SELECT id, created_at, listing_type, category, title, description, quantity, location, contact_name, whatsapp, status FROM listings WHERE status != 'Ditolak'"
    params = []
    if listing_type and listing_type != "Semua":
        query += " AND listing_type = ?"
        params.append(listing_type)
    if category and category != "Semua":
        query += " AND category = ?"
        params.append(category)
    if search.strip():
        query += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        term = f"%{search.strip()}%"
        params.extend([term, term, term])
    query += " ORDER BY id DESC"
    with connect() as conn:
        return pd.read_sql_query(query, conn, params=params)

init_db()

st.markdown("""
<style>
.main {background-color: #f7f7f8;}
.hero {padding: 24px; border-radius: 16px; background: linear-gradient(115deg,#171717,#383027); color: white;}
.hero h1 {color: #d8b56d; margin-bottom: 4px;}
.small-muted {color: #cfcfcf;}
.card {padding: 15px; border: 1px solid #e5e5e5; border-radius: 12px; background: white; margin-bottom: 10px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<h1>LANANG JAGAD ONE</h1>
<h3>Satu Platform, Banyak Peluang.</h3>
<p class="small-muted">Menghubungkan kebutuhan dan penawaran di Kemayoran, Jakarta Pusat.</p>
</div>
""", unsafe_allow_html=True)

menu = st.sidebar.radio("MENU", ["Beranda", "Saya Membutuhkan", "Saya Menyediakan", "Cari Peluang", "Admin"])
st.sidebar.caption("Pilot project • Kemayoran")

if menu == "Beranda":
    st.subheader("Selamat datang di LANANG JAGAD ONE")
    st.write("Temukan barang, jasa, pemasok, dan peluang kerja sama di sekitar Kemayoran.")
    a, b = st.columns(2)
    with a:
        if st.button("SAYA MEMBUTUHKAN", use_container_width=True):
            st.session_state["go_to"] = "Saya Membutuhkan"
            st.info("Pilih menu 'Saya Membutuhkan' pada sidebar untuk mengisi kebutuhan.")
    with b:
        if st.button("SAYA MENYEDIAKAN", use_container_width=True):
            st.info("Pilih menu 'Saya Menyediakan' pada sidebar untuk memasang penawaran.")
    df = get_listings()
    c1, c2, c3 = st.columns(3)
    c1.metric("Informasi terdaftar", len(df))
    c2.metric("Kebutuhan", int((df["listing_type"] == "Kebutuhan").sum()) if not df.empty else 0)
    c3.metric("Penawaran", int((df["listing_type"] == "Penawaran").sum()) if not df.empty else 0)
    st.info("V1 adalah prototipe uji coba. Informasi baru perlu diperiksa admin sebelum dianggap terverifikasi.")

elif menu in ["Saya Membutuhkan", "Saya Menyediakan"]:
    listing_type = "Kebutuhan" if menu == "Saya Membutuhkan" else "Penawaran"
    st.subheader("Pasang " + listing_type)
    with st.form("listing_form", clear_on_submit=True):
        category = st.selectbox("Kategori", ["Barang", "Jasa", "Peluang usaha", "Lainnya"])
        title = st.text_input("Apa yang " + ("Anda butuhkan?" if listing_type == "Kebutuhan" else "Anda tawarkan?"))
        description = st.text_area("Keterangan tambahan")
        quantity = st.text_input("Jumlah / kapasitas (opsional)")
        location = st.selectbox("Lokasi", ["Kemayoran", "Harapan Mulya", "Cempaka Baru", "Sumur Batu", "Utan Panjang", "Kebon Kosong", "Serdang", "Gunung Sahari Selatan", "Lainnya"])
        contact_name = st.text_input("Nama")
        whatsapp = st.text_input("Nomor WhatsApp")
        consent = st.checkbox("Saya menyatakan informasi ini benar dan bersedia dihubungi terkait listing ini.")
        submitted = st.form_submit_button("Kirim untuk diperiksa", use_container_width=True)
        if submitted:
            if not all([title.strip(), location, contact_name.strip(), whatsapp.strip(), consent]):
                st.error("Lengkapi judul, lokasi, nama, WhatsApp, dan persetujuan.")
            else:
                with connect() as conn:
                    conn.execute(
                        """INSERT INTO listings (created_at, listing_type, category, title, description, quantity, location, contact_name, whatsapp)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (datetime.now().strftime("%Y-%m-%d %H:%M"), listing_type, category, title.strip(), description.strip(), quantity.strip(), location, contact_name.strip(), whatsapp.strip())
                    )
                    conn.commit()
                st.success("Informasi terkirim dan menunggu pemeriksaan admin.")

elif menu == "Cari Peluang":
    st.subheader("Cari kebutuhan dan penawaran")
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        typ = st.selectbox("Jenis", ["Semua", "Kebutuhan", "Penawaran"])
    with col2:
        cat = st.selectbox("Kategori", ["Semua", "Barang", "Jasa", "Peluang usaha", "Lainnya"])
    with col3:
        search = st.text_input("Cari kata kunci atau lokasi")
    df = get_listings(typ, cat, search)
    if df.empty:
        st.info("Belum ada informasi yang cocok.")
    else:
        for _, row in df.iterrows():
            with st.container(border=True):
                st.markdown(f"**{row['title']}**")
                st.caption(f"{row['listing_type']} • {row['category']} • {row['location']}")
                if row["description"]:
                    st.write(row["description"])
                if row["quantity"]:
                    st.write("Jumlah/kapasitas:", row["quantity"])
                st.write("Kontak:", row["contact_name"], "•", row["whatsapp"])
                st.caption("Status: " + row["status"])

elif menu == "Admin":
    st.subheader("Dashboard administrator")
    st.warning("Menu demo tanpa login. Jangan publikasikan prototipe ini dengan data pribadi sungguhan sebelum fitur keamanan dan login admin ditambahkan.")
    with connect() as conn:
        df = pd.read_sql_query("SELECT * FROM listings ORDER BY id DESC", conn)
    if df.empty:
        st.info("Belum ada data masuk.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        pending = df[df["status"] == "Menunggu pemeriksaan"]
        if not pending.empty:
            chosen = st.selectbox("Pilih ID untuk diperiksa", pending["id"].tolist())
            action = st.radio("Keputusan", ["Disetujui", "Ditolak"], horizontal=True)
            if st.button("Simpan keputusan"):
                with connect() as conn:
                    conn.execute("UPDATE listings SET status=? WHERE id=?", (action, int(chosen)))
                    conn.commit()
                st.success("Status diperbarui. Muat ulang halaman untuk melihat perubahan.")
        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("Unduh data CSV", csv, "lanang_jagad_one_data.csv", "text/csv")

st.divider()
st.caption("LANANG JAGAD ONE • Prototipe V1 • Uji coba terbatas Kemayoran")
