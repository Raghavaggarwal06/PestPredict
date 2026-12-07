"""Operator monthly contribution model; subscription is a fixed monthly cost."""

from dataclasses import dataclass
from math import floor

from .common import fraction, integer, nonnegative, positive


@dataclass(frozen=True)
class Pricing:
    method: str = "field"
    per_acre: float = 18
    flat: float = 0
    minimum: float = 0
    # hybrid = per-field-acre fee plus package; mobilization is additive after floor
    mobilization: float = 0

    def revenue(self, field_acres, treated_acres):
        nonnegative(
            per_acre=self.per_acre,
            flat=self.flat,
            minimum=self.minimum,
            mobilization=self.mobilization,
            field_acres=field_acres,
            treated_acres=treated_acres,
        )
        if treated_acres > field_acres:
            raise ValueError("Treated acres cannot exceed field acres per job")
        if self.method not in ("field", "treated", "minimum", "flat", "hybrid"):
            raise ValueError("Unknown operator pricing method")
        charge = {
            "field": field_acres * self.per_acre,
            "treated": treated_acres * self.per_acre,
            "minimum": self.minimum,
            "flat": self.flat,
            "hybrid": field_acres * self.per_acre + self.flat,
        }[self.method]
        return max(charge, self.minimum) + self.mobilization


@dataclass(frozen=True)
class JobCosts:
    flight_hours: float = 0
    scouting_hours: float = 0
    other_labor_hours: float = 0
    labor_per_hour: float = 0
    equipment_per_flight_hour: float = 0
    energy_per_job: float = 0
    travel_per_job: float = 0
    chemical_per_treated_acre: float = 0
    mapping_per_field_acre: float = 0
    other_per_job: float = 0

    def total(self, field_acres, treated_acres):
        nonnegative(**vars(self))
        return (
            (self.flight_hours + self.scouting_hours + self.other_labor_hours) * self.labor_per_hour
            + self.flight_hours * self.equipment_per_flight_hour
            + self.energy_per_job
            + self.travel_per_job
            + treated_acres * self.chemical_per_treated_acre
            + field_acres * self.mapping_per_field_acre
            + self.other_per_job
        )


def calculate_operator(
    mapped_acres,
    jobs,
    coverage,
    conventional: Pricing,
    targeted: Pricing,
    conventional_costs: JobCosts,
    targeted_costs: JobCosts,
    subscription=0,
):
    nonnegative(mapped_acres=mapped_acres, subscription=subscription)
    integer(jobs=jobs)
    fraction(coverage=coverage)
    if jobs == 0:
        if mapped_acres:
            raise ValueError("Mapped acres require at least one job")
        return {
            "monthly_conventional_revenue": 0,
            "monthly_targeted_revenue": 0,
            "monthly_conventional_contribution": 0,
            "monthly_operating_contribution": -subscription,
            "incremental_profitability": -subscription,
            "minimum_jobs_for_incremental_profit": None,
            "required_additional_premium_per_job": None,
            "subscription": subscription,
        }
    positive(mapped_acres=mapped_acres)
    a = mapped_acres / jobs
    cr, tr = conventional.revenue(a, a), targeted.revenue(a, a * coverage)
    cc, tc = conventional_costs.total(a, a), targeted_costs.total(a, a * coverage)
    delta = (tr - tc) - (cr - cc)
    return {
        "field_acres_per_job": a,
        "treated_acres_per_job": a * coverage,
        "targeted_billed_acres_per_job": a * coverage
        if targeted.method == "treated"
        else a
        if targeted.method in ("field", "hybrid")
        else None,
        "conventional_job_revenue": cr,
        "targeted_job_revenue": tr,
        "conventional_variable_cost_per_job": cc,
        "targeted_variable_cost_per_job": tc,
        "conventional_gross_contribution_per_job": cr - cc,
        "targeted_gross_contribution_per_job": tr - tc,
        "monthly_conventional_revenue": jobs * cr,
        "monthly_targeted_revenue": jobs * tr,
        "monthly_conventional_variable_costs": jobs * cc,
        "monthly_targeted_variable_costs": jobs * tc,
        "monthly_conventional_contribution": jobs * (cr - cc),
        "subscription": subscription,
        "monthly_operating_contribution": jobs * (tr - tc) - subscription,
        "incremental_profitability": jobs * delta - subscription,
        "minimum_jobs_for_incremental_profit": floor(subscription / delta) + 1 if delta > 0 else None,
        "required_additional_premium_per_job": max(0, subscription / jobs - delta),
    }
