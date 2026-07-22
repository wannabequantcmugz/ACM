"""
Unit tests for the Instrument entity.

Tests:
- Construction validation
- Immutability (frozen dataclass)
- Deactivation produces a new entity, does not mutate
- Currency must be 3 characters
"""
import pytest
import uuid
from services.observatory.domain.entities.instrument import Instrument
from services.observatory.domain.enums.asset_class import AssetClass


def make_instrument(**overrides):
    defaults = dict(
        owner_id=uuid.uuid4(),
        name="Apple Inc.",
        primary_ticker="AAPL",
        exchange="NASDAQ",
        currency="USD",
        asset_class=AssetClass.EQUITY,
    )
    return Instrument(**{**defaults, **overrides})


class TestInstrumentConstruction:
    def test_valid_instrument_constructs(self):
        i = make_instrument()
        assert i.name == "Apple Inc."
        assert i.is_active is True

    def test_empty_name_raises(self):
        with pytest.raises(ValueError, match="name cannot be empty"):
            make_instrument(name="")

    def test_empty_ticker_raises(self):
        with pytest.raises(ValueError, match="primary_ticker cannot be empty"):
            make_instrument(primary_ticker="")

    def test_invalid_currency_raises(self):
        with pytest.raises(ValueError, match="3-character ISO code"):
            make_instrument(currency="DOLLARS")

    def test_two_char_currency_raises(self):
        with pytest.raises(ValueError, match="3-character ISO code"):
            make_instrument(currency="US")

    def test_three_char_currency_valid(self):
        i = make_instrument(currency="GBP")
        assert i.currency == "GBP"


class TestInstrumentImmutability:
    def test_instrument_is_frozen(self):
        i = make_instrument()
        with pytest.raises((AttributeError, TypeError)):
            i.name = "Changed"  # type: ignore[misc]


class TestInstrumentDeactivation:
    def test_deactivate_returns_new_entity(self):
        i = make_instrument()
        deactivated = i.deactivate()
        assert deactivated is not i
        assert deactivated.is_active is False
        assert i.is_active is True  # original unchanged

    def test_deactivated_preserves_identity(self):
        i = make_instrument()
        deactivated = i.deactivate()
        assert deactivated.id == i.id
        assert deactivated.primary_ticker == i.primary_ticker
