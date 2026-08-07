from typing import Any, Protocol


class PaymentGateway(Protocol):
    """Port for payment-intent creation and verification. Implemented by the
    Stripe client in infrastructure."""

    def create_payment_intent(
        self,
        amount: int,
        currency: str,
        metadata: dict[str, str] | None = None,
    ) -> dict[str, Any]: ...

    def retrieve_payment_intent(self, payment_intent_id: str) -> dict[str, Any]: ...

    def verify_webhook(self, payload: bytes, signature: str, secret: str) -> dict[str, Any]: ...
