import os
import tempfile
import unittest

import app.database.db as db

# Point the app at a throwaway database before run.py is imported,
# so tests never touch the real smartshopper.db.
_tmp_dir = tempfile.TemporaryDirectory()
db.DATABASE = os.path.join(_tmp_dir.name, 'bootstrap.db')

from run import app  # noqa: E402
from app.services.prices import create_price  # noqa: E402


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        # A fresh, empty database for every test
        self.db_path = os.path.join(_tmp_dir.name, f'{self.id()}.db')
        db.DATABASE = self.db_path
        db.initialize_database()
        self.client = app.test_client()

    def tearDown(self):
        os.remove(self.db_path)

    def seed(self):
        prices = {
            'Walmart': {'Milk': 3.89, 'Eggs': 2.50, 'Bread': 1.80},
            'Aldi':    {'Milk': 3.69, 'Eggs': 2.90, 'Bread': 2.10},
            'Publix':  {'Milk': 4.49, 'Eggs': 3.20},  # Publix has no bread
        }
        for store, items in prices.items():
            for product, price in items.items():
                create_price(store, product, price)


class PriceTests(ApiTestCase):
    def test_create_and_get_price(self):
        response = self.client.post('/prices', json={'store_name': 'Aldi', 'product_name': 'Milk', 'price': 3.5})
        self.assertEqual(response.status_code, 201)
        price_id = response.get_json()['id']

        response = self.client.get(f'/prices/{price_id}')
        self.assertEqual(response.get_json()['product_name'], 'Milk')

    def test_invalid_price_rejected(self):
        response = self.client.post('/prices', json={'store_name': 'Aldi', 'product_name': 'Milk', 'price': -1})
        self.assertEqual(response.status_code, 400)

    def test_names_are_case_insensitive(self):
        create_price('Aldi', 'Milk', 3.5)
        create_price('ALDI', 'milk', 3.0)
        self.assertEqual(len(self.client.get('/stores').get_json()), 1)
        self.assertEqual(len(self.client.get('/products').get_json()), 1)

    def test_update_and_delete(self):
        price_id = create_price('Aldi', 'Milk', 3.5)['id']

        response = self.client.put(f'/prices/{price_id}', json={'store_name': 'Aldi', 'product_name': 'Milk', 'price': 4})
        self.assertEqual(response.get_json()['price'], 4)

        self.assertEqual(self.client.delete(f'/prices/{price_id}').status_code, 200)
        self.assertEqual(self.client.get(f'/prices/{price_id}').status_code, 404)


class CatalogTests(ApiTestCase):
    def test_lists_stores_and_products(self):
        self.seed()
        stores = [s['name'] for s in self.client.get('/stores').get_json()]
        products = [p['name'] for p in self.client.get('/products').get_json()]
        self.assertEqual(stores, ['Aldi', 'Publix', 'Walmart'])
        self.assertEqual(products, ['Bread', 'Eggs', 'Milk'])


class ShoppingPlanTests(ApiTestCase):
    def plan(self, **body):
        return self.client.post('/shopping-plan', json=body)

    def test_cheapest_store_per_item(self):
        self.seed()
        result = self.plan(products=['Milk', 'Eggs', 'Bread']).get_json()

        where = {item['product_name']: s['store_name'] for s in result['stores'] for item in s['items']}
        self.assertEqual(where, {'Milk': 'Aldi', 'Eggs': 'Walmart', 'Bread': 'Walmart'})
        self.assertEqual(result['total'], 7.99)
        # Walmart alone: 3.89 + 2.50 + 1.80 = 8.19
        self.assertEqual(result['best_single_store'], {'store_name': 'Walmart', 'total': 8.19})
        self.assertEqual(result['savings'], 0.2)
        self.assertEqual(result['unavailable'], [])

    def test_unknown_and_uncarried_items_are_unavailable(self):
        self.seed()
        result = self.plan(products=['Milk', 'Bread', 'Unicorn'], stores=['Publix']).get_json()
        self.assertEqual(result['unavailable'], ['Bread', 'Unicorn'])
        self.assertEqual(result['total'], 4.49)

    def test_store_filter_and_case(self):
        self.seed()
        result = self.plan(products=['milk'], stores=['publix', 'WALMART']).get_json()
        self.assertEqual(result['stores'][0]['store_name'], 'Walmart')
        self.assertEqual(result['stores'][0]['items'][0]['product_name'], 'Milk')

    def test_max_stores_limits_plan(self):
        self.seed()
        result = self.plan(products=['Milk', 'Eggs', 'Bread'], max_stores=1).get_json()
        self.assertEqual(len(result['stores']), 1)
        self.assertEqual(result['stores'][0]['store_name'], 'Walmart')
        self.assertEqual(result['total'], 8.19)

    def test_max_stores_prefers_covering_more_items(self):
        self.seed()
        # Publix carries no bread, so the 1-store plan must pick Aldi to cover both items
        result = self.plan(products=['Milk', 'Bread'], stores=['Publix', 'Aldi'], max_stores=1).get_json()
        self.assertEqual(result['stores'][0]['store_name'], 'Aldi')
        self.assertEqual(result['unavailable'], [])

    def test_newest_price_wins(self):
        create_price('Aldi', 'Milk', 3.00)
        create_price('Aldi', 'Milk', 5.00)  # newer report
        result = self.plan(products=['Milk']).get_json()
        self.assertEqual(result['total'], 5.00)

    def test_validation(self):
        self.assertEqual(self.plan().status_code, 400)
        self.assertEqual(self.plan(products=[]).status_code, 400)
        self.assertEqual(self.plan(products=['Milk'], max_stores=0).status_code, 400)
        self.assertEqual(self.plan(products=['Milk'], max_stores=True).status_code, 400)
        self.assertEqual(self.plan(products=['Milk'], stores='Aldi').status_code, 400)

    def test_unknown_store_rejected(self):
        self.seed()
        response = self.plan(products=['Milk'], stores=['Target'])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['unknown_stores'], ['Target'])


if __name__ == '__main__':
    unittest.main()
