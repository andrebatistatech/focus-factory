"""What counts as a hit (spec 001, section 4).

The tolerance is our choice, not the Central Bank's.
"""

from decimal import Decimal

# Percentage points for IPCA and Selic; share of the forecast for the exchange rate.
POINT_TOLERANCE = Decimal("0.5")
EXCHANGE_TOLERANCE = Decimal("0.05")


def is_hit(indicator: str, forecast: Decimal, error: Decimal) -> bool:
    if indicator == "Câmbio":
        return abs(error) <= EXCHANGE_TOLERANCE * forecast
    return abs(error) <= POINT_TOLERANCE
