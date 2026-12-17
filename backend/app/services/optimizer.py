from itertools import combinations

from app.database.db import get_connection

# Builds the cheapest shopping plan for a grocery list.
#
# How it works:
# 1. Look up the current price (the newest report) of every listed product at every allowed store.
# 2. Pick which stores to visit. With no limit, that's simply every store that is cheapest for
#    at least one item. With max_stores, every group of up to max_stores stores is tried and the
#    one that covers the most items for the least money wins. Store counts are small, so trying
#    every group is fast; it would need a smarter search with hundreds of stores.
# 3. Send each item to the cheapest of the chosen stores.
# 4. Compare against the cheapest single store that carries every planned item, to show savings.


class UnknownStoresError(ValueError):
    def __init__(self, names):
        self.names = names
        super().__init__(f"Unknown stores: {', '.join(names)}")


def _dedupe(names):
    """Strip names and drop repeats (ignoring case), keeping the user's order."""
    seen = set()
    result = []
    for name in names:
        name = name.strip()
        if name.lower() not in seen:
            seen.add(name.lower())
            result.append(name)
    return result


def _resolve_stores(cursor, store_names):
    """Return {store_id: store_name} for the allowed stores (all stores when store_names is None)."""
    cursor.execute("SELECT id, name FROM stores")
    all_stores = {row['name'].lower(): (row['id'], row['name']) for row in cursor.fetchall()}

    if store_names is None:
        return {store_id: name for store_id, name in all_stores.values()}

    unknown = [name for name in store_names if name.lower() not in all_stores]
    if unknown:
        raise UnknownStoresError(unknown)

    return {all_stores[name.lower()][0]: all_stores[name.lower()][1] for name in store_names}


def _current_prices(cursor, product_names, store_ids):
    """Return {product_name: {store_id: price}} using the newest price report per store and product."""
    if not product_names or not store_ids:
        return {}

    product_marks = ','.join('?' * len(product_names))
    store_marks = ','.join('?' * len(store_ids))

    cursor.execute(f"""
        SELECT product_name, store_id, price
        FROM (
            SELECT
                products.name AS product_name,
                prices.store_id,
                prices.price,
                ROW_NUMBER() OVER (
                    PARTITION BY prices.store_id, prices.product_id
                    ORDER BY prices.last_updated DESC, prices.id DESC
                ) AS newest_first
            FROM prices
            JOIN products ON products.id = prices.product_id
            WHERE products.name COLLATE NOCASE IN ({product_marks})
              AND prices.store_id IN ({store_marks})
        )
        WHERE newest_first = 1
    """, (*product_names, *store_ids))

    prices = {}
    for row in cursor.fetchall():
        prices.setdefault(row['product_name'], {})[row['store_id']] = row['price']
    return prices


def _assign(prices, store_ids):
    """Send each product to its cheapest store among store_ids. Returns ({product: (store_id, price)}, total)."""
    assignment = {}
    for product, offers in prices.items():
        available = [(price, store_id) for store_id, price in offers.items() if store_id in store_ids]
        if available:
            price, store_id = min(available)
            assignment[product] = (store_id, price)
    total = sum(price for _, price in assignment.values())
    return assignment, total


def _choose_stores(prices, store_ids, max_stores):
    """Pick the group of stores to shop at: most items covered first, then lowest cost, then fewest stores."""
    if max_stores is None or max_stores >= len(store_ids):
        return set(store_ids)

    best_key, best_group = None, set()
    for size in range(1, max_stores + 1):
        for group in combinations(sorted(store_ids), size):
            assignment, total = _assign(prices, set(group))
            key = (-len(assignment), round(total, 2), size)
            if best_key is None or key < best_key:
                best_key, best_group = key, set(group)
    return best_group


def build_shopping_plan(product_names, store_names=None, max_stores=None):
    """
    product_names: grocery list, e.g. ["Milk", "Eggs"]
    store_names:   stores the user is willing to visit; None means all stores
    max_stores:    most stores the user wants to visit; None means no limit
    Raises UnknownStoresError if a store name isn't in the database.
    """
    product_names = _dedupe(product_names)
    if store_names is not None:
        store_names = _dedupe(store_names)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        stores = _resolve_stores(cursor, store_names)
        prices = _current_prices(cursor, product_names, list(stores))
    finally:
        conn.close()

    chosen = _choose_stores(prices, list(stores), max_stores)
    assignment, total = _assign(prices, chosen)

    # Group the plan by store, in the order the user listed the items
    by_store = {}
    found = {name.lower(): name for name in prices}
    for requested in product_names:
        product = found.get(requested.lower())
        if product in assignment:
            store_id, price = assignment[product]
            by_store.setdefault(store_id, []).append({'product_name': product, 'price': price})

    plan_stores = [
        {
            'store_name': stores[store_id],
            'items': items,
            'subtotal': round(sum(item['price'] for item in items), 2),
        }
        for store_id, items in sorted(by_store.items(), key=lambda entry: stores[entry[0]])
    ]

    unavailable = [
        name for name in product_names
        if found.get(name.lower()) not in assignment
    ]

    # Cheapest single allowed store that carries every item in the plan
    best_single = None
    if assignment:
        for store_id, store_name in stores.items():
            if all(store_id in prices[product] for product in assignment):
                single_total = round(sum(prices[product][store_id] for product in assignment), 2)
                if best_single is None or single_total < best_single['total']:
                    best_single = {'store_name': store_name, 'total': single_total}

    total = round(total, 2)

    return {
        'stores': plan_stores,
        'total': total,
        'unavailable': unavailable,
        'best_single_store': best_single,
        'savings': round(best_single['total'] - total, 2) if best_single else None,
    }
