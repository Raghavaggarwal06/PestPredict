"""Campaign data acquisition and cash reserves; editable hypothetical USD inputs."""

from dataclasses import dataclass, field
from math import ceil

from .common import fraction, integer, nonnegative


@dataclass(frozen=True)
class DataStrategy:
    name: str
    startup: dict[str, float] = field(default_factory=dict)
    campaign_costs: dict[str, float] = field(default_factory=dict)
    purchase_basis: str = "acre"
    purchase_price: float = 0
    datasets: int = 0
    flights: int = 0
    acres: float = 0
    images: int = 0
    independent_fields: int = 0
    usable_fraction: float = 1
    rights_confirmed: bool = False


def calculate_acquisition(x: DataStrategy):
    for values in (x.startup, x.campaign_costs):
        nonnegative(**values)
    nonnegative(purchase_price=x.purchase_price, acres=x.acres)
    integer(datasets=x.datasets, flights=x.flights, images=x.images, independent_fields=x.independent_fields)
    fraction(usable_fraction=x.usable_fraction)
    if x.purchase_basis not in ("acre", "dataset", "flight"):
        raise ValueError("Purchase basis must be acre, dataset or flight")
    units = {"acre": x.acres, "dataset": x.datasets, "flight": x.flights}[x.purchase_basis]
    startup, campaign = sum(x.startup.values()), sum(x.campaign_costs.values())
    purchase = x.purchase_price * units
    total = startup + campaign + purchase

    def per(denominator):
        return total / denominator if denominator else None

    return {
        "startup_expenditure": startup,
        "campaign_operating_cost": campaign,
        "imagery_purchase_cost": purchase,
        "total": total,
        "usable_training_acres": x.acres * x.usable_fraction,
        "independently_labeled_fields": x.independent_fields * x.usable_fraction,
        "usable_labeled_images": x.images * x.usable_fraction,
        "cost_per_usable_training_acre": per(x.acres * x.usable_fraction),
        "cost_per_independently_labeled_field": per(x.independent_fields * x.usable_fraction),
        "cost_per_labeled_image": per(x.images * x.usable_fraction),
        "rights_prerequisite_met": x.rights_confirmed,
        "status": "Budget only; explicit permission, ownership, consent and commercial ML training rights required",
    }


def reinvestment(
    monthly_operating_profit,
    cash_adjustments,
    data_share,
    rd_share,
    contingency_share,
    equipment_cost,
    retained_cash=0,
    incremental_monthly_benefit=0,
):
    # Cash adjustments are signed: negative tax/debt/capex/receivables, positive cash receipts.
    import math

    if not all(
        isinstance(v, (int, float)) and math.isfinite(v) for v in (monthly_operating_profit, cash_adjustments)
    ):
        raise ValueError("Profit and cash adjustments must be finite")
    fraction(data_share=data_share, rd_share=rd_share, contingency_share=contingency_share)
    nonnegative(
        equipment_cost=equipment_cost,
        retained_cash=retained_cash,
        incremental_monthly_benefit=incremental_monthly_benefit,
    )
    if data_share + rd_share + contingency_share > 1 + 1e-12:
        raise ValueError("Reserve allocations cannot exceed 100% of available cash")
    cash = monthly_operating_profit + cash_adjustments
    available = max(0, cash)
    data = available * data_share
    needed = max(0, equipment_cost - retained_cash)
    return {
        "monthly_cash_after_adjustments": cash,
        "cash_available_for_reserves": available,
        "monthly_data_reserve": data,
        "monthly_rd_reserve": available * rd_share,
        "monthly_contingency_reserve": available * contingency_share,
        "monthly_unallocated_cash": available * (1 - data_share - rd_share - contingency_share),
        "months_to_fund_equipment": 0 if needed == 0 else ceil(needed / data) if data else None,
        "equipment_payback_months": equipment_cost / incremental_monthly_benefit
        if incremental_monthly_benefit
        else None,
    }
