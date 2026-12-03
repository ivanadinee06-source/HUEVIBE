
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.services import PaymentService
from core.storage import StorageManager

class TestPaymentService:

    def __init__(self):
        self.storage = StorageManager(data_dir="tests/test_data")
        self.storage._write_rows("payments.csv", [])

        self.service = PaymentService(
            data_dir="tests/test_data"
        )

    def test_create_payment(self):
        payment = self.service.create_payment(
            "CHK001",
            "Bank Transfer",
            210000
        )

        print("Pembayaran berhasil dibuat:")
        print("Payment ID:", payment["payment_id"])
        print("Checkout ID:", payment["checkout_id"])
        print("Metode:", payment["payment_method"])
        print("Jumlah:", payment["amount"])
        print("Status:", payment["payment_status"])

    def test_get_payment(self):
        payment = self.service.get_payment("CHK001")

        print("\nData pembayaran ditemukan:")
        print(payment)

    def test_update_payment_status(self):
        result = self.service.update_payment_status(
            "CHK001",
            "Berhasil"
        )

        print("\nUpdate status:", result)

        payment = self.service.get_payment("CHK001")
        print("Status terbaru:", payment["payment_status"])

    def test_duplicate_payment(self):
        try:
            self.service.create_payment(
                "CHK001",
                "QRIS",
                210000
            )
        except Exception as error:
            print("\nValidasi pembayaran ganda:", error)

if __name__ == "__main__":
    test = TestPaymentService()

    test.test_create_payment()
    test.test_get_payment()
    test.test_update_payment_status()
    test.test_duplicate_payment()
    