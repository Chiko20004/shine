import pytest

import config
from tests.fakes import FAKE_COUNTRIES


@pytest.fixture
def fake_countries(monkeypatch):
    monkeypatch.setattr(config, "COUNTRIES", FAKE_COUNTRIES)
    return FAKE_COUNTRIES
