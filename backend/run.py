from flask import Flask, jsonify, request
from flask_cors import CORS

from app.database.db import initialize_database
from app.services.prices import (
    get_all_prices,
    get_price_by_id,
    create_price,
    update_price,
    delete_price
)
from app.services.catalog import get_all_stores, get_all_products
from app.services.optimizer import build_shopping_plan, UnknownStoresError

initialize_database()

app = Flask(__name__)
CORS(app)  # lets a frontend served from another port call this API

def validate_price_data(data):
    """Return an error message if the request body is invalid, otherwise None."""
    if not isinstance(data, dict):
        return 'Request body must be a JSON object'

    for field in ('store_name', 'product_name'):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return f'{field} is required and must be a non-empty string'

    price = data.get('price')
    # bool is a subclass of int in Python, so rule it out explicitly
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        return 'price is required and must be a number'

    if price <= 0:
        return 'price must be greater than 0'

    return None

@app.route('/')
def homepage():
    return jsonify({'message': 'Home'})

@app.route('/stores', methods=['GET'])
def get_stores():
    return jsonify(get_all_stores())

@app.route('/products', methods=['GET'])
def get_products():
    return jsonify(get_all_products())

@app.route('/prices', methods=['GET'])
def get_prices():
    prices = get_all_prices()
    return jsonify(prices)

@app.route('/prices', methods=['POST'])
def add_price():
    data = request.get_json(silent=True)

    error = validate_price_data(data)
    if error:
        return jsonify({'message': error}), 400

    new_price = create_price(
        data['store_name'].strip(),
        data['product_name'].strip(),
        data['price']
    )

    return jsonify(new_price), 201

@app.route('/prices/<int:id>', methods=['GET'])
def get_price(id):
    price = get_price_by_id(id)

    if price is None:
        return jsonify({'message': 'Price not found'}), 404

    return jsonify(price)

@app.route('/prices/<int:id>', methods=['PUT'])
def modify_price(id):
    data = request.get_json(silent=True)

    error = validate_price_data(data)
    if error:
        return jsonify({'message': error}), 400

    price = update_price(
        id,
        data['store_name'].strip(),
        data['product_name'].strip(),
        data['price']
    )

    if price is None:
        return jsonify({'message': 'Price not found'}), 404

    return jsonify(price)

@app.route('/prices/<int:id>', methods=['DELETE'])
def remove_price(id):
    price = delete_price(id)

    if price is False:
        return jsonify({'message': 'Price not found'}), 404

    return jsonify({'message': 'Price deleted successfully'})

def validate_shopping_plan_data(data):
    """Return an error message if the shopping plan request is invalid, otherwise None."""
    if not isinstance(data, dict):
        return 'Request body must be a JSON object'

    products = data.get('products')
    if not isinstance(products, list) or not products:
        return 'products is required and must be a non-empty list'
    if not all(isinstance(name, str) and name.strip() for name in products):
        return 'every product must be a non-empty string'

    stores = data.get('stores')
    if stores is not None:
        if not isinstance(stores, list) or not stores:
            return 'stores must be a non-empty list when given'
        if not all(isinstance(name, str) and name.strip() for name in stores):
            return 'every store must be a non-empty string'

    max_stores = data.get('max_stores')
    if max_stores is not None:
        if isinstance(max_stores, bool) or not isinstance(max_stores, int) or max_stores < 1:
            return 'max_stores must be a whole number of at least 1 when given'

    return None

@app.route('/shopping-plan', methods=['POST'])
def post_shopping_plan():
    data = request.get_json(silent=True)

    error = validate_shopping_plan_data(data)
    if error:
        return jsonify({'message': error}), 400

    try:
        plan = build_shopping_plan(
            data['products'],
            data.get('stores'),
            data.get('max_stores')
        )
    except UnknownStoresError as unknown:
        return jsonify({'message': str(unknown), 'unknown_stores': unknown.names}), 400

    return jsonify(plan)

if __name__ == '__main__':
    # Port 5001, because macOS's AirPlay Receiver already uses port 5000
    app.run(debug=True, port=5001)