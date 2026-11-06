from datetime import datetime
import hashlib
import hmac
from config import Config


def make_delivery_signature(delivery_id: int) -> str:
    message = str(delivery_id).encode("utf-8")
    return hmac.new(Config.DELIVERY_QR_SECRET.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_delivery_signature(delivery_id: int, signature: str) -> bool:
    return hmac.compare_digest(make_delivery_signature(delivery_id), signature)


def nightly_schedule():
    """Scheduling policy must be aligned with the missing report before activation."""
    return {"status": "not_configured", "generated_at": datetime.utcnow().isoformat()}
