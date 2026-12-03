import uuid
import hashlib
import secrets

from core.storage import StorageManager
from core.models import User, Product, Transaction
from core.validation import DataValidator, ValidationError
from core.algorithms import SearchSortEngine
from datetime import datetime

class UserService:

    def __init__(self):
        self.storage = StorageManager()

    @staticmethod
    def hash_password(password):
        salt = secrets.token_hex(16)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            600000
        ).hex()

        return f"{salt}${password_hash}"

    @staticmethod
    def verify_password(password, stored_password):
        try:
            salt, saved_hash = stored_password.split("$")

            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                600000
            ).hex()

            return secrets.compare_digest(
                password_hash,
                saved_hash
            )

        except ValueError:
            return False

    def get_all_users(self):
        return self.storage.read_all("users.csv")

    def find_by_username(self, username):
        users = self.get_all_users()

        for user in users:
            if user["username"].lower() == username.lower():
                return user

        return None

    def register_user(self, user):
        DataValidator.validate_user(user)

        existing_user = self.find_by_username(user.username)

        if existing_user:
            raise ValidationError(
                "Username sudah digunakan."
            )

        user_data = user.to_dict()

        user_data["password"] = self.hash_password(
            user.password
        )

        self.storage.append("users.csv", user_data)

        return True

    def login(self, username, password):
        user = self.find_by_username(username)

        if user is None:
            return None

        if user["status"] != "Active":
            return None

        if not self.verify_password(
            password,
            user["password"]
        ):
            return None

        return user


class ProductService:

    def __init__(self):
        self.storage = StorageManager()

    def get_all_products(self):
        return self.storage.read_all("products.csv")

    def get_available_products(self):
        products = self.get_all_products()

        return [
            product for product in products
            if product["status"] == "Available"
            and int(product["stock"]) > 0
        ]

    def get_products_by_seller(self, seller_id):
        products = self.get_all_products()

        return [
            product for product in products
            if product["seller_id"] == seller_id
        ]

    def find_product(self, product_id):
        products = self.get_all_products()

        for product in products:
            if product["product_id"] == product_id:
                return product

        return None

    def add_product(self, product):
        DataValidator.validate_product(product)

        if self.find_product(product.product_id):
            raise ValidationError(
                "ID produk sudah digunakan."
            )

        product_data = product.to_dict()

        self.storage.append(
            "products.csv",
            product_data
        )

        return True

    def update_product(self, product_id, updates):
        product = self.find_product(product_id)

        if product is None:
            return False

        allowed_fields = [
            "product_name", "category", "brand",
            "size", "condition", "description",
            "price", "stock", "status", "image_path"
        ]

        for field in updates:
            if field not in allowed_fields:
                raise ValidationError(
                    f"Kolom {field} tidak boleh diubah."
                )

        updated_data = product.copy()
        updated_data.update(updates)

        updated_product = Product(
            product_id=updated_data["product_id"],
            seller_id=updated_data["seller_id"],
            product_name=updated_data["product_name"],
            category=updated_data["category"],
            brand=updated_data["brand"],
            size=updated_data["size"],
            condition=updated_data["condition"],
            description=updated_data["description"],
            price=int(updated_data["price"]),
            stock=int(updated_data["stock"]),
            status=updated_data["status"],
            image_path=updated_data["image_path"]
        )

        DataValidator.validate_product(updated_product)

        return self.storage.update(
            "products.csv",
            "product_id",
            product_id,
            updated_data
        )

    def delete_product(self, product_id):
        return self.storage.delete(
            "products.csv",
            "product_id",
            product_id
        )

    def search_products(self, keyword):
        products = self.get_available_products()

        keyword = keyword.lower()

        return [
            product for product in products
            if keyword in product["product_name"].lower()
            or keyword in product["brand"].lower()
        ]

    def sort_products_by_price(self, reverse=False):
        products = self.get_available_products()

        for product in products:
            product["price"] = int(product["price"])

        return SearchSortEngine.merge_sort(
            products,
            "price",
            reverse
        )


