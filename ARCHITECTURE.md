# Sedap — Restoran Admin Dashboard arxitekturasi

> Ushbu hujjat loyiha uchun yagona haqiqat manbai (source of truth) hisoblanadi. Undagi tasdiqlangan qarorlar asosida kod, test va API quriladi.

## 1. Maqsad va chegaralar

- **Kim uchun va qanday muammoni hal qiladi?** Bitta restoran yoki kafe egasi va xodimlariga buyurtmalar, menyu, mijozlar, sharhlar va kunlik moliyaviy oqimni bitta zamonaviy admin panelda boshqarish imkonini beradi.
- **Birinchi versiyada (v1 / MVP) foydalanuvchi bajara oladigan asosiy amallar:**
  1. Buyurtmalarni qabul qilish, tafsilotlarini ko‘rish va holatini bosqichma-bosqich yangilash (`pending` → `preparing` → `delivered` / `cancelled`).
  2. Menyu taomlarini yaratish, tahrirlash, narx va mavjudligini boshqarish hamda o‘chirish (admin).
  3. Mijozlar bazasi, sharhlar moderatsiyasi, real tahlil grafiklari (Dashboard/Analytics) va hamyon tranzaksiyalarini kuzatish.
- **Hozircha qilinmaydi (v2 rejasida):**
  - Real-time WebSocket Chat (mijoz va xodim yozishmasi).
  - Stol bron qilish taqvimi (Calendar) to‘liq moduli.
  - Tashqi to‘lov shlyuzlari (Click, Payme, Uzum, Stripe) va GPS kuryer xaritasi.
  - Bir nechta filialli multi-restaurant (SaaS) arxitektura va ko‘p tillilik (hozircha interfeys o‘zbek tilida).
- **Mavjud imkoniyatlar:**
  - Loyiha noldan quriladi: backend (`server/`), frontend (`src/`), tekshiruv skriptlari (`scripts/`), testlar (`tests/`).
- **Rejadagilar:**
  - Chat, Calendar (bronlar), eksport (CSV/PDF), kengaytirilgan rollar (kuryer, oshpaz), ko‘p tillilik (UZ/RU/EN).

## 2. Texnologiyalar va ishga tushirish

| Qism | Tanlov va versiya | Nega tanlandi | Sozlama fayli |
| --- | --- | --- | --- |
| Interfeys | Modular ES6 JavaScript + HTML5 + CSS3 (Light/Dark CSS tokens, custom SVG grafiklar) | Tashqi `npm install` va build qadamisiz tez ishga tushadi, Sedap dizayni va Light/Dark mode to‘liq nazorat qilinadi | `src/index.html`, `src/styles/tokens.css` |
| Server | Python 3.9+ standart kutubxona (`http.server`, `sqlite3`, `hashlib`, `hmac`, `secrets`) | Qo‘shimcha paket o‘rnatmasdan macOS/Linux muhitida ishlaydi, toza modulli REST API va sessiyali avtorizatsiya beradi | `server/config.py`, `server/main.py` |
| Ma’lumotlar bazasi | SQLite 3 (WAL, foreign keys, tranzaksiyalar) | Bitta faylda saqlanadigan ishonchli relyatsion baza; MVP va lokal ishga tushirish uchun ideal | `server/db.py` |

- **O‘rnatish va ishga tushirish:**
  - Serverni ishga tushirish: `python3 -m server.main` (yoki `make run`) — `http://127.0.0.1:8080`
  - Testlarni bajarish: `python3 -m unittest discover -s tests -v` (yoki `make test`)
  - Kod uslubi va chegaralar tekshiruvi: `python3 scripts/lint.py` (yoki `make lint`)
  - Yig‘ish / statik yaxlitlik tekshiruvi: `python3 scripts/build_check.py` (yoki `make build`)
- **Muhit o‘zgaruvchilari (`.env.example` da hujjatlangan, maxfiy qiymatlar yozilmaydi):**
  - `SEDAP_HOST` — HTTP server hosti (standart: `127.0.0.1`).
  - `SEDAP_PORT` — HTTP server porti (standart: `8080`).
  - `SEDAP_DB_PATH` — SQLite baza fayli yo‘li (standart: `data/sedap.db`).
  - `SEDAP_SESSION_TTL_HOURS` — sessiya amal qilish muddati soatlarda (standart: `24`).
  - `SEDAP_COOKIE_SECURE` — HTTPS muhitda cookie `Secure` bayrog‘i (`0` yoki `1`).
  - `SEDAP_SEED_DEMO` — boshlang‘ich demo ma’lumotlarni kiritish (`1` yoki `0`).

## 3. Modullar va bog‘lanishlar

### Frontend (`src/`)

