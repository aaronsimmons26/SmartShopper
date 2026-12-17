# Smart Shopper Backend

This is the backend for Smart Shopper, a crowdsourced grocery pricing platform that recommends the cheapest shopping strategy based on store prices.

---

## 🧠 Core Idea

Instead of shopping at one store, Smart Shopper finds the cheapest combination of stores for your entire grocery list, and shows how much you save compared with the cheapest single store.

---

## 🏗️ Tech Stack

- Python
- Flask (+ flask-cors)
- SQLite (plain `sqlite3`, no ORM)

---

## 📁 Project Structure

- `run.py` → Starts the server; all API routes and request validation
- `app/database/db.py` → Database connection and table/index setup
- `app/services/prices.py` → Create, read, update and delete prices
- `app/services/catalog.py` → Lists of stores and products
- `app/services/optimizer.py` → Cheapest shopping plan algorithm
- `seed_data.py` → Fills the database with random test prices (50 products, 3 stores)
- `migrate_prices.py` → One-time migration to the normalized schema (already run)
- `tests/` → API tests

---

## 📊 Database Overview

- `stores` → grocery stores (names unique, case-insensitive)
- `products` → items you can buy (names unique, case-insensitive)
- `prices` → price reports: a store, a product, a price and when it was reported.
  A store can have several reports for one product; the newest one is its current price.

---

## ⚙️ How to Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed_data.py   # optional: test data
python run.py
```

The API runs at `http://localhost:5001`.

Run the tests:

```bash
python -m unittest discover tests
```

---

## 🔌 API

| Method | Route | Description |
|---|---|---|
| GET | `/stores` | All stores |
| GET | `/products` | All products |
| GET | `/prices` | All price reports |
| POST | `/prices` | Add a price: `{"store_name", "product_name", "price"}` |
| GET | `/prices/<id>` | One price report |
| PUT | `/prices/<id>` | Replace a price report (same body as POST) |
| DELETE | `/prices/<id>` | Delete a price report |
| POST | `/shopping-plan` | Build the cheapest shopping plan (below) |

### POST /shopping-plan

Request:

```json
{
  "products": ["Milk", "Eggs", "Bread"],
  "stores": ["Walmart", "Aldi"],
  "max_stores": 1
}
```

- `products` (required): the grocery list
- `stores` (optional): stores you're willing to visit; all stores if left out
- `max_stores` (optional): most stores you want to visit

Response:

```json
{
  "stores": [
    {"store_name": "Aldi", "items": [{"product_name": "Milk", "price": 3.69}], "subtotal": 3.69}
  ],
  "total": 3.69,
  "unavailable": ["Unicorn"],
  "best_single_store": {"store_name": "Aldi", "total": 3.69},
  "savings": 0.0
}
```

- `unavailable`: items no chosen store carries (or that aren't in the database)
- `best_single_store`: the cheapest single allowed store that carries every planned item (`null` if none does)
- `savings`: how much the plan saves compared with `best_single_store`

---

## 📌 MVP Status

- [x] Store price data
- [x] Accept grocery list, optionally limited to chosen stores and a maximum number of stores
- [x] Return cheapest shopping plan with savings
- [ ] Frontend
- [ ] Receipt submission (crowdsourcing)
