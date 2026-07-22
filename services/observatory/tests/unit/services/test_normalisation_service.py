"""
Unit tests for NormalisationService.

These are the most important tests in Observatory — they verify that
bad data never reaches the domain, and that every validation decision
is explicit and traceable.
"""
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from services.observatory.adapters.interfaces.data_source_adapter import RawRecord
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.enums.validation_status import ValidationStatus
from services.observatory.services.normalisation_service import NormalisationService


def make_raw(
    value: str = "150.25",
    record_date: date | None = None,
    field: str = "ADJUSTED_CLOSE",
) -> RawRecord:
    return RawRecord(
        source_ticker="AAPL",
        source_field=field,
        date=record_date or date(2024, 6, 15),
        raw_value=Decimal(value),
        currency="USD",
        fetched_at=datetime.now(UTC),
        metadata={},
    )


@pytest.fixture
def svc() -> NormalisationService:
    return NormalisationService()


@pytest.fixture
def instrument_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def source_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def run_id() -> uuid.UUID:
    return uuid.uuid4()


class TestValidRecord:
    def test_valid_price_is_accepted(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("150.25", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.normalised_record.validation_status == ValidationStatus.VALID
        assert result.normalised_record.value == Decimal("150.25")

    def test_valid_record_has_no_notes(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("150.25", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.normalised_record.validation_notes is None

    def test_all_outcomes_pass_for_valid_record(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("150.25", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        failures = [o for o in result.outcomes if not o.passed]
        assert failures == []


class TestRejectedRecords:
    def test_future_date_is_rejected(self, svc, instrument_id, source_id, run_id):
        future = date(2099, 1, 1)
        result = svc.normalise(
            make_raw("150.25", future),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.normalised_record.validation_status == ValidationStatus.REJECTED
        assert result.normalised_record.validation_notes is not None

    def test_pre_1990_date_is_rejected(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("150.25", date(1985, 1, 1)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.normalised_record.validation_status == ValidationStatus.REJECTED

    def test_negative_price_is_rejected(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("-5.00", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.normalised_record.validation_status == ValidationStatus.REJECTED

    def test_negative_volume_is_rejected(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("-1000", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.VOLUME,
        )
        assert result.normalised_record.validation_status == ValidationStatus.REJECTED


class TestFlaggedRecords:
    def test_extreme_vix_is_flagged(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("500.0", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.VOLATILITY_INDEX,
        )
        assert result.normalised_record.validation_status == ValidationStatus.FLAGGED

    def test_extreme_pe_is_flagged(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("9999.0", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.PE_RATIO,
        )
        assert result.normalised_record.validation_status == ValidationStatus.FLAGGED


class TestRawRecordAlwaysCreated:
    """
    Raw records must always be created, even for REJECTED normalised records.
    This is the audit requirement — we never discard evidence of bad data.
    """
    def test_raw_record_created_for_rejected(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("-5.00", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.raw_record is not None
        assert result.raw_record.instrument_id == instrument_id


class TestAdjustmentDefaults:
    def test_v1_adjustment_factor_is_one(self, svc, instrument_id, source_id, run_id):
        result = svc.normalise(
            make_raw("150.25", date(2024, 6, 15)),
            instrument_id, source_id, run_id,
            MarketDataField.ADJUSTED_CLOSE,
        )
        assert result.normalised_record.adjustment_factor == Decimal("1")
        assert result.normalised_record.adjustment_type == "NONE"


class TestPropertyBased:
    @given(price=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("100000"), allow_nan=False, allow_infinity=False))
    def test_valid_price_always_valid_or_flagged(self, svc, instrument_id, source_id, run_id, price):
        raw = RawRecord(
            source_ticker="TEST",
            source_field="ADJUSTED_CLOSE",
            date=date(2024, 1, 15),
            raw_value=price,
            currency="USD",
            fetched_at=datetime.now(UTC),
            metadata={},
        )
        result = svc.normalise(raw, instrument_id, source_id, run_id, MarketDataField.ADJUSTED_CLOSE)
        # A non-negative price on a valid date is never REJECTED
        assert result.normalised_record.validation_status != ValidationStatus.REJECTED