| Papka | Vazifasi | Chegarasi |
| --- | --- | --- |
| `src/pages/` | Sahifani yig‘adi (`login`, `dashboard`, `orders`, `foods`, `customers`, `analytics`, `reviews`, `wallet`) | Faqat `features/` va `shared/` modullarini chaqiradi; bevosita `fetch` ishlatmaydi |
| `src/features/` | Har bir biznes yo‘nalishi uchun API funksiyalari, modallar, formalar, tekshiruv va grafiklar | Faqat `shared/api-client.js` va `shared/` utilitalaridan foydalanadi; boshqa sahifalarni import qilmaydi |
| `src/shared/` | Umumiy API mijozi, router, tema (`light`/`dark`), modal, toast, ikonlar, formatlash, asosiy layout | `src/pages/` va `src/features/` modullarini HECH QACHON import qilmaydi |
| `src/styles/` | Sedap rang tokenlari (Light/Dark), bazaviy reset va komponent stillari | JavaScript logikasidan ajratilgan |

### Backend (`server/`)

| Papka | Vazifasi | Chegarasi |
| --- | --- | --- |
| `server/main.py` | HTTP serverni ishga tushirish, API va statik fayllarni yo‘naltirish | Faqat `config`, `db`, `router` va modullarni ulaydi |
| `server/router.py` | URL marshrutlarini tegishli modul handlerlariga bog‘laydi | Biznes logika va SQL yozmaydi |
| `server/modules/<nom>/` | Har bir domen (`auth`, `dashboard`, `foods`, `orders`, `customers`, `reviews`, `wallet`) uchun handler + servis + SQL | `server/shared/` va `server/db.py` dan foydalanadi |
| `server/shared/` | Xatolik turlari, JSON javoblar, PBKDF2-SHA256 parol hash, sessiya boshqaruvi, maydon tekshiruvlari | `server/modules/` ni import qilmaydi |

> Chegara qoidalari `tests/test_architecture.py` va `scripts/lint.py` orqali avtomatik tekshiriladi.

## 4. Ma’lumotlar va biznes qoidalari

### Obyektlar (SQLite jadvallari)

- **User (`users`)** — `id` (INT PK), `email` (TEXT UNIQUE, majburiy), `name` (TEXT, majburiy), `role` (`admin` | `staff`, majburiy), `password_hash` (TEXT, majburiy), `created_at` (TEXT UTC).
- **Session (`sessions`)** — `token_hash` (TEXT PK), `user_id` (INT FK → `users.id`), `created_at` (TEXT UTC), `expires_at` (TEXT UTC).
- **Category (`categories`)** — `id` (INT PK), `name` (TEXT UNIQUE), `slug` (TEXT UNIQUE), `color` (TEXT).
- **Food (`foods`)** — `id` (INT PK), `category_id` (INT FK → `categories.id`), `name` (TEXT, majburiy), `description` (TEXT), `price` (INT > 0, so‘mda), `image_key` (TEXT), `is_available` (INT 0/1), `rating` (REAL 0..5), `created_at`, `updated_at`.
- **Customer (`customers`)** — `id` (INT PK), `full_name` (TEXT, majburiy), `phone` (TEXT UNIQUE, majburiy), `email` (TEXT), `address` (TEXT), `notes` (TEXT), `created_at`, `updated_at`.
- **Order (`orders`)** — `id` (INT PK), `order_code` (TEXT UNIQUE, masalan `ORD-1001`), `customer_id` (INT FK → `customers.id`), `created_by` (INT FK → `users.id`), `order_type` (`delivery` | `dine_in` | `takeaway`), `status` (`pending` | `preparing` | `delivered` | `cancelled`), `total_amount` (INT ≥ 0), `note` (TEXT), `created_at`, `updated_at`.
- **OrderItem (`order_items`)** — `id` (INT PK), `order_id` (INT FK → `orders.id` ON DELETE CASCADE), `food_id` (INT FK → `foods.id`), `food_name_snapshot` (TEXT), `unit_price` (INT > 0), `quantity` (INT > 0), `line_total` (INT > 0).
- **Review (`reviews`)** — `id` (INT PK), `customer_id` (INT FK → `customers.id`), `food_id` (INT FK → `foods.id`, ixtiyoriy), `rating` (INT 1..5), `comment` (TEXT, majburiy), `status` (`published` | `hidden`), `created_at`.
- **WalletTransaction (`wallet_transactions`)** — `id` (INT PK), `type` (`income` | `refund` | `expense`), `amount` (INT > 0), `reference_order_id` (INT FK → `orders.id`, ixtiyoriy), `description` (TEXT, majburiy), `created_by` (INT FK → `users.id`), `created_at`.

### Rollar va ruxsatlar

