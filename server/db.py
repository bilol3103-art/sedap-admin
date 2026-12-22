"""SQLite database initialization, schema, and realistic Uzbek demo seed."""

from datetime import timedelta
from pathlib import Path
import sqlite3

from server.shared.security import hash_password, utc_iso, utc_now

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'staff')),
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    color TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS foods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    price INTEGER NOT NULL CHECK (price > 0),
    image_key TEXT NOT NULL DEFAULT 'plov',
    is_available INTEGER NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1)),
    rating REAL NOT NULL DEFAULT 4.8 CHECK (rating >= 0 AND rating <= 5),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (category_id) REFERENCES categories (id)
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_code TEXT NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL,
    created_by INTEGER NOT NULL,
    order_type TEXT NOT NULL CHECK (order_type IN ('delivery', 'dine_in', 'takeaway')),
    status TEXT NOT NULL CHECK (status IN ('pending', 'preparing', 'delivered', 'cancelled')),
    total_amount INTEGER NOT NULL CHECK (total_amount >= 0),
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (id),
    FOREIGN KEY (created_by) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    food_id INTEGER NOT NULL,
    food_name_snapshot TEXT NOT NULL,
    unit_price INTEGER NOT NULL CHECK (unit_price > 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    line_total INTEGER NOT NULL CHECK (line_total > 0),
    FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
    FOREIGN KEY (food_id) REFERENCES foods (id)
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    food_id INTEGER,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'published' CHECK (status IN ('published', 'hidden')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (id),
    FOREIGN KEY (food_id) REFERENCES foods (id)
);

CREATE TABLE IF NOT EXISTS wallet_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK (type IN ('income', 'refund', 'expense')),
    amount INTEGER NOT NULL CHECK (amount > 0),
    reference_order_id INTEGER UNIQUE,
    description TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (reference_order_id) REFERENCES orders (id),
    FOREIGN KEY (created_by) REFERENCES users (id)
);

