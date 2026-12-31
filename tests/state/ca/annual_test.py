"""California income tax on a full-year resident return (Form 540).

Tax table cells come from the FTB 2025 California Tax Table.
"""

from decimal import Decimal

import pytest

from python_taxes.state.ca.income.annual import (
    behavioral_health_tax,
    exemption_credit,
    income_tax,
    standard_deduction,
)


class TestTaxTable2025:
    @pytest.mark.parametrize(
        "status, expected", [("single", 4669), ("married", 2380), ("hoh", 2777)]
    )
    def test_88451_to_88550_row(self, status, expected):
        assert income_tax(Decimal("88500"), status, 2025) == Decimal(expected)

    @pytest.mark.parametrize(
        "status, expected", [("single", 5736), ("married", 3068), ("hoh", 3708)]
    )
    def test_short_last_row(self, status, expected):
        assert income_tax(Decimal("100000"), status, 2025) == Decimal(expected)

    def test_row_center_not_midpoint(self):
        """$99,651-$99,750 HoH is $3,682: the schedule at $99,700, not $99,700.50."""
        assert income_tax(Decimal("99700"), "hoh", 2025) == Decimal("3682")

    def test_first_rows(self):
        assert income_tax(Decimal("50"), "single", 2025) == Decimal("0")
        assert income_tax(Decimal("51"), "single", 2025) == Decimal("1")


class TestRateSchedule2025:
    def test_single(self):
        # 3,201.97 + 9.3% of (120,000 - 72,724) = 3,201.97 + 4,396.67
        assert income_tax(Decimal("120000"), "single", 2025) == Decimal("7599")


class TestRateSchedule2026:
    def test_single(self):
        # 3,310.88 + 9.3% of (150,000 - 75,197) = 3,310.88 + 6,956.68
        assert income_tax(Decimal("150000"), "single", 2026) == Decimal("10268")


class TestStandardDeduction:
    def test_amounts(self):
        assert standard_deduction("single", 2025) == Decimal("5706")
        assert standard_deduction("married", 2026) == Decimal("11800")
        assert standard_deduction("hoh", 2026) == Decimal("11800")


class TestExemptionCredit:
    def test_full_credit_below_threshold(self):
        assert exemption_credit(Decimal("100000"), "single", 2025) == Decimal("153")
        assert exemption_credit(Decimal("260778"), "single", 2026) == Decimal("158")

    def test_six_dollars_per_2500_or_part(self):
        assert exemption_credit(Decimal("260779"), "single", 2026) == Decimal("152")
        assert exemption_credit(Decimal("265778"), "single", 2026) == Decimal("146")

    def test_married_has_two_exemptions(self):
        assert exemption_credit(Decimal("100000"), "married", 2026) == Decimal("316")
        assert exemption_credit(Decimal("521562"), "married", 2026) == Decimal("304")

    def test_never_negative(self):
        assert exemption_credit(Decimal("2000000"), "single", 2026) == Decimal("0")


def test_behavioral_health_tax_over_one_million():
    assert behavioral_health_tax(Decimal("999999")) == Decimal("0")
    assert behavioral_health_tax(Decimal("1100000")) == Decimal("1000")


def test_missing_year_raises():
    with pytest.raises(ValueError, match="2027"):
        standard_deduction("single", 2027)
