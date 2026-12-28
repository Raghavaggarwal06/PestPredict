"""Configurable proposed subscriptions and annualized seasonal unit economics."""

from dataclasses import dataclass
from math import ceil

from .common import fraction, integer, nonnegative, positive


@dataclass(frozen=True)
class Plan:
    name: str
    price_per_period: float | None
    included_acres: float
    overage_per_acre: float
    period_months: int = 1
    hard_limit: bool = False

    def bill(self, mapped_acres):
        nonnegative(
            mapped_acres=mapped_acres,
            included_acres=self.included_acres,
            overage_per_acre=self.overage_per_acre,
        )
        positive(period_months=self.period_months)
        integer(period_months=self.period_months)
        if self.price_per_period is None:
            raise ValueError("Enterprise needs an explicit negotiated price")
        nonnegative(price_per_period=self.price_per_period)
        if self.hard_limit and mapped_acres > self.included_acres:
            raise ValueError("Pilot evaluation acreage limit exceeded; select a paid plan")
        overage = max(0, mapped_acres - self.included_acres) * self.overage_per_acre
        return {"base": self.price_per_period, "overage": overage, "total": self.price_per_period + overage}


def seasonal_bill(plan, mapped_acres_per_active_month, active_months):
    plan.bill(0)  # Validate even for an inactive cohort, before range()/division.
    integer(active_months=active_months)
    nonnegative(mapped_acres_per_active_month=mapped_acres_per_active_month)
    if active_months > 12:
        raise ValueError("Active months must be within one year")
    if active_months == 0:
        if mapped_acres_per_active_month:
            raise ValueError("Inactive customers cannot process mapped acres")
        return {"base": 0, "overage": 0, "total": 0, "billed_periods": 0}
    # Evaluation limit is per evaluation, never automatically renewed each month.
    if plan.hard_limit:
        bill = plan.bill(mapped_acres_per_active_month * active_months)
        return {**bill, "billed_periods": 1}
    base = overage = 0
    for start in range(0, active_months, plan.period_months):
        months = min(plan.period_months, active_months - start)
        b = plan.bill(mapped_acres_per_active_month * months)
        base += b["base"]
        overage += b["overage"]
    return {
        "base": base,
        "overage": overage,
        "total": base + overage,
        "billed_periods": ceil(active_months / plan.period_months),
    }


@dataclass(frozen=True)
class Cohort:
    plan: str
    operators: int
    mapped_acres_per_active_month: float
    active_months: int = 12
    raw_stitching_acres_per_active_month: float = 0


@dataclass(frozen=True)
class SaaSCosts:
    inference_per_acre: float = 0
    orthomosaic_per_acre: float = 0
    storage_per_acre_month: float = 0
    retention_months: float = 12
    transfer_per_acre: float = 0
    cpu_gpu_extra_per_acre: float = 0
    repeat_fraction: float = 0
    support_per_operator_active_month: float = 0
    payment_fraction: float = 0
    payment_per_invoice: float = 0
    stitching_price_per_acre: float = 0
    stitching_cost_per_acre: float = 0
    hosting_monthly: float = 0
    database_monthly: float = 0
    backup_monthly: float = 0
    monitoring_monthly: float = 0
    development_monthly: float = 0
    fixed_overhead_monthly: float = 0

    def validate(self):
        nonnegative(**vars(self))
        fraction(repeat_fraction=self.repeat_fraction, payment_fraction=self.payment_fraction)


def calculate_saas(plans: list[Plan], cohorts: list[Cohort], costs: SaaSCosts):
    costs.validate()
    catalog = {p.name: p for p in plans}
    if len(catalog) != len(plans):
        raise ValueError("Plan names must be unique")
    base = overage = acres = raw = support = invoices = customers = 0
    active_mrr = 0
    for c in cohorts:
        integer(operators=c.operators)
        nonnegative(raw_stitching_acres=c.raw_stitching_acres_per_active_month)
        if c.plan not in catalog:
            raise ValueError("Cohort references an unknown plan")
        if c.raw_stitching_acres_per_active_month > c.mapped_acres_per_active_month:
            raise ValueError("Raw stitching acres must be a subset of mapped acres")
        bill = seasonal_bill(catalog[c.plan], c.mapped_acres_per_active_month, c.active_months)
        base += c.operators * bill["base"]
        overage += c.operators * bill["overage"]
        acres += c.operators * c.mapped_acres_per_active_month * c.active_months
        raw += c.operators * c.raw_stitching_acres_per_active_month * c.active_months
        support += c.operators * c.active_months * costs.support_per_operator_active_month
        invoices += c.operators * bill["billed_periods"]
        customers += c.operators
        if c.active_months:
            active_mrr += c.operators * bill["base"] / c.active_months
    stitching_revenue = raw * costs.stitching_price_per_acre
    revenue = base + overage + stitching_revenue
    processing = (
        acres
        * (costs.inference_per_acre + costs.orthomosaic_per_acre + costs.cpu_gpu_extra_per_acre)
        * (1 + costs.repeat_fraction)
    )
    storage = acres * costs.storage_per_acre_month * costs.retention_months
    transfer = acres * costs.transfer_per_acre
    stitching = raw * costs.stitching_cost_per_acre
    payments = revenue * costs.payment_fraction + invoices * costs.payment_per_invoice
    variable = processing + storage + transfer + stitching + support + payments
    gross = revenue - variable
    fixed = 12 * sum(
        getattr(costs, k)
        for k in (
            "hosting_monthly",
            "database_monthly",
            "backup_monthly",
            "monitoring_monthly",
            "development_monthly",
            "fixed_overhead_monthly",
        )
    )
    contribution_per_operator_month = gross / customers / 12 if customers else 0
    return {
        "operators": customers,
        "annual_mapped_acres": acres,
        "annual_raw_stitching_acres": raw,
        "active_month_recurring_revenue": active_mrr,
        "monthly_recurring_revenue_normalized": base / 12,
        "monthly_overage_revenue_normalized": overage / 12,
        "monthly_stitching_revenue_normalized": stitching_revenue / 12,
        "monthly_revenue": revenue / 12,
        "monthly_processing_cost": processing / 12,
        "monthly_storage_cost": storage / 12,
        "monthly_transfer_cost": transfer / 12,
        "monthly_stitching_cost": stitching / 12,
        "monthly_support_cost": support / 12,
        "monthly_payment_cost": payments / 12,
        "monthly_variable_cost": variable / 12,
        "monthly_gross_profit": gross / 12,
        "gross_margin_percent": gross / revenue * 100 if revenue else None,
        "monthly_fixed_overhead": fixed / 12,
        "monthly_operating_profit": (gross - fixed) / 12,
        "break_even_operator_count": ceil((fixed / 12) / contribution_per_operator_month)
        if contribution_per_operator_month > 0
        else None,
        "average_variable_cost_per_mapped_acre": variable / acres if acres else None,
        "revenue_per_mapped_acre": revenue / acres if acres else None,
    }
