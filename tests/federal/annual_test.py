"""Federal income tax on a full-year return.

Tax Table cells come from the IRS 2026 Form 1040 Tax Table (Pub. i1040tt).
"""

from decimal import Decimal

import pytest

from python_taxes.federal.income.annual import (
    income_tax,
    salt_cap,
    standard_deduction,
)


class TestTaxTable2026:
    """Under $100,000 the tax is the IRS Tax Table entry."""

    @pytest.mark.parametrize(
        "status, expected", [("single", 10558), ("married", 8147), ("hoh", 8747)]
    )
    def test_72000_row(self, status, expected):
        assert income_tax(Decimal("72000"), status, 2026) == Decimal(expected)

    def test_quarter_row_below_3000(self):
        assert income_tax(Decimal("2410"), "single", 2026) == Decimal("241")

    def test_smallest_rows(self):
        assert income_tax(Decimal("3"), "single", 2026) == Decimal("0")
        assert income_tax(Decimal("20"), "single", 2026) == Decimal("2")

    def test_zero(self):
        assert income_tax(Decimal("0"), "single", 2026) == Decimal("0")


class TestTaxTable2025:
    def test_row_midpoint(self):
        """$72,000-72,050 is taxed at its $72,025 midpoint:
        5,578.50 + 22% of (72,025 - 48,475) = 10,759.50, rounded to 10,760."""
        assert income_tax(Decimal("72000"), "single", 2025) == Decimal("10760")


class TestRateSchedule:
    def test_from_100000_uses_schedule(self):
        # 2026 single: 17,966 + 24% of (150,000 - 105,700)
        assert income_tax(Decimal("150000"), "single", 2026) == Decimal("28598")

    def test_2027_top_bracket(self):
        # 2027 single: 199,237.75 + 37% of (1,000,000 - 661,375)
        assert income_tax(Decimal("1000000"), "single", 2027) == Decimal("324529")


class TestStandardDeduction:
    @pytest.mark.parametrize(
        "year, single, married, hoh",
        [
            (2025, 15750, 31500, 23625),
            (2026, 16100, 32200, 24150),
            (2027, 16600, 33200, 24925),
        ],
    )
    def test_amounts(self, year, single, married, hoh):
        assert standard_deduction("single", year) == Decimal(single)
        assert standard_deduction("married", year) == Decimal(married)
        assert standard_deduction("hoh", year) == Decimal(hoh)


class TestSaltCap:
    def test_full_cap_below_threshold(self):
        assert salt_cap(Decimal("200000"), 2026) == Decimal("40400")

    def test_phases_down_30_percent_of_excess(self):
        assert salt_cap(Decimal("605000"), 2026) == Decimal("10400")

    def test_never_below_floor(self):
        assert salt_cap(Decimal("900000"), 2026) == Decimal("10000")

    def test_2027_is_101_percent_of_2026(self):
        assert salt_cap(Decimal("0"), 2027) == Decimal("40804")


def test_missing_year_raises():
    with pytest.raises(ValueError, match="2030"):
        income_tax(Decimal("1000"), "single", 2030)
