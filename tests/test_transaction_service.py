
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.services import CartService, TransactionService
from core.storage import StorageManager


class TestTransactionService:

    def __init__(self):
        self.storage = StorageManager(data_dir="tests/test_data")

        self.storage._write_rows("carts.csv", [])
        self.storage._write_rows("products.csv", [])
        self.storage._write_rows("transactions.csv", [])
        self.storage._write_rows("transaction_details.csv", [])

        self.cart_service = CartService(
            data_dir="tests/test_data"
        )

        self.service = TransactionService(
            data_dir="tests/test_data"
        )

        self.storage.append(
            "products.csv",
            {
                "product_id": "PRD001",
                "seller_id": "SEL001",
                "product_name": "Oversized Shirt",
                "category": "Clothing",
                "brand": "Local Brand",
                "size": "L",
                "condition": "Good",
                "description": "Kondisi masih bagus",
                "price": 65000,
                "stock": 5,
                "status": "Available",
                "image_path": ""
            }
        )

        self.storage.append(
            "products.csv",
            {
                "product_id": "PRD002",
                "seller_id": "SEL002",
                "product_name": "Vintage Bag",
                "category": "Bags",
                "brand": "Local Brand",
                "size": "All Size",
                "condition": "Excellent",
                "description": "Tas vintage",
                "price": 80000,
                "stock": 3,
                "status": "Available",
                "image_path": ""
            }
        )

    def test_checkout(self):
        self.cart_service.add_to_cart(
            "BUY001", "PRD001", 2
        )

        self.cart_service.add_to_cart(
            "BUY001", "PRD002", 1
        )

        result = self.service.checkout(
            "BUY001",
            "Bandar Lampung"
        )

        print("Checkout berhasil:", result["checkout_id"])
        print("Jumlah transaksi:", len(result["transaction_ids"]))
        print("Total checkout:", result["total_amount"])

    def test_get_transactions(self):
        transactions = self.service.get_transactions(
            "BUY001"
        )

        print("Jumlah transaksi pembeli:", len(transactions))

        for transaction in transactions:
            print(
                transaction["seller_id"],
                transaction["total_amount"],
                transaction["order_status"]
            )

    def test_get_transaction_details(self):
        transactions = self.service.get_transactions(
            "BUY001"
        )

        print("Detail transaksi:")

        for transaction in transactions:
            details = self.service.get_transaction_details(
                transaction["transaction_id"]
            )

            for detail in details:
                print(
                    detail["product_name"],
                    detail["quantity"],
                    detail["subtotal"]
                )

    def test_check_stock(self):
        products = self.storage.read_all("products.csv")

        print("Sisa stok produk:")

        for product in products:
            print(
                product["product_name"],
                product["stock"]
            )

    def test_check_cart(self):
        cart = self.cart_service.get_cart("BUY001")

        print("Sisa isi keranjang:", len(cart))


if __name__ == "__main__":
    test = TestTransactionService()

    test.test_checkout()
    test.test_get_transactions()
    test.test_get_transaction_details()
    test.test_check_stock()
    test.test_check_cart()
