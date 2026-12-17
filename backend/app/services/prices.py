from app.database.db import get_connection
import datetime as dt

def get_all_prices():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            prices.id,
            stores.name AS store_name,
            products.name AS product_name,
            prices.price,
            prices.last_updated
        FROM prices
        
        JOIN stores
        ON prices.store_id = stores.id
        
        JOIN products
        On prices.product_id = products.id

        ORDER BY prices.id
    """)

    rows = cursor.fetchall()

    conn.close()

    return [
        {
            'id': row['id'],
            'store_name': row['store_name'],
            'product_name': row['product_name'],
            'price': row['price'],
            'last_updated': row['last_updated']
        }
        for row in rows
    ]

def get_price_by_id(id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            prices.id,
            stores.name AS store_name,
            products.name AS product_name,
            prices.price,
            prices.last_updated
        FROM prices

        JOIN stores
        ON prices.store_id = stores.id

        JOIN products
        ON prices.product_id = products.id

        WHERE prices.id = ?
    """, (id,))

    query = cursor.fetchone()

    conn.close()

    if query is None:
        return None

    return {
        'id': query['id'],
        'store_name': query['store_name'],
        'product_name': query['product_name'],
        'price': query['price'],
        'last_updated': query['last_updated']
    }

def get_or_create_store(store_name):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM stores WHERE name = ? COLLATE NOCASE", (store_name,))

    query = cursor.fetchone()

    if query is None:
        cursor.execute("""
        INSERT INTO stores (name)
        VALUES (?)
        """, (store_name,))

        conn.commit()
        new_id = cursor.lastrowid
        conn.close()

        return new_id

    store_id = query['id']
    conn.close()

    return store_id

def get_or_create_product(product_name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM products WHERE name = ? COLLATE NOCASE", (product_name,))

    query = cursor.fetchone()

    if query is None:
        cursor.execute("""
        INSERT INTO products (name)
        VALUES (?)
        """, (product_name,))

        conn.commit()
        new_id = cursor.lastrowid
        conn.close()

        return new_id

    product_id = query['id']
    conn.close()

    return product_id


def create_price(store_name, product_name, price):
    store_id = get_or_create_store(store_name)
    product_id = get_or_create_product(product_name)
    now = dt.datetime.now().isoformat()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO prices (store_id, product_id, price, last_updated)
    VALUES (?, ?, ?, ?)
    """, (store_id, product_id, price, now))

    new_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return get_price_by_id(new_id)

def update_price(id, store_name, product_name, price):
    # Check first so a missing id doesn't create stores or products as a side effect
    if get_price_by_id(id) is None:
        return None

    now = dt.datetime.now().isoformat()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE prices
    SET store_id = ?, product_id = ?, price = ?, last_updated = ?
    WHERE id = ?
    """, (get_or_create_store(store_name), get_or_create_product(product_name), price, now, id))

    updated = cursor.rowcount > 0

    conn.commit()
    conn.close()

    if not updated:
        return None

    return get_price_by_id(id)

def delete_price(id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    DELETE FROM prices
    WHERE id = ?
    """, (id,))

    updated = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return updated
