"""California income tax for a full-year resident return (Form 540).

Sources: FTB California Tax Rate Schedules for 2025 and 2026; the FTB 2025
Form 540 booklet (tax table, AGI Limitation Worksheet); FTB memo "Indexing,
Personal Income Tax Law, 2026 Tax Year" (Sep 3, 2026). FTB publishes a year's
figures during that year, so the newest year here trails the calendar.
"""

import math
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import validate_call

from python_taxes import CURRENT_TAX_YEAR, currency_field
from python_taxes.annual import (
    Bracket,
    for_year,
    schedule,
    schedule_tax,
    whole_dollars,
)

FilingStatus = Literal["single", "married", "hoh"]

TAX_TABLE_LIMIT = Decimal("100000")

brackets: dict[int, dict[str, list[Bracket]]] = {
    2025: {
        "single": schedule(
            ("0", "0", "0.01"),
            ("11079", "110.79", "0.02"),
            ("26264", "414.49", "0.04"),
            ("41452", "1022.01", "0.06"),
            ("57542", "1987.41", "0.08"),
            ("72724", "3201.97", "0.093"),
            ("371479", "30986.19", "0.103"),
            ("445771", "38638.27", "0.113"),
            ("742953", "72219.84", "0.123"),
        ),
        "married": schedule(
            ("0", "0", "0.01"),
            ("22158", "221.58", "0.02"),
            ("52528", "828.98", "0.04"),
            ("82904", "2044.02", "0.06"),
            ("115084", "3974.82", "0.08"),
            ("145448", "6403.94", "0.093"),
            ("742958", "61972.37", "0.103"),
            ("891542", "77276.52", "0.113"),
            ("1485906", "144439.65", "0.123"),
        ),
        "hoh": schedule(
            ("0", "0", "0.01"),
            ("22173", "221.73", "0.02"),
            ("52530", "828.87", "0.04"),
            ("67716", "1436.31", "0.06"),
            ("83805", "2401.65", "0.08"),
            ("98990", "3616.45", "0.093"),
            ("505208", "41394.72", "0.103"),
            ("606251", "51802.15", "0.113"),
            ("1010417", "97472.91", "0.123"),
        ),
    },
    2026: {
        "single": schedule(
            ("0", "0", "0.01"),
            ("11456", "114.56", "0.02"),
            ("27157", "428.58", "0.04"),
            ("42861", "1056.74", "0.06"),
            ("59498", "2054.96", "0.08"),
            ("75197", "3310.88", "0.093"),
            ("384109", "32039.70", "0.103"),
            ("460927", "39951.95", "0.113"),
            ("768213", "74675.27", "0.123"),
        ),
        "married": schedule(
            ("0", "0", "0.01"),
            ("22912", "229.12", "0.02"),
            ("54314", "857.16", "0.04"),
            ("85722", "2113.48", "0.06"),
            ("118996", "4109.92", "0.08"),
            ("150394", "6621.76", "0.093"),
            ("768218", "64079.39", "0.103"),
            ("921854", "79903.90", "0.113"),
            ("1536426", "149350.54", "0.123"),
        ),
        "hoh": schedule(
            ("0", "0", "0.01"),
            ("22927", "229.27", "0.02"),
            ("54316", "857.05", "0.04"),
            ("70018", "1485.13", "0.06"),
            ("86654", "2483.29", "0.08"),
            ("102356", "3739.45", "0.093"),
            ("522385", "42802.15", "0.103"),
            ("626864", "53563.49", "0.113"),
            ("1044771", "100786.98", "0.123"),
        ),
    },
}

standard_deductions: dict[int, dict[str, Decimal]] = {
    2025: {
        "single": Decimal("5706"),
        "married": Decimal("11412"),
        "hoh": Decimal("11412"),
    },
    2026: {
        "single": Decimal("5900"),
        "married": Decimal("11800"),
        "hoh": Decimal("11800"),
    },
}

# Personal exemption credit per exemption; married filers claim two.
personal_exemption_credits: dict[int, Decimal] = {
    2025: Decimal("153"),
    2026: Decimal("158"),
}
PERSONAL_EXEMPTIONS = {"single": 1, "married": 2, "hoh": 1}

# Federal AGI above which each exemption credit drops $6 per $2,500 (or part).
exemption_phaseout_thresholds: dict[int, dict[str, Decimal]] = {
    2025: {
        "single": Decimal("252203"),
        "married": Decimal("504411"),
        "hoh": Decimal("378310"),
    },
    2026: {
        "single": Decimal("260778"),
        "married": Decimal("521561"),
        "hoh": Decimal("391173"),
    },
}
PHASEOUT_STEP = Decimal("2500")
PHASEOUT_PER_STEP = Decimal("6")

# Behavioral Health Services Tax: 1% of taxable income over $1,000,000.
BHST_THRESHOLD = Decimal("1000000")
BHST_RATE = Decimal("0.01")


def _tax_table_point(taxable_income: Decimal) -> Decimal:
    """Where the FTB tax table evaluates the schedule (whole-dollar income).

    Rows are $1-$50, $51-$150, ... $99,851-$99,950 and $99,951-$100,000. A
    row's tax is the schedule at its center ($88,451-$88,550 at $88,500); the
    short last row uses its midpoint.
    """
    if taxable_income > Decimal("99950"):
        return (Decimal("99951") + TAX_TABLE_LIMIT) / 2
    return (taxable_income + 49) // 100 * 100


@validate_call
def income_tax(
    taxable_income: Annotated[Decimal, currency_field],
    filing_status: FilingStatus = "single",
    tax_year: int = CURRENT_TAX_YEAR,
) -> Decimal:
    """Form 540 line 31, in whole dollars.

    Up to $100,000 the FTB tax table applies; above it, the rate schedule.
    """
    rows = for_year(brackets, tax_year, "CA")[filing_status]
    whole = whole_dollars(taxable_income)
    point = _tax_table_point(whole) if whole <= TAX_TABLE_LIMIT else whole
    return whole_dollars(schedule_tax(rows, point))


@validate_call
def standard_deduction(
    filing_status: FilingStatus = "single", tax_year: int = CURRENT_TAX_YEAR
) -> Decimal:
    return for_year(standard_deductions, tax_year, "CA")[filing_status]


@validate_call
def exemption_credit(
    federal_agi: Annotated[Decimal, currency_field],
    filing_status: FilingStatus = "single",
    tax_year: int = CURRENT_TAX_YEAR,
) -> Decimal:
    """Personal exemption credit (Form 540 line 32) after the AGI phase-out.

    Each exemption loses $6 for every $2,500 (or part) of federal AGI over the
    threshold, per the AGI Limitation Worksheet.
    """
    per_exemption = for_year(personal_exemption_credits, tax_year, "CA")
    threshold = for_year(exemption_phaseout_thresholds, tax_year, "CA")[filing_status]
    excess = whole_dollars(federal_agi) - threshold
    steps = math.ceil(excess / PHASEOUT_STEP) if excess > 0 else 0
    credit = PERSONAL_EXEMPTIONS[filing_status] * (
        per_exemption - steps * PHASEOUT_PER_STEP
    )
    return max(Decimal("0"), credit)


@validate_call
def behavioral_health_tax(
    taxable_income: Annotated[Decimal, currency_field],
) -> Decimal:
    """Behavioral Health Services Tax (Form 540 line 62), in whole dollars."""
    return whole_dollars(
        max(Decimal("0"), taxable_income - BHST_THRESHOLD) * BHST_RATE
    )
