
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.services import CartService
from core.storage import StorageManager

class TestCartService:

    def __init__(self):
        self.storage = StorageManager(data_dir="tests/test_data")
        self.storage._write_rows("carts.csv", [])
        self.storage._write_rows("products.csv", [])

        self.service = CartService(data_dir="tests/test_data")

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

    def test_add_to_cart(self):
        result = self.service.add_to_cart(
            "BUY001", "PRD001", 2
        )

        print("Tambah ke keranjang:", result)

    def test_get_cart(self):
        cart = self.service.get_cart("BUY001")

        print("Isi keranjang:")
        for item in cart:
            print(
                item["product_name"],
                item["quantity"],
                item["subtotal"]
            )

    def test_update_quantity(self):
        cart = self.service.get_cart("BUY001")
        cart_id = cart[0]["cart_id"]

        result = self.service.update_quantity(
            "BUY001", cart_id, 3
        )

        print("Ubah jumlah produk:", result)

    def test_remove_from_cart(self):
        cart = self.service.get_cart("BUY001")
        cart_id = cart[0]["cart_id"]

        result = self.service.remove_from_cart(
            "BUY001", cart_id
        )

        print("Hapus dari keranjang:", result)

    def test_clear_cart(self):
        self.service.add_to_cart("BUY001", "PRD001", 1)
        self.service.add_to_cart("BUY001", "PRD002", 1)

        result = self.service.clear_cart("BUY001")

        print("Jumlah produk dihapus:", result)
        print(
            "Sisa keranjang:",
            len(self.service.get_cart("BUY001"))
        )

if __name__ == "__main__":
    test = TestCartService()

    test.test_add_to_cart()
    test.test_get_cart()
    test.test_update_quantity()
    test.test_remove_from_cart()
    test.test_clear_cart()