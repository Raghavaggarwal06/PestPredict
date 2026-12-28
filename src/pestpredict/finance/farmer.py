"""Farmer partial budget, independent of UI, agronomy and model predictions."""

from dataclasses import dataclass, replace

from .common import convert, fraction, integer, last_nonloss, nonnegative, positive


@dataclass(frozen=True)
class Chemical:
    name: str
    price: float | None
    price_unit: str
    rate: float | None
    rate_unit: str
    whole_field: bool = False

    def cost_per_acre(self):
        if self.price is None or self.rate is None:
            raise ValueError(f"Enter actual price and rate for {self.name}; missing is not zero")
        nonnegative(price=self.price, rate=self.rate)
        return self.price * convert(self.rate, self.rate_unit, self.price_unit)


@dataclass(frozen=True)
class FarmerInputs:
    acres: float
    coverage: float
    chemicals: tuple[Chemical, ...]
    applications: int = 1
    conventional_fee: float = 15
    targeted_fee: float = 18
    targeted_basis: str = "field"
    minimum_job_fee: float = 0
    mapping_per_acre: float = 0
    scouting_total: float = 0
    conventional_other: float = 0
    additional_labor_fuel: float = 0
    other_incremental: float = 0
    retreat_probability: float = 0
    retreat_fraction: float = 0
    retreat_cost_per_acre: float = 0
    missed_weed_loss_per_field_acre: float = 0
    coverage_method: str = "manual estimate"

    def validate(self):
        positive(acres=self.acres, applications=self.applications)
        integer(applications=self.applications)
        fraction(
            coverage=self.coverage,
            retreat_probability=self.retreat_probability,
            retreat_fraction=self.retreat_fraction,
        )
        nonnegative(
            **{
                k: getattr(self, k)
                for k in (
                    "conventional_fee",
                    "targeted_fee",
                    "minimum_job_fee",
                    "mapping_per_acre",
                    "scouting_total",
                    "conventional_other",
                    "additional_labor_fuel",
                    "other_incremental",
                    "retreat_cost_per_acre",
                    "missed_weed_loss_per_field_acre",
                )
            }
        )
        if self.targeted_basis not in ("field", "treated"):
            raise ValueError("Targeted billing basis must be field or treated")
        if not self.chemicals:
            raise ValueError("Supply at least one chemical or explicit zero-cost line")
        for chemical in self.chemicals:
            chemical.cost_per_acre()


def calculate_farmer(x: FarmerInputs):
    x.validate()
    a, n = x.acres, x.applications
    full = sum(c.cost_per_acre() for c in x.chemicals if c.whole_field)
    selective = sum(c.cost_per_acre() for c in x.chemicals if not c.whole_field)
    conventional_chemical = a * n * (full + selective)
    conventional_service = a * n * x.conventional_fee
    conventional = conventional_chemical + conventional_service + x.conventional_other

    # Minimum applies once per application, even at zero coverage (planned visit).
    def service(t):
        return n * max(x.minimum_job_fee, x.targeted_fee * a * (t if x.targeted_basis == "treated" else 1))

    retreat = a * x.retreat_fraction * x.retreat_probability * x.retreat_cost_per_acre
    risk = a * x.missed_weed_loss_per_field_acre
    fixed = a * x.mapping_per_acre + x.scouting_total + x.additional_labor_fuel + x.other_incremental

    def targeted(t):
        return a * n * (full + selective * t) + service(t) + fixed + retreat + risk

    ai = targeted(x.coverage)
    savings = conventional - ai
    # Headroom for an additional total invoice charge, signed when already uneconomic.
    premium = savings / (a * n)
    avoided = [
        dict(
            name=c.name,
            unit=c.rate_unit,
            quantity=a * n * (1 - x.coverage) * c.rate if not c.whole_field else 0,
        )
        for c in x.chemicals
    ]
    return {
        "conventional_total": conventional,
        "targeted_total": ai,
        "savings": savings,
        "savings_percent": 100 * savings / conventional if conventional else None,
        "treated_acres_per_application": a * x.coverage,
        "conventional_chemical": conventional_chemical,
        "conventional_service": conventional_service,
        "targeted_chemical": a * n * (full + selective * x.coverage),
        "targeted_service": service(x.coverage),
        "mapping_and_operations": fixed,
        "expected_retreatment": retreat,
        "missed_weed_loss_allowance": risk,
        "break_even_coverage": last_nonloss(targeted, conventional),
        "additional_fee_headroom_total": savings,
        "additional_fee_headroom_per_field_acre_application": premium,
        "maximum_total_targeted_service": conventional - (ai - service(x.coverage)),
        "avoided_quantities": avoided,
        "coverage_method": x.coverage_method,
    }


def sensitivity(x, coverages=(0, 0.1, 0.2, 0.4, 0.6, 0.8, 1), fee_multipliers=(0.8, 1, 1.2)):
    rows = []
    for coverage in coverages:
        for multiplier in fee_multipliers:
            nonnegative(fee_multiplier=multiplier)
            r = calculate_farmer(replace(x, coverage=coverage, targeted_fee=x.targeted_fee * multiplier))
            rows.append(
                {
                    "coverage_percent": coverage * 100,
                    "service_multiplier": multiplier,
                    "savings": r["savings"],
                    "targeted_total": r["targeted_total"],
                }
            )
    return rows