| Amal | `admin` | `staff` |
| --- | --- | --- |
| Dashboard, Analytics, Wallet ko‘rish | Ha | Ha |
| Buyurtma ko‘rish, yaratish, status yangilash | Ha | Ha |
| Mijoz ko‘rish, qo‘shish, tahrirlash | Ha | Ha |
| Taom ko‘rish | Ha | Ha |
| Taom yaratish, tahrirlash, narx/mavjudlik o‘zgartirish, o‘chirish | Ha | Yo‘q (`403`) |
| Sharh qo‘shish | Ha | Ha |
| Sharhni yashirish/ko‘rsatish yoki o‘chirish | Ha | Yo‘q (`403`) |
| Hamyonga xarajat (`expense`) yoki qaytarim (`refund`) kiritish | Ha | Yo‘q (`403`) |

### Biznes qoidalari

- `created_by` har doim server sessiyasidan olinadi — mijoz yuborgan qiymat e’tiborsiz qoldiriladi.
- Buyurtma narxlari (`unit_price`, `line_total`, `total_amount`) **faqat serverda** `foods.price` asosida hisoblanadi.
- Barcha sanalar **UTC ISO-8601** formatida (`YYYY-MM-DDTHH:MM:SSZ`) saqlanadi va interfeysda foydalanuvchi vaqt mintaqasida ko‘rsatiladi.
- Pul birliklari yaxlitlash xatolarini oldini olish uchun butun son (`so‘m`) sifatida saqlanadi.
- Buyurtma status o‘tishlari qat’iy tekshiriladi:
  - `pending` → `preparing` yoki `cancelled`
  - `preparing` → `delivered` yoki `cancelled`
  - `delivered` va `cancelled` — yakuniy statuslar (o‘zgartirilsa server `422` qaytaradi).
- Buyurtma `delivered` holatiga o‘tganda, shu tranzaksiya ichida `wallet_transactions` jadvaliga `income` yozuvi qo‘shiladi (idempotent: bir buyurtma uchun ikki marta yozilmaydi).
- Ro‘yxatda mavjud bo‘lmagan (`is_available = 0`) taom bilan yangi buyurtma yaratilmaydi (`422`).
- Buyurtmada ishlatilgan taomni o‘chirish o‘rniga konflikt (`409`) qaytariladi; uni menyudan yashirish (`is_available = 0`) tavsiya etiladi.

## 5. Asosiy jarayon va API

Barcha `/api/*` so‘rovlari JSON formatida ishlaydi. Xatolik javobi yagona formatda:
`{ "error": "Umumiy xabar", "fields": { "maydon": "Xato tafsiloti" } }`.

### Asosiy endpointlar

- `GET /api/health` — server holati (autentifikatsiyasiz).
- `POST /api/auth/login` — `{ email, password }` → `200` + `HttpOnly` sessiya cookie va foydalanuvchi; noto‘g‘ri ma’lumotda `401`.
- `POST /api/auth/logout` — sessiyani bazadan o‘chiradi va cookie ni tozalaydi.
- `GET /api/auth/me` — joriy sessiya foydalanuvchisi (`401` agar kirmagan bo‘lsa).
- `GET /api/dashboard` — KPI kartalari, status bo‘yicha taqsimot, 7 kunlik buyurtma va daromad grafiklari, oxirgi buyurtmalar, mashhur taomlar.
- `GET /api/analytics?days=30` — davr bo‘yicha daromad dinamikasi, kategoriya sotuvlari, buyurtma turlari, eng yaxshi taomlar.
- `GET /api/foods` | `GET /api/foods/:id` | `POST /api/foods` (admin) | `PATCH /api/foods/:id` (admin) | `DELETE /api/foods/:id` (admin).
- `GET /api/customers` | `GET /api/customers/:id` (buyurtmalar tarixi bilan) | `POST /api/customers` | `PATCH /api/customers/:id`.
- `GET /api/orders` | `GET /api/orders/:id` | `POST /api/orders` | `PATCH /api/orders/:id/status`.
- `GET /api/reviews` | `POST /api/reviews` | `PATCH /api/reviews/:id` (admin) | `DELETE /api/reviews/:id` (admin).
- `GET /api/wallet` | `POST /api/wallet/transactions` (admin).

### Namuna jarayon: Yangi buyurtma yaratish (`POST /api/orders`)

