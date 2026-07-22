"""
Unit tests for the DateRange value object.
Includes property-based tests via Hypothesis.
"""
import pytest
from datetime import date, timedelta
from hypothesis import given, strategies as st
from services.observatory.domain.value_objects.date_range import DateRange


class TestDateRangeConstruction:
    def test_valid_range(self):
        dr = DateRange(date(2020, 1, 1), date(2020, 12, 31))
        assert dr.days == 366

    def test_single_day_range(self):
        d = date(2024, 6, 15)
        dr = DateRange(d, d)
        assert dr.days == 1

    def test_end_before_start_raises(self):
        with pytest.raises(ValueError, match="end_date.*>=.*start_date"):
            DateRange(date(2024, 6, 15), date(2024, 6, 14))


class TestDateRangeContains:
    def test_contains_start(self):
        dr = DateRange(date(2024, 1, 1), date(2024, 12, 31))
        assert dr.contains(date(2024, 1, 1))

    def test_contains_end(self):
        dr = DateRange(date(2024, 1, 1), date(2024, 12, 31))
        assert dr.contains(date(2024, 12, 31))

    def test_does_not_contain_before_start(self):
        dr = DateRange(date(2024, 1, 1), date(2024, 12, 31))
        assert not dr.contains(date(2023, 12, 31))


class TestDateRangeOverlap:
    def test_overlapping_ranges(self):
        a = DateRange(date(2024, 1, 1), date(2024, 6, 30))
        b = DateRange(date(2024, 6, 1), date(2024, 12, 31))
        assert a.overlaps(b)
        assert b.overlaps(a)

    def test_non_overlapping_ranges(self):
        a = DateRange(date(2024, 1, 1), date(2024, 3, 31))
        b = DateRange(date(2024, 4, 1), date(2024, 6, 30))
        assert not a.overlaps(b)

    def test_adjacent_ranges_overlap_at_boundary(self):
        a = DateRange(date(2024, 1, 1), date(2024, 6, 30))
        b = DateRange(date(2024, 6, 30), date(2024, 12, 31))
        assert a.overlaps(b)


@given(
    start=st.dates(min_value=date(1990, 1, 1), max_value=date(2030, 1, 1)),
    delta=st.integers(min_value=0, max_value=3650),
)
def test_date_range_days_property(start: date, delta: int):
    end = start + timedelta(days=delta)
    dr = DateRange(start, end)
    assert dr.days == delta + 1
