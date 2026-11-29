"""Single buy order, PKR. Percent inputs use percentage points."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

Money = Annotated[Decimal, Field(ge=0, le=1000000, decimal_places=2, allow_inf_nan=False)]
Percent = Annotated[Decimal, Field(ge=0, le=10, decimal_places=4, allow_inf_nan=False)]
CENT = Decimal("0.01")


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Fees(Inputs):
    brokerage_pct: Percent = Decimal("0.15")
    minimum_brokerage: Money = Decimal("5.00")
    fixed_charge: Money = Decimal("0.00")
    other_pct: Percent = Decimal("0.00")


class Screen(Inputs):
    budget: Decimal = Field(gt=0, le=1000000000, decimal_places=2, allow_inf_nan=False)
    minimum_shares: int = Field(strict=True, ge=1, le=10000000)
    timeframe: Literal["1 week", "1 month", "3 months", "6 months", "1 year"]
    risk: Literal["Any", "Low", "Medium", "High"] = "Any"
    shariah_only: StrictBool = False
    fees: Fees = Field(default_factory=Fees)


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def purchase(price, quantity, fees):
    gross = money(price * quantity)
    brokerage = money(max(fees.minimum_brokerage, gross * fees.brokerage_pct / 100))
    other = money(gross * fees.other_pct / 100)
    return dict(
        gross=gross,
        brokerage=brokerage,
        fixed=money(fees.fixed_charge),
        other=other,
        total=gross + brokerage + fees.fixed_charge + other,
    )


def affordable(price, screen):
    minimum = purchase(price, screen.minimum_shares, screen.fees)
    if minimum["total"] > screen.budget:
        return None
    low = screen.minimum_shares
    high = int((screen.budget + CENT) // price)
    while low < high:
        mid = (low + high + 1) // 2
        if purchase(price, mid, screen.fees)["total"] <= screen.budget:
            low = mid
        else:
            high = mid - 1
    maximum = purchase(price, low, screen.fees)
    return dict(
        minimum_affordable=True,
        minimum_cost=money(minimum["total"]),
        minimum_order=minimum,
        max_shares=low,
        maximum_order=maximum,
        remaining=money(screen.budget - maximum["total"]),
    )
