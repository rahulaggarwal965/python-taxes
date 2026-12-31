"""Federal income tax for a full-year return (Form 1040, ordinary income).

Sources, by tax year:
  2025  Rev. Proc. 2024-40 tax rate tables. Standard deduction as amended by
        the One Big Beautiful Bill Act (OBBBA) §70102, restated in
        Rev. Proc. 2025-32.
  2026  Rev. Proc. 2025-32.
  2027  Rev. Proc. 2026-35.
SALT cap: IRC §164(b)(7), added by OBBBA §70120. Married filing separately
is not supported.
"""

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
            ("0", "0", "0.10"),
            ("11925", "1192.50", "0.12"),
            ("48475", "5578.50", "0.22"),
            ("103350", "17651", "0.24"),
            ("197300", "40199", "0.32"),
            ("250525", "57231", "0.35"),
            ("626350", "188769.75", "0.37"),
        ),
        "married": schedule(
            ("0", "0", "0.10"),
            ("23850", "2385", "0.12"),
            ("96950", "11157", "0.22"),
            ("206700", "35302", "0.24"),
            ("394600", "80398", "0.32"),
            ("501050", "114462", "0.35"),
            ("751600", "202154.50", "0.37"),
        ),
        "hoh": schedule(
            ("0", "0", "0.10"),
            ("17000", "1700", "0.12"),
            ("64850", "7442", "0.22"),
            ("103350", "15912", "0.24"),
            ("197300", "38460", "0.32"),
            ("250500", "55484", "0.35"),
            ("626350", "187031.50", "0.37"),
        ),
    },
    2026: {
        "single": schedule(
            ("0", "0", "0.10"),
            ("12400", "1240", "0.12"),
            ("50400", "5800", "0.22"),
            ("105700", "17966", "0.24"),
            ("201775", "41024", "0.32"),
            ("256225", "58448", "0.35"),
            ("640600", "192979.25", "0.37"),
        ),
        "married": schedule(
            ("0", "0", "0.10"),
            ("24800", "2480", "0.12"),
            ("100800", "11600", "0.22"),
            ("211400", "35932", "0.24"),
            ("403550", "82048", "0.32"),
            ("512450", "116896", "0.35"),
            ("768700", "206583.50", "0.37"),
        ),
        "hoh": schedule(
            ("0", "0", "0.10"),
            ("17700", "1770", "0.12"),
            ("67450", "7740", "0.22"),
            ("105700", "16155", "0.24"),
            ("201750", "39207", "0.32"),
            ("256200", "56631", "0.35"),
            ("640600", "191171", "0.37"),
        ),
    },
    2027: {
        "single": schedule(
            ("0", "0", "0.10"),
            ("12800", "1280", "0.12"),
            ("52025", "5987", "0.22"),
            ("109125", "18549", "0.24"),
            ("208325", "42357", "0.32"),
            ("264550", "60349", "0.35"),
            ("661375", "199237.75", "0.37"),
        ),
        "married": schedule(
            ("0", "0", "0.10"),
            ("25600", "2560", "0.12"),
            ("104050", "11974", "0.22"),
            ("218250", "37098", "0.24"),
            ("416650", "84714", "0.32"),
            ("529100", "120698", "0.35"),
            ("793650", "213290.50", "0.37"),
        ),
        "hoh": schedule(
            ("0", "0", "0.10"),
            ("18250", "1825", "0.12"),
            ("69650", "7993", "0.22"),
            ("109100", "16672", "0.24"),
            ("208300", "40480", "0.32"),
            ("264550", "58480", "0.35"),
            ("661350", "197360", "0.37"),
        ),
    },
}

standard_deductions: dict[int, dict[str, Decimal]] = {
    2025: {
        "single": Decimal("15750"),
        "married": Decimal("31500"),
        "hoh": Decimal("23625"),
    },
    2026: {
        "single": Decimal("16100"),
        "married": Decimal("32200"),
        "hoh": Decimal("24150"),
    },
    2027: {
        "single": Decimal("16600"),
        "married": Decimal("33200"),
        "hoh": Decimal("24925"),
    },
}

# (cap, MAGI threshold). 2027-2029 are 101% of the prior year; from 2030 the
# cap is $10,000 again.
salt_limits: dict[int, tuple[Decimal, Decimal]] = {
    2025: (Decimal("40000"), Decimal("500000")),
    2026: (Decimal("40400"), Decimal("505000")),
    2027: (Decimal("40804"), Decimal("510050")),
}
SALT_FLOOR = Decimal("10000")
SALT_PHASEDOWN_RATE = Decimal("0.30")


def _tax_table_midpoint(taxable_income: Decimal) -> Decimal:
    """Midpoint of the Tax Table row holding ``taxable_income`` (whole dollars).

    Rows are [0, 5), [5, 15), [15, 25), then $25 wide below $3,000 and $50 wide
    up to $100,000. Each row's tax is the rate schedule at its midpoint.
    """
    if taxable_income < 5:
        return Decimal("2.5")
    if taxable_income < 15:
        return Decimal("10")
    if taxable_income < 25:
        return Decimal("20")
    width = 25 if taxable_income < 3000 else 50
    return taxable_income // width * width + Decimal(width) / 2


@validate_call
def income_tax(
    taxable_income: Annotated[Decimal, currency_field],
    filing_status: FilingStatus = "single",
    tax_year: int = CURRENT_TAX_YEAR,
) -> Decimal:
    """Form 1040 line 16 on ordinary income, in whole dollars.

    Taxable income is rounded to whole dollars, as on the return. Under
    $100,000 the IRS Tax Table applies; from $100,000 the rate schedule is
    applied to the income itself.
    """
    rows = for_year(brackets, tax_year, "federal")[filing_status]
    whole = whole_dollars(taxable_income)
    point = _tax_table_midpoint(whole) if whole < TAX_TABLE_LIMIT else whole
    return whole_dollars(schedule_tax(rows, point))


@validate_call
def standard_deduction(
    filing_status: FilingStatus = "single", tax_year: int = CURRENT_TAX_YEAR
) -> Decimal:
    """Basic standard deduction (no age or blindness additions)."""
    return for_year(standard_deductions, tax_year, "federal")[filing_status]


@validate_call
def salt_cap(
    magi: Annotated[Decimal, currency_field], tax_year: int = CURRENT_TAX_YEAR
) -> Decimal:
    """Most state and local tax deductible on Schedule A for this MAGI.

    The cap shrinks by 30% of MAGI over the threshold, never below $10,000.
    """
    cap, threshold = for_year(salt_limits, tax_year, "federal")
    reduced = cap - max(Decimal("0"), magi - threshold) * SALT_PHASEDOWN_RATE
    return max(SALT_FLOOR, reduced)
