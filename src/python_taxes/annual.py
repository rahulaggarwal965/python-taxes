"""Shared pieces of the annual (full-year return) tax modules."""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple, TypeVar

CENT = Decimal("0.01")
DOLLAR = Decimal("1")

T = TypeVar("T")


class Bracket(NamedTuple):
    """Rate-schedule row: tax is ``base`` plus ``rate`` times the excess over ``over``."""

    over: Decimal
    base: Decimal
    rate: Decimal


def schedule(*rows: tuple[str, str, str]) -> list[Bracket]:
    """Build a rate schedule from (over, base, rate) strings."""
    return [Bracket(Decimal(o), Decimal(b), Decimal(r)) for o, b, r in rows]


def schedule_tax(rows: list[Bracket], income: Decimal) -> Decimal:
    """Tax from a rate schedule, in cents.

    The excess times the rate is rounded to cents before adding the base, as
    the IRS Tax Computation Worksheet and FTB's rate-schedule steps do.
    """
    for row in reversed(rows):
        if income > row.over:
            excess_tax = ((income - row.over) * row.rate).quantize(CENT, ROUND_HALF_UP)
            return row.base + excess_tax
    return Decimal("0.00")


def for_year(table: dict[int, T], tax_year: int, label: str) -> T:
    """``table[tax_year]``, or a ValueError naming the years that exist."""
    try:
        return table[tax_year]
    except KeyError:
        raise ValueError(
            f"No {label} annual tax data for {tax_year}; "
            f"available years: {sorted(table)}"
        ) from None


def whole_dollars(amount: Decimal) -> Decimal:
    """Round to whole dollars, half up, as returns are filed."""
    return amount.quantize(DOLLAR, ROUND_HALF_UP)
