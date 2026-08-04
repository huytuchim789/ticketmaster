from dataclasses import dataclass


@dataclass(frozen=True)
class CheckoutResult:
    """Outcome of starting/continuing a payment checkout (no transport types)."""

    payment_intent_id: str
    client_secret: str
