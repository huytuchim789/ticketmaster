from collections.abc import Generator

import pytest

from infrastructure.config import settings


@pytest.fixture(scope="session", autouse=True)
def _force_payment_simulate_off() -> Generator[None, None, None]:
    settings.payment_simulate_dev = False
    yield
