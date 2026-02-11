from datetime import datetime


class FiscalService:
    """
    Stub integration for fiscalization provider.
    Replace with real integration (e.g., Checkbox, Вчасно.Каса) by implementing API call.
    """

    @staticmethod
    def fiscalize(receipt_id: int, total: float) -> str:
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        return f"FISCAL-{receipt_id}-{int(total * 100)}-{timestamp}"
