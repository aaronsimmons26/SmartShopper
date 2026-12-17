# Smart Shopper

Smart Shopper finds the cheapest way to buy your grocery list across several stores.

You choose which stores you're willing to visit and enter your list. Smart Shopper looks up each store's prices and tells you what to buy where, what it costs in total, and how much you save compared with doing all your shopping at one store.

## Example

Request:

```http
POST /shopping-plan
Content-Type: application/json

{
  "products": ["Milk", "Eggs", "Bread"],
  "stores": ["Walmart", "Aldi", "Publix"]
}
```

Response:

```json
{
  "stores": [
    {
      "store_name": "Aldi",
      "items": [{ "product_name": "Milk", "price": 3.69 }],
      "subtotal": 3.69
    },
    {
      "store_name": "Walmart",
      "items": [
        { "product_name": "Eggs", "price": 2.5 },
        { "product_name": "Bread", "price": 1.8 }
      ],
      "subtotal": 4.3
    }
  ],
  "total": 7.99,
  "unavailable": [],
  "best_single_store": { "store_name": "Walmart", "total": 8.19 },
  "savings": 0.2
}
```

You can also pass `"max_stores": 1` if you'd rather make fewer trips, and Smart Shopper will find the best plan within that limit.

## Features

- Cheapest store for each item on your list, grouped by store with subtotals
- Savings compared with the cheapest single store
- Optional limit on how many stores to visit
- Items that none of your stores carry are listed as unavailable instead of failing the request
- Full create, read, update and delete API for price data
- Multiple price reports per item: the newest report counts, ready for crowdsourced prices

## Tech stack

Python, Flask and SQLite.

## Getting started

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed_data.py   # optional: random prices for 50 products at 3 stores
python run.py
```

The API runs at `http://localhost:5001` (not 5000, which macOS's AirPlay Receiver uses). Run the tests with:

```bash
python -m unittest discover tests
```

## Project layout

| Path | What's there |
|---|---|
| [`backend/`](backend/) | The Flask API. Its [README](backend/README.md) documents every endpoint. |
| [`VISION.md`](VISION.md) | The mission, the MVP scope and the database design. |
| `frontend/` | Not built yet. |

## Status

The MVP backend is complete. Not built yet:

- A web frontend
- Receipt submission, so shoppers can crowdsource prices
