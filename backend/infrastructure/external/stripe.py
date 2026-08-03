from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import stripe

from infrastructure.config import settings


class StripeError(Exception):
    pass


class _StripeError(StripeError):
    def __init__(self, message: str, *, status_code: int = 400) -> None:
        self.status_code = status_code
        super().__init__(message)


@dataclass
class StripeClient:
    api_key: str = settings.stripe_api_key
    base_url: str = settings.stripe_api_base

    def __post_init__(self) -> None:
        stripe.api_key = self.api_key
        stripe.api_base = self.base_url

    @staticmethod
    def _wrap(call: Any, *args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            result = call(*args, **kwargs)
        except stripe.error.StripeError as exc:
            raise _StripeError(
                str(exc.user_message or exc), status_code=getattr(exc, "http_status", 400)
            ) from exc
        return result.to_dict() if isinstance(result, stripe.StripeObject) else result

    def create_payment_intent(
        self,
        amount: int,
        currency: str,
        metadata: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"amount": amount, "currency": currency}
        if metadata:
            params["metadata"] = metadata
        return self._wrap(stripe.PaymentIntent.create, **params)

    def retrieve_payment_intent(self, payment_intent_id: str) -> dict[str, Any]:
        return self._wrap(stripe.PaymentIntent.retrieve, payment_intent_id)

    def verify_webhook(self, payload: bytes, signature: str, secret: str) -> dict[str, Any]:
        try:
            event = stripe.Webhook.construct_event(payload, signature, secret)
        except (stripe.error.SignatureVerificationError, ValueError) as exc:
            raise _StripeError(f"Invalid webhook signature: {exc}", status_code=400) from exc
        return event.to_dict()