CREATE INDEX IF NOT EXISTS idx_orders_status ON orders (status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders (created_at);
CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items (order_id);
CREATE INDEX IF NOT EXISTS idx_reviews_status ON reviews (status);
CREATE INDEX IF NOT EXISTS idx_wallet_created_at ON wallet_transactions (created_at);
"""


def connect_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path, seed_demo: bool = True) -> None:
    conn = connect_db(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0 and seed_demo:
            _seed_data(conn)
        conn.commit()
    finally:
        conn.close()


def _seed_data(conn: sqlite3.Connection) -> None:
    now = utc_now()
    created_base = utc_iso(now - timedelta(days=35))

    # 1. Users
    conn.execute(
        "INSERT INTO users (email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
        ("admin@sedap.uz", "Dilshod Karimov", "admin", hash_password("Admin123!"), created_base),
    )
    conn.execute(
        "INSERT INTO users (email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
        ("staff@sedap.uz", "Madina Aliyeva", "staff", hash_password("Staff123!"), created_base),
    )
    admin_id = conn.execute("SELECT id FROM users WHERE email = ?", ("admin@sedap.uz",)).fetchone()[0]
    staff_id = conn.execute("SELECT id FROM users WHERE email = ?", ("staff@sedap.uz",)).fetchone()[0]

    # 2. Categories
    categories = [
        ("Milliy taomlar", "milliy", "#00B074"),
        ("Fast Food", "fast-food", "#FF5B5B"),
        ("Salatlar", "salatlar", "#2D9CDB"),
        ("Sho‘rvalar", "shorvalar", "#F7C604"),
        ("Ichimliklar", "ichimliklar", "#7E57C2"),
        ("Shirinliklar", "shirinliklar", "#FF9F43"),
    ]
    conn.executemany(
        "INSERT INTO categories (name, slug, color) VALUES (?, ?, ?)",
        categories,
    )
    cat_map = {
        row["slug"]: row["id"]
        for row in conn.execute("SELECT id, slug FROM categories").fetchall()
    }

    # 3. Foods
    foods = [
        (cat_map["milliy"], "Toshkentcha Oshi", "Qo‘y go‘shti, sarimsoq, no‘xat va mayiz bilan tayyorlangan klassik osh", 48000, "plov", 1, 4.9),
        (cat_map["milliy"], "Uyg‘urcha Lag‘mon", "Qo‘lda cho‘zilgan xamir, yangi sabzavotlar va mol go‘shti sousi bilan", 42000, "lagman", 1, 4.8),
        (cat_map["milliy"], "Qo‘y go‘shti Shashlik", "Ko‘mirda pishirilgan yumshoq qiyma va bo‘lak shashlik, piyoz bilan", 32000, "skewer", 1, 4.9),
        (cat_map["milliy"], "Tandir Somsa", "Qarsildoq qatlama xamir ichida maydalangan go‘sht va piyoz", 16000, "somsa", 1, 4.7),
        (cat_map["fast-food"], "Sedap Signature Burger", "Shirali mol go‘shti kotleti, cheddar pishloq va maxsus sous", 45000, "burger", 1, 4.8),
        (cat_map["fast-food"], "Pepperoni Pizza (33 sm)", "Yupqa italyan xamiri, mozzarella va achchiq pepperoni kolbasa", 78000, "pizza", 1, 4.9),
        (cat_map["salatlar"], "Sezar Tovuq Salati", "Grilda pishgan tovuq filesi, aysberg, parmezan va qotirilgan non", 38000, "salad", 1, 4.6),
        (cat_map["shorvalar"], "Mastava Sho‘rva", "Guruch, go‘sht va sabzavotlardan qaynatilgan issiq milliy sho‘rva", 30000, "soup", 1, 4.7),
        (cat_map["ichimliklar"], "Yalpizli Limonad (1L)", "Yangi siqilgan limon, yalpiz barglari va muzdek gazlangan suv", 28000, "drink", 1, 4.8),
        (cat_map["ichimliklar"], "Ko‘k Choy Limon bilan", "Choynakda damlangan xushbo‘y ko‘k choy", 14000, "tea", 1, 4.9),
        (cat_map["shirinliklar"], "Klassik Tiramisu", "Maskarpone kremi, espresso va kakao kukunli italyan deserti", 34000, "cake", 1, 4.8),
        (cat_map["shirinliklar"], "Qulupnayli Chizkeyk", "Yumshoq tvorogli pishloqli krem va yangi qulupnay sousi", 36000, "cheesecake", 0, 4.5),
    ]
    for cat_id, name, desc, price, img_key, avail, rating in foods:
        conn.execute(
            """
            INSERT INTO foods (category_id, name, description, price, image_key, is_available, rating, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cat_id, name, desc, price, img_key, avail, rating, created_base, created_base),
        )
    food_rows = conn.execute("SELECT id, name, price FROM foods ORDER BY id").fetchall()

    # 4. Customers
    customers = [
        ("Azizbek Rahimov", "+998 90 123 45 01", "azizbek@mail.uz", "Chilonzor tumani, 9-kvartal, 14-uy", "Doimiy mijoz, achchiq sousni yoqtiradi"),
        ("Nilufar Toshmatova", "+998 91 234 56 02", "nilufar.t@gmail.com", "Yunusobod tumani, 11-mavze", "Kechki buyurtmalarni afzal ko‘radi"),
        ("Sardor Mirzayev", "+998 93 345 67 03", "sardor.m@mail.uz", "Mirzo Ulug‘bek, Buyuk Ipak Yo‘li 45", "Ofis tushligi uchun ko‘p buyurtma beradi"),
        ("Malika Qodirova", "+998 94 456 78 04", "malika@mail.uz", "Yakkasaroy tumani, Shota Rustaveli 22", ""),
        ("Javohir Usmonov", "+998 97 567 89 05", "javohir.u@gmail.com", "Shayxontohur tumani, Labzak 8", "Naqd to‘lovni afzal ko‘radi"),
        ("Shahnoza Ismoilova", "+998 99 678 90 06", "shahnoza@mail.uz", "Sergeli tumani, 4-mavze", ""),
        ("Bekzod Xolmatov", "+998 90 789 01 07", "bekzod@gmail.com", "Olmazor tumani, Beruniy 17", "Oilaviy buyurtmalar"),
        ("Zarina Sobirova", "+998 93 890 12 08", "zarina.s@mail.uz", "Mirobod tumani, Nukus ko‘chasi 60", ""),
        ("Bobur Ergashov", "+998 95 901 23 09", "bobur.e@mail.uz", "Uchtepa tumani, 15-kvartal", "Piyozsiz tayyorlashni so‘raydi"),
        ("Kamola Nazarova", "+998 97 012 34 10", "kamola.n@gmail.com", "Mirzo Ulug‘bek, Parkent 31", "VIP mijoz"),
    ]
    for idx, (full_name, phone, email, address, notes) in enumerate(customers):
        c_time = utc_iso(now - timedelta(days=30 - idx * 2))
        conn.execute(
            """
            INSERT INTO customers (full_name, phone, email, address, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (full_name, phone, email, address, notes, c_time, c_time),
        )
    customer_ids = [row["id"] for row in conn.execute("SELECT id FROM customers ORDER BY id").fetchall()]

    # 5. Orders across last 28 days (realistic status distribution)
    # tuple: (days_ago, hour_offset, cust_idx, creator, order_type, status, note, [(food_idx, qty), ...])
    order_specs = [
        (26, 12, 0, admin_id, "delivery", "delivered", "Tezroq yetkazilsin", [(0, 2), (8, 1)]),
        (24, 19, 1, staff_id, "dine_in", "delivered", "", [(5, 1), (6, 1), (9, 2)]),
        (22, 13, 2, admin_id, "delivery", "delivered", "Ofis eshigiga", [(4, 3), (8, 2)]),
        (20, 18, 3, staff_id, "takeaway", "cancelled", "Mijoz rejasi o‘zgardi", [(1, 2)]),
        (19, 12, 4, admin_id, "delivery", "delivered", "", [(0, 3), (3, 5), (9, 1)]),
        (17, 20, 5, staff_id, "dine_in", "delivered", "Deraza yonidagi stol", [(2, 4), (6, 1), (8, 1)]),
        (15, 14, 6, admin_id, "delivery", "delivered", "", [(5, 2), (10, 2)]),
        (14, 13, 7, staff_id, "takeaway", "delivered", "", [(1, 2), (7, 2)]),
        (12, 19, 8, admin_id, "delivery", "delivered", "Piyozsiz", [(2, 3), (3, 4), (9, 1)]),
        (10, 12, 9, staff_id, "dine_in", "delivered", "Tug‘ilgan kun", [(0, 4), (5, 1), (10, 3), (8, 2)]),
        (9, 18, 0, admin_id, "delivery", "delivered", "", [(4, 2), (6, 1), (8, 1)]),
        (8, 15, 2, staff_id, "takeaway", "cancelled", "Kutish vaqti uzun", [(5, 1)]),
        (6, 12, 1, admin_id, "delivery", "delivered", "", [(0, 2), (7, 2), (9, 1)]),
        (6, 19, 3, staff_id, "dine_in", "delivered", "", [(1, 3), (10, 2)]),
        (5, 13, 4, admin_id, "delivery", "delivered", "", [(5, 2), (4, 2), (8, 2)]),
        (5, 20, 5, staff_id, "delivery", "delivered", "", [(2, 4), (3, 6)]),
        (4, 12, 6, admin_id, "dine_in", "delivered", "", [(0, 3), (6, 2), (9, 2)]),
        (3, 14, 7, staff_id, "takeaway", "delivered", "", [(4, 2), (10, 1)]),
        (3, 19, 8, admin_id, "delivery", "delivered", "Domofon ishlamayapti", [(1, 2), (5, 1), (8, 1)]),
        (2, 12, 9, staff_id, "delivery", "delivered", "", [(0, 2), (2, 2), (9, 1)]),
        (2, 18, 2, admin_id, "dine_in", "delivered", "", [(5, 2), (6, 1), (10, 2)]),
        (1, 13, 0, staff_id, "delivery", "delivered", "", [(0, 3), (3, 4), (8, 1)]),
        (1, 19, 1, admin_id, "takeaway", "preparing", "", [(4, 3), (6, 1)]),
        (0, 5, 3, staff_id, "delivery", "delivered", "Issiq holda yetkazilsin", [(1, 2), (7, 1), (9, 1)]),
        (0, 4, 5, admin_id, "dine_in", "preparing", "", [(2, 3), (6, 1), (8, 1)]),
        (0, 2, 6, staff_id, "delivery", "pending", "Qo‘ng‘iroq qiling", [(5, 1), (10, 2)]),
        (0, 1, 9, admin_id, "delivery", "pending", "Tez yetkazish", [(0, 2), (3, 5), (8, 1)]),
        (0, 0, 4, staff_id, "takeaway", "preparing", "", [(4, 2), (9, 1)]),
    ]

    for idx, (days_ago, offset_val, cust_idx, creator_id, o_type, status, note, items) in enumerate(order_specs, start=1):
        if days_ago == 0:
            order_dt = now - timedelta(hours=offset_val, minutes=idx % 45)
        else:
            order_dt = now - timedelta(days=days_ago) + timedelta(hours=(offset_val % 9) - 4)
        ts = utc_iso(order_dt)
        order_code = f"ORD-{1000 + idx}"

        total = 0
        resolved_items = []
        for f_idx, qty in items:
            f = food_rows[f_idx]
            line = int(f["price"]) * int(qty)
            total += line
            resolved_items.append((f["id"], f["name"], int(f["price"]), int(qty), line))

        cur = conn.execute(
            """
            INSERT INTO orders (order_code, customer_id, created_by, order_type, status, total_amount, note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (order_code, customer_ids[cust_idx], creator_id, o_type, status, total, note, ts, ts),
        )
        order_id = cur.lastrowid

        for food_id, f_name, unit_price, qty, line_total in resolved_items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, food_id, food_name_snapshot, unit_price, quantity, line_total)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (order_id, food_id, f_name, unit_price, qty, line_total),
            )

        if status == "delivered":
            conn.execute(
                """
                INSERT INTO wallet_transactions (type, amount, reference_order_id, description, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("income", total, order_id, f"{order_code} yetkazilgan buyurtma to‘lovi", creator_id, ts),
            )

    # 6. Extra expense/refund wallet transactions
    wallet_extras = [
        ("expense", 420000, "Go‘sht va sabzavotlar xaridi (Chorsu bozori)", admin_id, 11),
        ("expense", 185000, "Qadoqlash idishlari va salfetkalar", admin_id, 6),
        ("refund", 78000, "ORD-1012 buyurtma bekor qilingani uchun qaytarim", admin_id, 8),
        ("expense", 240000, "Ichimliklar va qahva donlari ta’minoti", admin_id, 2),
    ]
    for w_type, amount, desc, creator_id, days_ago in wallet_extras:
        conn.execute(
            """
            INSERT INTO wallet_transactions (type, amount, reference_order_id, description, created_by, created_at)
            VALUES (?, ?, NULL, ?, ?, ?)
            """,
            (w_type, amount, desc, creator_id, utc_iso(now - timedelta(days=days_ago))),
        )

    # 7. Reviews
    reviews = [
        (0, 0, 5, "Toshkentcha osh juda mazali va issiq holda yetib keldi! Barakalla.", "published", 18),
        (1, 5, 5, "Pepperoni pizza xamiri yupqa va pishloqi zo‘r ekan.", "published", 15),
        (2, 4, 4, "Burger katta va to‘yimli, faqat biroz tezroq keltirsangiz ideal.", "published", 12),
        (3, 1, 5, "Lag‘mon haqiqiy uy ta’mida, oilamizga juda yoqdi.", "published", 10),
        (4, 2, 5, "Shashlik yumshoq, ko‘mir hidi zo‘r seziladi.", "published", 8),
        (5, 6, 4, "Sezar salati yangi va mazali, porsiya yetarli.", "published", 6),
        (6, 10, 5, "Tiramisu restorandagi eng zo‘r desert!", "published", 5),
        (7, 3, 4, "Tandir somsa qarsildoq va issiq edi.", "published", 3),
        (8, 8, 3, "Limonad yaxshi, lekin muz biroz ko‘proq bo‘lib qolibdi.", "published", 2),
        (9, 0, 5, "Tug‘ilgan kunimizga barcha taomlar o‘z vaqtida yetkazildi!", "published", 1),
    ]
    for c_idx, f_idx, rating, comment, status, days_ago in reviews:
        conn.execute(
            """
            INSERT INTO reviews (customer_id, food_id, rating, comment, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (customer_ids[c_idx], food_rows[f_idx]["id"], rating, comment, status, utc_iso(now - timedelta(days=days_ago))),
        )
