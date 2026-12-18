# Kuryer xizmati

Posilka jo'natish xizmati: filiallar, narxni hisoblash, kuzatuv kodi bilan ochiq kuzatish, kuryer uchun yetkazish holatlari.

**Jonli sayt:** https://drf-kuryer-xizmati.onrender.com

| Sahifa | Manzil |
| --- | --- |
| Bosh sahifa (SSR) | https://drf-kuryer-xizmati.onrender.com/ |
| Brauzerda yig'iladigan sahifa (CSR) | https://drf-kuryer-xizmati.onrender.com/csr/ |
| Swagger hujjati | https://drf-kuryer-xizmati.onrender.com/api/docs/ |
| Redoc hujjati | https://drf-kuryer-xizmati.onrender.com/api/redoc/ |
| API | https://drf-kuryer-xizmati.onrender.com/api/ |

> Sayt bepul hostingda turibdi. 15 daqiqa hech kim kirmasa uxlaydi, keyingi birinchi ochilish 1 daqiqagacha cho'ziladi. Uxlab turgach, saytda kiritilgan yangi ma'lumotlar o'chib, namunaviy holat tiklanadi.

## Texnologiyalar

Python 3.13, Django 5.2, Django REST Framework, SimpleJWT, django-filter, drf-spectacular, SQLite (PostgreSQL ham mumkin).

## Kompyuterda ishga tushirish (Windows)

Python 3.12 yoki undan yangisi o'rnatilgan bo'lishi kerak. Loyiha papkasida terminal oching:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

So'ng brauzerda http://127.0.0.1:8000/ manzilini oching.

Testlarni ishga tushirish:

```
python manage.py test
```

## Namunaviy foydalanuvchilar

`seed` buyrug'i quyidagilarni yaratadi. Hammasining paroli: `Demo#2026`

| Foydalanuvchi | Rol |
| --- | --- |
| `kuryer` | Kuryer |
| `mijoz` | Mijoz |

## Ma'lumotlar bazasi

- Branch: filial (name, city, address, phone, opens, closes, is_active)
- Parcel: posilka (sender, from_branch, to_branch, receiver_name, receiver_phone, weight_g, price, tracking_code, status, courier)
- StatusEvent: holat tarixi (parcel, status, note, created_at)

## Loyiha qoidalari

- Narxni server hisoblaydi: 15 000 so'm + har boshlangan kg uchun 5 000 so'm + boshqa shaharga 10 000 so'm.
- Og'irlik 100 g dan 30 kg gacha, telefon +998901234567 ko'rinishida, jo'natish va qabul filiali har xil bo'ladi.
- Kuzatuv kodi avtomatik yaratiladi (UZ + 10 ta belgi), kuzatish sahifasida qabul qiluvchi ismi yashiriladi (A*** K***).
- Holatlar tartibi: qabul qilindi, yo'lda, filialga yetib keldi, topshirildi. Bosqichni sakrab o'tib bo'lmaydi.
- Posilkani kuryer oladi; holatini faqat o'sha kuryer o'zgartiradi. Kuryer rolini faqat admin beradi.
- Mijoz posilkani kuryer olguncha bekor qila oladi va faqat o'z posilkalarini ko'radi.
- Kuzatish endpointi ochiq, lekin kod terib ko'rishdan himoya uchun daqiqasiga 30 ta so'rov bilan cheklangan.

## API manzillari

| Metod | Manzil | Vazifasi | Kimga ruxsat |
| --- | --- | --- | --- |
| GET | /api/branches/ | Filiallar (?open_now=true) | Hamma |
| GET | /api/price/?from_branch=1&to_branch=2&weight_g=2500 | Narxni oldindan hisoblash | Hamma |
| GET | /api/track/{kod}/ | Posilkani kuzatish | Hamma |
| GET, POST | /api/parcels/ | Posilkalar ro'yxati, posilka jo'natish | Mijoz, kuryer |
| POST | /api/parcels/{id}/take/ | Posilkani yetkazishga olish | Kuryer |
| POST | /api/parcels/{id}/status/ | Holatni o'zgartirish | Posilkani olgan kuryer |
| POST | /api/parcels/{id}/cancel/ | Bekor qilish | Jo'natuvchi |
| GET | /api/parcels/{id}/waybill/ | Yo'l varaqasini yuklab olish | Jo'natuvchi, kuryer |

Hisob bilan ishlash:

