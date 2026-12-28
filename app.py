import streamlit as st
import sqlite3
import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "lanang_jagad_food.db"
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="Lanang Jagad Food", page_icon="🍱", layout="wide")

DEFAULT_PRODUCTS = [
    ("Roti Cokelat", "Bakery & Pastry", 8000, "Roti lembut isi cokelat", 20),
    ("Donat Gula", "Donat", 7000, "Donat tabur gula", 20),
    ("Brownies", "Kue", 12000, "Brownies potong", 15),
    ("Risoles Mayo", "Gorengan & Snack", 8000, "Risoles mayo", 20),
    ("Nasi Ayam", "Makanan", 18000, "Nasi dengan lauk ayam", 15),
    ("Es Teh", "Minuman", 5000, "Minuman teh dingin", 30),
]

def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = connect()
    con.execute("""CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, category TEXT,
        price INTEGER, description TEXT, stock INTEGER, active INTEGER DEFAULT 1)""")
    con.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, buyer TEXT, unit TEXT,
        phone TEXT, delivery_date TEXT, delivery_slot TEXT, items TEXT,
        total INTEGER, payment_note TEXT, proof_name TEXT, status TEXT DEFAULT 'Menunggu verifikasi')""")
    count = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        con.executemany("INSERT INTO products(name,category,price,description,stock) VALUES(?,?,?,?,?)", DEFAULT_PRODUCTS)
    con.commit()
    con.close()

def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")

def next_workday(d):
    x = d + timedelta(days=1)
    while x.weekday() >= 5:
        x += timedelta(days=1)
    return x

def workdays_from(today, count=20):
    out, d = [], today
    while len(out) < count:
        d += timedelta(days=1)
        if d.weekday() < 5:
            out.append(d)
    return out

init_db()
if "cart" not in st.session_state:
    st.session_state.cart = {}

def get_products(active_only=True):
    con = connect()
    q = "SELECT * FROM products" + (" WHERE active=1" if active_only else "") + " ORDER BY category,name"
    rows = con.execute(q).fetchall()
    con.close()
    return rows

def save_upload(uploaded, filename):
    if uploaded is None:
        return ""
    path = UPLOAD_DIR / filename
    path.write_bytes(uploaded.getbuffer())
    return str(path)

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1150px;}
.brand {font-size: 2.2rem; font-weight: 800; letter-spacing: .5px;}
.tagline {color: #777; margin-top: -10px;}
div[data-testid="stMetric"] {background: #fff8ef; padding: 12px; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🍱 Lanang Jagad Food")
    st.caption("Pesan Hari Ini, Nikmati Esok Hari")
    page = st.radio("Menu", ["Beranda & Menu", "Keranjang & Checkout", "Pesanan Saya", "Admin"])
    st.divider()
    st.caption("Layanan uji coba untuk pemesanan internal Gedung E.")

if page == "Beranda & Menu":
    st.markdown('<div class="brand">🍱 LANANG JAGAD FOOD</div><div class="tagline">Food marketplace untuk karyawan Gedung E Badan Pangan Nasional</div>', unsafe_allow_html=True)
    st.info("Pilih produk, masukkan ke keranjang, lalu lakukan pembayaran QRIS. Pesanan diantar pada hari kerja berikutnya sesuai slot yang tersedia.")
    products = get_products()
    cats = ["Semua"] + sorted(set(p["category"] for p in products))
    category = st.selectbox("Kategori", cats)
    search = st.text_input("Cari makanan atau minuman", placeholder="Contoh: roti, nasi, donat...")
    filtered = [p for p in products if (category == "Semua" or p["category"] == category) and search.lower() in p["name"].lower()]
    if not filtered:
        st.warning("Produk tidak ditemukan.")
    cols = st.columns(3)
    for i, p in enumerate(filtered):
        with cols[i % 3]:
            with st.container(border=True):
                st.subheader(p["name"])
                st.caption(p["category"])
                st.write(p["description"] or "")
                st.markdown(f"### {rupiah(p['price'])}")
                st.caption(f"Stok tersedia: {p['stock']}")
                qty = st.number_input("Jumlah", min_value=1, max_value=max(1, int(p["stock"])), value=1, key=f"qty_{p['id']}", disabled=p["stock"] <= 0)
                if st.button("＋ Tambah ke keranjang", key=f"add_{p['id']}", disabled=p["stock"] <= 0, use_container_width=True):
                    st.session_state.cart[p["id"]] = st.session_state.cart.get(p["id"], 0) + int(qty)
                    st.success(f"{p['name']} ditambahkan.")
    st.caption("Catatan: foto produk dan katalog asli dapat ditambahkan melalui pengembangan admin berikutnya.")

elif page == "Keranjang & Checkout":
    st.title("🛒 Keranjang & Checkout")
    products = {p["id"]: p for p in get_products()}
    cart = st.session_state.cart
    if not cart:
        st.info("Keranjang masih kosong. Silakan pilih produk dari menu.")
    else:
        total = 0
        for pid in list(cart):
            p = products.get(pid)
            if not p:
                del cart[pid]
                continue
            c1, c2, c3, c4 = st.columns([3,1,2,1])
            c1.write(p["name"])
            new_qty = c2.number_input("Qty", min_value=0, max_value=max(0, int(p["stock"])), value=min(cart[pid], int(p["stock"])), key=f"cart_{pid}")
            cart[pid] = int(new_qty)
            line = p["price"] * cart[pid]
            c3.write(rupiah(line))
            if c4.button("Hapus", key=f"del_{pid}"):
                cart[pid] = 0
            total += line
        st.markdown(f"## Total: {rupiah(total)}")
        st.divider()
        st.subheader("Data pemesan")
        with st.form("checkout_form"):
            buyer = st.text_input("Nama karyawan *")
            unit = st.text_input("Unit kerja / bagian *")
            phone = st.text_input("Nomor HP (opsional)")
            dates = workdays_from(date.today())
            delivery = st.selectbox("Tanggal pengantaran", dates, format_func=lambda d: d.strftime("%A, %d-%m-%Y"))
            slot = st.selectbox("Jam pengantaran", ["09.00–10.00", "10.00–11.00", "11.00–12.00", "13.00–14.00"])
            st.markdown("**Pembayaran QRIS**")
            con = connect()
            setting = con.execute("SELECT value FROM settings WHERE key='qris_path'").fetchone() if con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='settings'").fetchone() else None
            con.close()
            qris_path = setting["value"] if setting else ""
            if qris_path and Path(qris_path).exists():
                st.image(qris_path, caption="Scan QRIS. Pastikan nominal pembayaran sesuai total.")
            else:
                st.warning("QRIS belum dipasang admin. Untuk uji coba, admin perlu mengunggah gambar QRIS di halaman Admin.")
            st.caption("Setelah membayar, unggah bukti pembayaran. Pesanan baru diproses setelah admin memverifikasi pembayaran.")
            proof = st.file_uploader("Bukti pembayaran (JPG/PNG/PDF)", type=["jpg","jpeg","png","pdf"])
            submitted = st.form_submit_button("Kirim Pesanan", type="primary", use_container_width=True)
        if submitted:
            if not buyer.strip() or not unit.strip():
                st.error("Nama karyawan dan unit kerja wajib diisi.")
            elif total <= 0:
                st.error("Keranjang kosong.")
            elif proof is None:
                st.error("Unggah bukti pembayaran terlebih dahulu.")
            else:
                proof_name = f"proof_{datetime.now().strftime('%Y%m%d%H%M%S')}_{proof.name.replace(' ','_')}"
                proof_path = save_upload(proof, proof_name)
                items = []
                for pid, qty in cart.items():
                    if qty > 0 and pid in products:
                        p = products[pid]
                        items.append({"id": pid, "name": p["name"], "qty": qty, "price": p["price"]})
                con = connect()
                con.execute("""CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)""")
                cur = con.execute("""INSERT INTO orders(created_at,buyer,unit,phone,delivery_date,delivery_slot,items,total,proof_name)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (datetime.now().isoformat(timespec="seconds"), buyer.strip(), unit.strip(), phone.strip(),
                     delivery.isoformat(), slot, json.dumps(items, ensure_ascii=False), total, proof_path))
                order_id = cur.lastrowid
                con.commit()
                con.close()
                st.session_state.cart = {}
                st.success(f"Pesanan #{order_id} berhasil dikirim dan menunggu verifikasi admin.")
                st.info("Simpan nomor pesanan Anda untuk mengecek status.")
                st.stop()

