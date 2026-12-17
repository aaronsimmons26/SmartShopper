from app.database.db import get_connection

# Read-only lists of stores and products, used by a frontend to fill its pickers.

def get_all_stores():
    conn = get_connection()
    rows = conn.execute("SELECT id, name FROM stores ORDER BY name").fetchall()
    conn.close()

    return [{'id': row['id'], 'name': row['name']} for row in rows]

def get_all_products():
    conn = get_connection()
    rows = conn.execute("SELECT id, name FROM products ORDER BY name").fetchall()
    conn.close()

    return [{'id': row['id'], 'name': row['name']} for row in rows]