| Metod | Manzil | Vazifasi |
| --- | --- | --- |
| POST | /api/auth/register/ | Ro'yxatdan o'tish |
| POST | /api/auth/login/ | Kirish, JWT olish (access, refresh) |
| POST | /api/auth/refresh/ | Access tokenni yangilash |
| POST | /api/auth/logout/ | Chiqish, refresh tokenni bekor qilish |
| POST | /api/auth/token/ | Oddiy Token olish |
| GET, PATCH | /api/auth/me/ | Mening profilim |
| POST | /api/auth/change-password/ | Parolni almashtirish |

Filtr, qidiruv va tartiblash namunalari: `?city=Toshkent, ?open_now=true, ?search=chilonzor; posilkalar: ?status=in_transit, ?to_branch=2, ?tracking_code=UZ..., ?ordering=-created_at`

Sahifalash: `?page=2&page_size=20`

### Swagger'da sinab ko'rish

1. `/api/docs/` sahifasini oching.
2. `POST /api/auth/login/` ga namunaviy foydalanuvchi nomi va parolini yuboring.
3. Javobdagi `access` qiymatidan nusxa oling.
4. Yuqoridagi **Authorize** tugmasini bosib, `jwtAuth` maydoniga qo'ying.
5. Endi himoyalangan manzillarni ham sinash mumkin.

## Dizayn

Logistika boshqaruv paneli: to'q fon, laym (och yashil) urg'u rangi, monospace raqamlar. Yuqorida ko'rsatkichlar qatori, filiallar esa holat chiroqchasi (ochiq yoki yopiq) bor panel-plitkalar ko'rinishida.

Dizayn fayllari: `templates/base.html`, `templates/ssr.html`, `static/css/style.css`, `static/js/card.js`.

## Qaysi mavzu qayerda ishlatilgan

| Mavzu | Fayl |
| --- | --- |
| SSR va CSR | `config/pages.py`, `templates/ssr.html`, `static/js/csr.js` |
| Ma'lumotlar bazasini loyihalash, sozlamalar | `delivery/models.py`, `config/settings.py` |
| Model, View, Serializer, Router | `delivery/models.py`, `views.py`, `serializers.py`, `urls.py` |
| Session, Token, JWT | `users/views.py`, `users/urls.py`, `config/settings.py` |
| Ruxsatlar | `delivery/permissions.py` |
| Filtrlash, qidiruv, tartiblash | `delivery/filters.py`, `delivery/views.py` |
| Pagination va throttling | `config/pagination.py`, `config/settings.py` |
| Statik fayllar, yuklash va yuklab olish | `config/files.py`, `config/storage.py`, `static/` |
| Testlash va hujjatlashtirish | `delivery/tests.py`, `users/tests.py`, `/api/docs/` |
| API xavfsizligi | `config/settings.py`, `config/validators.py`, `config/storage.py` |
| Deploy | `build.sh`, `render.yaml`, `requirements.txt` |

## GitHub'ga yuklash

GitHub'da bo'sh repozitoriy oching, keyin loyiha papkasida:

```
git init
git add .
git commit -m "Birinchi versiya"
git branch -M main
git remote add origin https://github.com/FOYDALANUVCHI/REPO.git
git push -u origin main
```

`.env` va `db.sqlite3` fayllari yuklanmaydi, ular `.gitignore` ichida yozilgan.

## Loyihani topshirish

O'qituvchiga ikkita havola yuboriladi:

1. GitHub repozitoriyingiz manzili.
2. Jonli sayt manzili: https://drf-kuryer-xizmati.onrender.com

## Mustaqil ish

Loyihani o'zingizniki qilish uchun quyidagilardan kamida bittasini qo'shing:

- Eshikkacha yetkazish: manzil maydoni va narxga qo'shimcha 12 000 so'm.
- Kuryer uchun kunlik hisobot: bugun yetkazilgan posilkalar soni va jami summa.
- Posilka topshirilganda qabul qiluvchidan 4 xonali kod so'rash (SMS o'rniga konsolga chiqarish).

> Jonli saytda faqat boshlang'ich versiya turadi. O'zingiz qo'shgan o'zgarishlar u yerda ko'rinmaydi. O'z versiyangizni chiqarish uchun render.com saytida New > Blueprint bo'limidan repozitoriyingizni tanlang, `render.yaml` fayli tayyor.
# kuryeyhizmat