elif page == "Pesanan Saya":
    st.title("📦 Pesanan Saya")
    order_id = st.number_input("Masukkan nomor pesanan", min_value=1, step=1)
    if st.button("Cek Status"):
        con = connect()
        row = con.execute("SELECT * FROM orders WHERE id=?", (int(order_id),)).fetchone()
        con.close()
        if row:
            st.success(f"Status: {row['status']}")
            st.write(f"Nama: {row['buyer']} · Unit: {row['unit']}")
            st.write(f"Pengantaran: {row['delivery_date']} · {row['delivery_slot']}")
            st.write(f"Total: {rupiah(row['total'])}")
            for item in json.loads(row["items"]):
                st.write(f"- {item['name']} × {item['qty']}")
        else:
            st.error("Nomor pesanan tidak ditemukan.")

elif page == "Admin":
    st.title("🔐 Dashboard Admin")
    st.warning("Mode prototipe: ganti kata sandi admin sebelum aplikasi dipakai sungguhan.")
    password = st.text_input("Kata sandi admin", type="password")
    if password != st.secrets.get("ADMIN_PASSWORD", "ljf-admin-ganti"):
        st.info("Masukkan kata sandi admin untuk membuka dashboard. Kata sandi awal prototipe: ljf-admin-ganti")
    else:
        tabs = st.tabs(["Ringkasan & Pesanan", "Kelola Produk", "Pengaturan QRIS"])
        with tabs[0]:
            con = connect()
            orders = con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
            con.close()
            today = date.today().isoformat()
            today_total = sum(o["total"] for o in orders if o["created_at"][:10] == today and o["status"] == "Terverifikasi")
            a,b,c = st.columns(3)
            a.metric("Jumlah pesanan", len(orders))
            b.metric("Omzet terverifikasi hari ini", rupiah(today_total))
            c.metric("Menunggu verifikasi", sum(o["status"] == "Menunggu verifikasi" for o in orders))
            for o in orders:
                with st.expander(f"Pesanan #{o['id']} — {o['buyer']} — {o['delivery_date']} — {rupiah(o['total'])}"):
                    st.write(f"Unit: {o['unit']} | HP: {o['phone']}")
                    st.write(f"Slot: {o['delivery_slot']} | Status: {o['status']}")
                    for item in json.loads(o["items"]):
                        st.write(f"- {item['name']} × {item['qty']} @ {rupiah(item['price'])}")
                    if o["proof_name"] and Path(o["proof_name"]).exists() and Path(o["proof_name"]).suffix.lower() != ".pdf":
                        st.image(o["proof_name"], width=260)
                    elif o["proof_name"]:
                        st.write(f"Bukti pembayaran tersimpan: {Path(o['proof_name']).name}")
                    new_status = st.selectbox("Ubah status", ["Menunggu verifikasi","Terverifikasi","Sedang disiapkan","Dalam pengantaran","Selesai","Ditolak"], index=["Menunggu verifikasi","Terverifikasi","Sedang disiapkan","Dalam pengantaran","Selesai","Ditolak"].index(o["status"]) if o["status"] in ["Menunggu verifikasi","Terverifikasi","Sedang disiapkan","Dalam pengantaran","Selesai","Ditolak"] else 0, key=f"status_{o['id']}")
                    if st.button("Simpan status", key=f"save_{o['id']}"):
                        con = connect()
                        con.execute("UPDATE orders SET status=? WHERE id=?", (new_status, o["id"]))
                        con.commit()
                        con.close()
                        st.success("Status diperbarui. Muat ulang halaman untuk melihat perubahan.")
        with tabs[1]:
            st.subheader("Tambah produk")
            with st.form("add_product"):
                name = st.text_input("Nama produk")
                category = st.selectbox("Kategori", ["Bakery & Pastry","Roti","Kue","Donat","Makanan","Minuman","Gorengan & Snack","Lainnya"])
                price = st.number_input("Harga (Rp)", min_value=0, step=500)
                desc = st.text_input("Deskripsi")
                stock = st.number_input("Stok", min_value=0, step=1)
                active = st.checkbox("Aktif", value=True)
                add = st.form_submit_button("Tambah produk")
            if add:
                if not name.strip():
                    st.error("Nama produk wajib diisi.")
                else:
                    con = connect()
                    try:
                        con.execute("INSERT INTO products(name,category,price,description,stock,active) VALUES(?,?,?,?,?,?)",
                                    (name.strip(), category, int(price), desc, int(stock), int(active)))
                        con.commit()
                        st.success("Produk ditambahkan.")
                    except sqlite3.IntegrityError:
                        st.error("Nama produk sudah ada.")
                    con.close()
            st.subheader("Daftar produk")
            for p in get_products(active_only=False):
                with st.expander(f"{p['name']} — {rupiah(p['price'])}"):
                    with st.form(f"edit_{p['id']}"):
                        en = st.text_input("Nama", p["name"])
                        ec = st.text_input("Kategori", p["category"])
                        ep = st.number_input("Harga", min_value=0, value=int(p["price"]), step=500)
                        ed = st.text_input("Deskripsi", p["description"] or "")
                        es = st.number_input("Stok", min_value=0, value=int(p["stock"]), step=1)
                        ea = st.checkbox("Produk aktif", value=bool(p["active"]))
                        save = st.form_submit_button("Simpan perubahan")
                    if save:
                        con = connect()
                        con.execute("UPDATE products SET name=?,category=?,price=?,description=?,stock=?,active=? WHERE id=?",
                                    (en,ec,int(ep),ed,int(es),int(ea),p["id"]))
                        con.commit()
                        con.close()
                        st.success("Produk diperbarui.")
        with tabs[2]:
            st.subheader("Pasang QRIS usaha")
            st.caption("Unggah gambar QRIS merchant resmi milik usaha. Jangan gunakan QRIS pribadi tanpa persetujuan pemilik.")
            qris = st.file_uploader("Gambar QRIS", type=["png","jpg","jpeg"], key="qris_upload")
            if st.button("Simpan QRIS"):
                if qris is None:
                    st.error("Pilih gambar QRIS terlebih dahulu.")
                else:
                    qpath = save_upload(qris, "qris_merchant.png")
                    con = connect()
                    con.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
                    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('qris_path',?)", (qpath,))
                    con.commit()
                    con.close()
                    st.success("QRIS tersimpan.")
            con = connect()
            con.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
            row = con.execute("SELECT value FROM settings WHERE key='qris_path'").fetchone()
            con.close()
            if row and Path(row["value"]).exists():
                st.image(row["value"], width=260)

st.divider()
st.caption("LANANG JAGAD FOOD • Prototipe aplikasi pemesanan internal. Belum terhubung ke payment gateway QRIS otomatis.")
