# Sedap — Restoran Admin Dashboard

**Sedap** shabloni asosida qurilgan, to‘liq ishlaydigan (backend + SQLite + modular frontend) restoran boshqaruv paneli.

Batafsil arxitektura va biznes qoidalar: [ARCHITECTURE.md](./ARCHITECTURE.md).

## Tez ishga tushirish

Qo‘shimcha paketlar (`npm` / `pip`) o‘rnatish talab etilmaydi — faqat **Python 3.9+**.

```bash
python3 -m server.main
```

Brauzerda oching: `http://127.0.0.1:8080`

## Demo kirish ma’lumotlari

| Rol | Email | Parol | Imkoniyatlar |
| --- | --- | --- | --- |
| Admin | `admin@sedap.uz` | `Admin123!` | To‘liq boshqaruv (menyu CRUD, sharh moderatsiyasi, hamyon xarajatlari) |
| Xodim (Staff) | `staff@sedap.uz` | `Staff123!` | Buyurtmalar, mijozlar, ko‘rish va sharh qo‘shish |

## Buyruqlar

```bash
make run     # Serverni ishga tushirish (127.0.0.1:8080)
make test    # Unit, API, RBAC va arxitektura chegarasi testlari
make lint    # Python/JS sintaksis va modul chegara tekshiruvi
make build   # Statik fayllar, CSS tokenlar va SQLite sxema tekshiruvi
```

## Asosiy sahifalar (MVP)

- **Dashboard** — KPI kartalari, 3 ta donut grafik, buyurtmalar dinamikasi, daromad solishtiruvi, mijozlar faolligi, oxirgi buyurtmalar.
- **Buyurtmalar** — qidiruv, status filtri, yangi buyurtma yaratish (ko‘p taomli), status o‘tishlari, tafsilotlar modali.
- **Menyu (Taomlar)** — kategoriya filtri, qidiruv, yaratish/tahrirlash/o‘chirish (faqat admin), mavjudlik holati.
- **Mijozlar** — mijozlar bazasi, qidiruv, qo‘shish/tahrirlash, mijoz buyurtmalar tarixi.
- **Tahlil (Analytics)** — davr bo‘yicha (7/30/90 kun) daromad, kategoriya sotuvlari, eng ko‘p sotilgan taomlar.
- **Sharhlar (Reviews)** — reyting taqsimoti, sharh qo‘shish, admin moderatsiyasi (`published` / `hidden`).
- **Hamyon (Wallet)** — umumiy balans, kirim/chiqim/qaytarim, tranzaksiyalar tarixi (admin qo‘lda xarajat/qaytarim kirita oladi).
- **Light / Dark mode** — yuqori paneldagi tugma orqali saqlanadigan tema almashtirgich.