class CartService:

    def __init__(self, data_dir=None):
        self.storage = StorageManager(data_dir=data_dir)

    def get_cart(self, buyer_id):
        carts = self.storage.read_all("carts.csv")
        products = self.storage.read_all("products.csv")

        result = []

        for cart in carts:
            if cart["buyer_id"] != buyer_id:
                continue

            for product in products:
                if product["product_id"] == cart["product_id"]:
                    item = cart.copy()
                    item["product_name"] = product["product_name"]
                    item["price"] = int(product["price"])
                    item["subtotal"] = (
                        int(product["price"]) * int(cart["quantity"])
                    )

                    result.append(item)
                    break

        return result

    def add_to_cart(self, buyer_id, product_id, quantity=1):
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValidationError(
                "Jumlah produk harus lebih dari nol."
            )

        products = self.storage.read_all("products.csv")

        product = None

        for item in products:
            if item["product_id"] == product_id:
                product = item
                break

        if product is None:
            raise ValidationError("Produk tidak ditemukan.")

        if product["status"] != "Available":
            raise ValidationError("Produk tidak tersedia.")

        if quantity > int(product["stock"]):
            raise ValidationError("Stok produk tidak mencukupi.")

        carts = self.storage.read_all("carts.csv")

        for cart in carts:
            if (
                cart["buyer_id"] == buyer_id
                and cart["product_id"] == product_id
            ):
                new_quantity = int(cart["quantity"]) + quantity

                if new_quantity > int(product["stock"]):
                    raise ValidationError(
                        "Jumlah produk melebihi stok tersedia."
                    )

                return self.storage.update(
                    "carts.csv",
                    "cart_id",
                    cart["cart_id"],
                    {"quantity": new_quantity}
                )

        cart_id = "CRT" + uuid.uuid4().hex[:8].upper()

        self.storage.append(
            "carts.csv",
            {
                "cart_id": cart_id,
                "buyer_id": buyer_id,
                "product_id": product_id,
                "quantity": quantity
            }
        )

        return True

    def update_quantity(self, buyer_id, cart_id, quantity):
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValidationError(
                "Jumlah produk harus lebih dari nol."
            )

        carts = self.storage.read_all("carts.csv")
        products = self.storage.read_all("products.csv")

        cart = None

        for item in carts:
            if (
                item["cart_id"] == cart_id
                and item["buyer_id"] == buyer_id
            ):
                cart = item
                break

        if cart is None:
            return False

        product = None

        for item in products:
            if item["product_id"] == cart["product_id"]:
                product = item
                break

        if product is None:
            raise ValidationError("Produk tidak ditemukan.")

        if product["status"] != "Available":
            raise ValidationError("Produk tidak tersedia.")

        if quantity > int(product["stock"]):
            raise ValidationError("Stok produk tidak mencukupi.")

        return self.storage.update(
            "carts.csv",
            "cart_id",
            cart_id,
            {"quantity": quantity}
        )

    def remove_from_cart(self, buyer_id, cart_id):
        carts = self.storage.read_all("carts.csv")

        for cart in carts:
            if (
                cart["cart_id"] == cart_id
                and cart["buyer_id"] == buyer_id
            ):
                return self.storage.delete(
                    "carts.csv",
                    "cart_id",
                    cart_id
                )

        return False

    def clear_cart(self, buyer_id):
        carts = self.storage.read_all("carts.csv")
        deleted_count = 0

        for cart in carts:
            if cart["buyer_id"] == buyer_id:
                deleted = self.storage.delete(
                    "carts.csv",
                    "cart_id",
                    cart["cart_id"]
                )

                if deleted:
                    deleted_count += 1

        return deleted_count