1. Foydalanuvchi "Yangi buyurtma" modalida mijoz, buyurtma turi va taomlar miqdorini tanlab yuboradi.
2. Interfeys kamida 1 ta taom va `quantity ≥ 1` ekanini tekshiradi.
3. `POST /api/orders` so‘rovida `{ customerId, orderType, note, items: [{ foodId, quantity }] }` yuboriladi.
4. Server sessiyani tekshiradi (`401`), maydonlar va taom mavjudligini tekshiradi (`422`), narxlarni bazadan olib `total_amount` ni hisoblaydi, tranzaksiya ichida `orders` va `order_items` ni saqlaydi va `201` bilan yangi buyurtmani qaytaradi.
5. Interfeys modalni yopadi, toast ko‘rsatadi va jadvalni yangilaydi.
6. `422` bo‘lsa, modal ochiq qoladi va xato tegishli maydon yonida ko‘rsatiladi.

## 6. AI bilan ishlash tartibi

1. Vazifaga tegishli kod, test va sozlamalarni o‘qi. Hujjat bilan kod farq qilsa, farqni ko‘rsat.
2. Qaysi fayllar nima uchun o‘zgarishini qisqa yoz. Mavjud yechimlarni qayta ishlat.
3. Faqat vazifaga tegishli joylarni o‘zgartir. Ochiq savol API yoki saqlangan ma’lumotga ta’sir qilsa, qarorni aniqlashtir.
4. Tegishli testlarni bajar. Yakunda o‘zgarishlar, natijalar va tekshirilmagan joylarni ayt.
5. Modul chegarasi, API yoki muhim qoida o‘zgarsa, shu hujjatni ham yangila.

## 7. Ishni qabul qilish mezonlari

- **Test:** `python3 -m unittest discover -s tests -v` — barcha API, auth, RBAC, validatsiya, saqlash va arxitektura chegarasi testlari muvaffaqiyatli o‘tadi.
- **Kod uslubi va chegara tekshiruvi:** `python3 scripts/lint.py` — xatosiz yakunlanadi.
- **Loyihani yig‘ish / statik tekshiruv:** `python3 scripts/build_check.py` — barcha HTML/CSS/JS modullar, import yo‘llari va SQLite sxema tekshiruvdan o‘tadi.
- **Muvaffaqiyatli holat:** Buyurtma yaratilgach, sahifa qayta yuklanganda ham ro‘yxatda ko‘rinadi; `delivered` ga o‘tganda hamyon balansi avtomatik oshadi va qayta ochilganda saqlanib qoladi.
- **Xato holati:** `quantity: 0` yoki bo‘sh `items` bilan buyurtma yuborilsa, server `422` va `fields` obyektini qaytaradi, bazaga yozuv qo‘shilmaydi; `delivered` buyurtmani `pending` ga qaytarishga urinsa, server `422` qaytaradi.
- **Ruxsatlar:** Sessiyasiz `/api/orders` → `401`. `staff` roli bilan `POST /api/foods`, `DELETE /api/foods/:id`, `DELETE /api/reviews/:id` yoki `POST /api/wallet/transactions` → `403`.

## 8. Qarorlar va ochiq savollar

### Tasdiqlangan

- **2026-12-22** — Foydalanuvchi arxitektura tanlovlarini agentga ishonib topshirdi (*"ozing xolaganingni qil"*). Natija: bitta restoran uchun to‘liq MVP, Sedap UI dizayni (Light/Dark mode, O‘zbekcha interfeys).
- **2026-12-22** — Muhitda tashqi `npm` / unsandboxed komandalar cheklanganligi sababli zero-dependency stek tanlandi: **Python 3.9+ stdlib + SQLite 3** (backend) va **modular ES6 + CSS tokens + SVG charts** (frontend). Natija: `pip install` yoki `npm install` siz bir buyruqda ishga tushadi va to‘liq test qilinadi.
- **2026-12-22** — Pul birliklari integer `so‘m` da, vaqt UTC ISO-8601 da saqlanadi, buyurtma summasi faqat serverda hisoblanadi. Natija: yaxlitlash va narx soxtalashtirish xatolari bartaraf etiladi.
- **2026-12-22** — Sessiyalar bazada SHA-256 hash ko‘rinishida saqlanadi (`HttpOnly` cookie), parollar `PBKDF2-SHA256` (salt bilan) hashlanadi. Natija: server qayta ishga tushganda ham sessiya yo‘qolmaydi.

### Ochiq

- **v2 — Chat moduli:** WebSocket yoki polling tanlanishi kerak (ta’sir qiladigan joy: `server/modules/chat/`, `src/pages/chat-page.js`; qaror egasi: mahsulot egasi).
- **v2 — Calendar (stol bron qilish):** Bron konfliktlari va stol sig‘imi modeli aniqlashtirilishi kerak (ta’sir qiladigan joy: DB sxema va `orders` bilan bog‘lanish; qaror egasi: mahsulot egasi).
- **v2 — To‘lov tizimlari:** Click/Payme/Uzum integratsiyasi uchun merchant API talablari kerak (ta’sir qiladigan joy: `wallet` moduli; qaror egasi: mahsulot egasi).
