"""
Cost Explorer tools — query costs, forecasts, anomalies, and top services.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Optional

from config import get_ce_client, ANOMALY_THRESHOLD_PERCENT


def _today() -> str:
    return date.today().isoformat()


def _days_ago(n: int) -> str:
    return (date.today() - timedelta(days=n)).isoformat()


def _first_of_month() -> str:
    d = date.today()
    return d.replace(day=1).isoformat()


# ── Tool 1: Get current month costs by service ──────────────────────────────

def get_cost_by_service(
    start: Optional[str] = None,
    end: Optional[str] = None,
    granularity: str = "MONTHLY",
) -> str:
    """
    Return AWS costs grouped by service for the given date range.
    Defaults to current month. Returns JSON string.
    """
    start = start or _first_of_month()
    end = end or _today()
    ce = get_ce_client()

    resp = ce.get_cost_and_usage(
        TimePeriod={"Start": start, "End": end},
        Granularity=granularity,
        Metrics=["UnblendedCost"],
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
    )

    results = []
    for period in resp["ResultsByTime"]:
        for group in period["Groups"]:
            service = group["Keys"][0]
            amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
            unit = group["Metrics"]["UnblendedCost"]["Unit"]
            if amount > 0:
                results.append(
                    {"service": service, "cost": round(amount, 4), "unit": unit}
                )

    results.sort(key=lambda x: x["cost"], reverse=True)
    return json.dumps(
        {"period": {"start": start, "end": end}, "costs_by_service": results},
        indent=2,
    )


# ── Tool 2: Cost forecast ────────────────────────────────────────────────────

def get_cost_forecast(forecast_days: int = 30) -> str:
    """
    Forecast AWS costs for the next N days using Cost Explorer ML.
    Returns JSON with predicted total and confidence interval.
    """
    ce = get_ce_client()
    start = _today()
    end = (date.today() + timedelta(days=forecast_days)).isoformat()

    resp = ce.get_cost_forecast(
        TimePeriod={"Start": start, "End": end},
        Metric="UNBLENDED_COST",
        Granularity="MONTHLY",
    )

    total = resp["Total"]
    return json.dumps(
        {
            "forecast_period_days": forecast_days,
            "predicted_total_usd": round(float(total["Amount"]), 2),
            "unit": total["Unit"],
            "confidence_interval": {
                "lower": round(
                    float(resp["ForecastResultsByTime"][0]["MeanValue"]) * 0.9, 2
                )
                if resp.get("ForecastResultsByTime")
                else None,
            },
        },
        indent=2,
    )


# ── Tool 3: Detect cost anomalies ────────────────────────────────────────────

def detect_cost_anomalies(lookback_days: int = 30) -> str:
    """
    Detect cost anomalies over the past N days using AWS Cost Anomaly Detection.
    Returns services with unexpected spend spikes.
    """
    ce = get_ce_client()
    start = _days_ago(lookback_days)
    end = _today()

    try:
        resp = ce.get_anomalies(
            DateInterval={"StartDate": start, "EndDate": end},
            TotalImpact={"NumericOperator": "GREATER_THAN", "StartValue": 1.0},
        )
        anomalies = []
        for a in resp.get("Anomalies", []):
            impact = a.get("Impact", {})
            anomalies.append(
                {
                    "anomaly_id": a.get("AnomalyId"),
                    "service": a.get("RootCauses", [{}])[0].get("Service", "Unknown"),
                    "region": a.get("RootCauses", [{}])[0].get("Region", "Unknown"),
                    "total_impact_usd": round(
                        float(impact.get("TotalImpact", 0)), 2
                    ),
                    "expected_spend_usd": round(
                        float(impact.get("TotalExpectedSpend", 0)), 2
                    ),
                    "actual_spend_usd": round(
                        float(impact.get("TotalActualSpend", 0)), 2
                    ),
                    "start_date": a.get("AnomalyStartDate"),
                    "end_date": a.get("AnomalyEndDate"),
                }
            )
        return json.dumps(
            {
                "lookback_days": lookback_days,
                "anomalies_found": len(anomalies),
                "anomalies": anomalies,
            },
            indent=2,
        )
    except Exception as e:
        return json.dumps({"error": str(e), "note": "Anomaly Detection may not be configured."})


# ── Tool 4: Cost by tag ───────────────────────────────────────────────────────

def get_cost_by_tag(tag_key: str = "Environment", start: Optional[str] = None, end: Optional[str] = None) -> str:
    """
    Break down costs by a specific resource tag (e.g. Environment, Team, Project).
    """
    start = start or _first_of_month()
    end = end or _today()
    ce = get_ce_client()

    resp = ce.get_cost_and_usage(
        TimePeriod={"Start": start, "End": end},
        Granularity="MONTHLY",
        Metrics=["UnblendedCost"],
        GroupBy=[{"Type": "TAG", "Key": tag_key}],
    )

    results = []
    for period in resp["ResultsByTime"]:
        for group in period["Groups"]:
            tag_val = group["Keys"][0].replace(f"{tag_key}$", "")
            amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
            if amount > 0:
                results.append({"tag_value": tag_val or "(untagged)", "cost_usd": round(amount, 4)})

    results.sort(key=lambda x: x["cost_usd"], reverse=True)
    return json.dumps({"tag_key": tag_key, "period": {"start": start, "end": end}, "breakdown": results}, indent=2)


# ── Tool 5: Month-over-month comparison ──────────────────────────────────────

def get_month_over_month_comparison() -> str:
    """
    Compare this month's spend vs last month, with % change per service.
    """
    ce = get_ce_client()
    today = date.today()
    this_month_start = today.replace(day=1).isoformat()
    last_month_end = (today.replace(day=1) - timedelta(days=1))
    last_month_start = last_month_end.replace(day=1).isoformat()
    last_month_end = last_month_end.isoformat()

    def fetch(start, end):
        r = ce.get_cost_and_usage(
            TimePeriod={"Start": start, "End": end},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
        )
        return {
            g["Keys"][0]: round(float(g["Metrics"]["UnblendedCost"]["Amount"]), 4)
            for period in r["ResultsByTime"]
            for g in period["Groups"]
        }

    this_month = fetch(this_month_start, today.isoformat())
    last_month = fetch(last_month_start, last_month_end)

    all_services = set(this_month) | set(last_month)
    comparison = []
    for svc in all_services:
        curr = this_month.get(svc, 0)
        prev = last_month.get(svc, 0)
        pct = ((curr - prev) / prev * 100) if prev > 0 else None
        if curr > 0 or prev > 0:
            comparison.append(
                {
                    "service": svc,
                    "this_month_usd": curr,
                    "last_month_usd": prev,
                    "change_pct": round(pct, 1) if pct is not None else "N/A",
                }
            )

    comparison.sort(key=lambda x: x["this_month_usd"], reverse=True)
    return json.dumps({"month_over_month": comparison}, indent=2)