class TransactionService:

    def __init__(self, data_dir=None):
        self.storage = StorageManager(data_dir=data_dir)

    def checkout(self, buyer_id, shipping_address):
        if not buyer_id or not shipping_address.strip():
            raise ValidationError(
                "ID pembeli dan alamat pengiriman harus diisi."
            )

        carts = self.storage.read_all("carts.csv")
        products = self.storage.read_all("products.csv")

        buyer_carts = [
            cart for cart in carts
            if cart["buyer_id"] == buyer_id
        ]

        if not buyer_carts:
            raise ValidationError("Keranjang masih kosong.")

        product_map = {
            product["product_id"]: product
            for product in products
        }

        seller_orders = {}
        required_quantities = {}

        for cart in buyer_carts:
            product = product_map.get(cart["product_id"])

            if product is None:
                raise ValidationError("Produk tidak ditemukan.")

            if product["status"] != "Available":
                raise ValidationError(
                    f"Produk {product['product_name']} tidak tersedia."
                )

            quantity = int(cart["quantity"])
            stock = int(product["stock"])

            required_quantities[product["product_id"]] = (
                required_quantities.get(product["product_id"], 0)
                + quantity
            )

            seller_id = product["seller_id"]

            if seller_id not in seller_orders:
                seller_orders[seller_id] = []

            seller_orders[seller_id].append({
                "product": product,
                "quantity": quantity
            })

        for product_id, quantity in required_quantities.items():
            product = product_map[product_id]

            if quantity > int(product["stock"]):
                raise ValidationError(
                    f"Stok {product['product_name']} tidak mencukupi."
                )

        checkout_id = "CHK" + uuid.uuid4().hex[:8].upper()
        order_date = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        transaction_ids = []
        checkout_total = 0

        for seller_id, items in seller_orders.items():
            transaction_id = "TRX" + uuid.uuid4().hex[:8].upper()
            total_amount = sum(
                item["quantity"] * int(item["product"]["price"])
                for item in items
            )

            transaction = Transaction(
                transaction_id=transaction_id,
                checkout_id=checkout_id,
                buyer_id=buyer_id,
                seller_id=seller_id,
                order_date=order_date,
                total_amount=total_amount,
                shipping_address=shipping_address,
                order_status="Menunggu Konfirmasi"
            )

            DataValidator.validate_transaction(transaction)

            self.storage.append(
                "transactions.csv",
                transaction.to_dict()
            )

            for item in items:
                product = item["product"]
                quantity = item["quantity"]
                price = int(product["price"])
                subtotal = price * quantity

                self.storage.append(
                    "transaction_details.csv",
                    {
                        "detail_id": (
                            "DTL" + uuid.uuid4().hex[:8].upper()
                        ),
                        "transaction_id": transaction_id,
                        "product_id": product["product_id"],
                        "product_name": product["product_name"],
                        "quantity": quantity,
                        "price": price,
                        "subtotal": subtotal
                    }
                )

                remaining_stock = (
                    int(product["stock"]) - quantity
                )

                new_status = (
                    "Sold" if remaining_stock == 0
                    else product["status"]
                )

                self.storage.update(
                    "products.csv",
                    "product_id",
                    product["product_id"],
                    {
                        "stock": remaining_stock,
                        "status": new_status
                    }
                )

            transaction_ids.append(transaction_id)
            checkout_total += total_amount

        for cart in buyer_carts:
            self.storage.delete(
                "carts.csv",
                "cart_id",
                cart["cart_id"]
            )

        return {
            "checkout_id": checkout_id,
            "transaction_ids": transaction_ids,
            "total_amount": checkout_total
        }

    def get_transactions(self, buyer_id):
        transactions = self.storage.read_all(
            "transactions.csv"
        )

        return [
            transaction for transaction in transactions
            if transaction["buyer_id"] == buyer_id
        ]

    def get_transaction_details(self, transaction_id):
        details = self.storage.read_all(
            "transaction_details.csv"
        )

        return [
            detail for detail in details
            if detail["transaction_id"] == transaction_id
        ]

    
class PaymentService:

    PAYMENT_METHODS = [
        "Bank Transfer",
        "E-Wallet",
        "QRIS"
    ]

    PAYMENT_STATUSES = [
        "Menunggu Pembayaran",
        "Berhasil",
        "Gagal"
    ]

    def __init__(self, data_dir=None):
        self.storage = StorageManager(data_dir=data_dir)

    def create_payment(self, checkout_id, payment_method, amount):
        if not checkout_id:
            raise ValidationError("Checkout ID harus diisi.")

        if payment_method not in self.PAYMENT_METHODS:
            raise ValidationError("Metode pembayaran tidak valid.")

        if int(amount) <= 0:
            raise ValidationError("Jumlah pembayaran harus lebih dari nol.")

        payments = self.storage.read_all("payments.csv")

        existing_payment = [
            payment for payment in payments
            if payment["checkout_id"] == checkout_id
        ]

        if existing_payment:
            raise ValidationError(
                "Pembayaran untuk checkout ini sudah dibuat."
            )

        payment_id = "PAY" + uuid.uuid4().hex[:8].upper()

        payment = {
            "payment_id": payment_id,
            "checkout_id": checkout_id,
            "payment_method": payment_method,
            "payment_date": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "amount": int(amount),
            "payment_status": "Menunggu Pembayaran"
        }

        self.storage.append("payments.csv", payment)

        return payment

    def get_payment(self, checkout_id):
        payments = self.storage.read_all("payments.csv")

        for payment in payments:
            if payment["checkout_id"] == checkout_id:
                return payment

        return None

    def update_payment_status(self, checkout_id, status):
        if status not in self.PAYMENT_STATUSES:
            raise ValidationError("Status pembayaran tidak valid.")

        payments = self.storage.read_all("payments.csv")

        for payment in payments:
            if payment["checkout_id"] == checkout_id:
                return self.storage.update(
                    "payments.csv",
                    "checkout_id",
                    checkout_id,
                    {"payment_status": status}
                )

        raise ValidationError("Data pembayaran tidak ditemukan.")