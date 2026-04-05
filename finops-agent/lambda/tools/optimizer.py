"""
Optimization tools — rightsizing, idle resources, Savings Plans & Reserved Instance recommendations.
"""
from __future__ import annotations

import json
from config import get_ce_client, get_boto3_session


# ── Tool 1: Savings Plans recommendations ────────────────────────────────────

def get_savings_plans_recommendations(
    payment_option: str = "NO_UPFRONT",
    term: str = "ONE_YEAR",
    lookback_period: str = "THIRTY_DAYS",
) -> str:
    """
    Get AWS Savings Plans purchase recommendations.
    payment_option: NO_UPFRONT | PARTIAL_UPFRONT | ALL_UPFRONT
    term: ONE_YEAR | THREE_YEAR
    lookback_period: SEVEN_DAYS | THIRTY_DAYS | SIXTY_DAYS
    """
    ce = get_ce_client()
    try:
        resp = ce.get_savings_plans_purchase_recommendation(
            SavingsPlansType="COMPUTE_SP",
            TermInYears=term,
            PaymentOption=payment_option,
            LookbackPeriodInDays=lookback_period,
        )
        summary = resp.get("SavingsPlansPurchaseRecommendationSummary", {})
        recs = resp.get("SavingsPlansPurchaseRecommendations", [])

        recommendations = []
        for r in recs:
            detail = r.get("SavingsPlansPurchaseRecommendationDetails", [])
            for d in detail:
                recommendations.append(
                    {
                        "instance_family": d.get("InstanceFamily"),
                        "region": d.get("Region"),
                        "hourly_commitment_usd": d.get("HourlyCommitmentToPurchase"),
                        "estimated_monthly_savings_usd": d.get("EstimatedMonthlySavingsAmount"),
                        "estimated_savings_pct": d.get("EstimatedSavingsPercentage"),
                        "current_on_demand_spend_usd": d.get("CurrentAverageHourlyOnDemandSpend"),
                    }
                )

        return json.dumps(
            {
                "term": term,
                "payment_option": payment_option,
                "estimated_annual_savings_usd": summary.get("EstimatedSavingsAmount"),
                "estimated_savings_pct": summary.get("EstimatedSavingsPercentage"),
                "current_on_demand_spend_usd": summary.get("CurrentOnDemandSpend"),
                "recommendations": recommendations[:10],  # top 10
            },
            indent=2,
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 2: Reserved Instance recommendations ─────────────────────────────────

def get_reserved_instance_recommendations(service: str = "Amazon EC2") -> str:
    """
    Get Reserved Instance purchase recommendations for a given service.
    Common services: 'Amazon EC2', 'Amazon RDS', 'Amazon ElastiCache'
    """
    ce = get_ce_client()
    try:
        resp = ce.get_reservation_purchase_recommendation(
            Service=service,
            LookbackPeriodInDays="THIRTY_DAYS",
            TermInYears="ONE_YEAR",
            PaymentOption="NO_UPFRONT",
        )
        recs = []
        for r in resp.get("Recommendations", []):
            for detail in r.get("RecommendationDetails", []):
                recs.append(
                    {
                        "instance_type": detail.get("InstanceDetails", {})
                        .get("EC2InstanceDetails", {})
                        .get("InstanceType"),
                        "region": detail.get("InstanceDetails", {})
                        .get("EC2InstanceDetails", {})
                        .get("Region"),
                        "recommended_units": detail.get("RecommendedNumberOfInstancesToPurchase"),
                        "estimated_monthly_savings_usd": detail.get("EstimatedMonthlySavingsAmount"),
                        "estimated_break_even_months": detail.get("EstimatedBreakEvenInMonths"),
                        "upfront_cost_usd": detail.get("UpfrontCost"),
                    }
                )
        summary = resp.get("Recommendations", [{}])[0].get("RecommendationSummary", {}) if resp.get("Recommendations") else {}
        return json.dumps(
            {
                "service": service,
                "total_estimated_monthly_savings_usd": summary.get("TotalEstimatedMonthlySavingsAmount"),
                "recommendations": recs[:10],
            },
            indent=2,
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 3: EC2 rightsizing recommendations ───────────────────────────────────

def get_rightsizing_recommendations() -> str:
    """
    Get EC2 rightsizing recommendations — identify over-provisioned or idle instances.
    """
    ce = get_ce_client()
    try:
        resp = ce.get_rightsizing_recommendation(
            Service="AmazonEC2",
            Configuration={
                "RecommendationTarget": "CROSS_INSTANCE_FAMILY",
                "BenefitsConsidered": True,
            },
        )
        recs = []
        for r in resp.get("RightsizingRecommendations", []):
            current = r.get("CurrentInstance", {})
            rtype = r.get("RightsizingType")
            detail = {}
            if rtype == "MODIFY":
                mod = r.get("ModifyRecommendationDetail", {})
                targets = mod.get("TargetInstances", [])
                if targets:
                    t = targets[0]
                    detail = {
                        "recommended_instance_type": t.get("ResourceDetails", {})
                        .get("EC2ResourceDetails", {})
                        .get("InstanceType"),
                        "estimated_monthly_savings_usd": t.get("EstimatedMonthlySavings", {}).get("Value"),
                    }
            elif rtype == "TERMINATE":
                term = r.get("TerminateRecommendationDetail", {})
                detail = {
                    "estimated_monthly_savings_usd": term.get("EstimatedMonthlySavings", {}).get("Value"),
                    "action": "TERMINATE (idle instance)",
                }

            recs.append(
                {
                    "instance_id": current.get("ResourceId"),
                    "instance_type": current.get("ResourceDetails", {})
                    .get("EC2ResourceDetails", {})
                    .get("InstanceType"),
                    "monthly_cost_usd": current.get("MonthlyCost"),
                    "recommendation_type": rtype,
                    **detail,
                }
            )

        return json.dumps(
            {
                "total_recommendations": len(recs),
                "recommendations": recs[:20],
            },
            indent=2,
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 4: Idle/underutilized resource scan ──────────────────────────────────

def scan_idle_resources() -> str:
    """
    Scan for idle/unattached resources: unattached EBS volumes, unused Elastic IPs,
    stopped EC2 instances still incurring storage costs.
    """
    session = get_boto3_session()
    ec2 = session.client("ec2")
    findings = []

    # Unattached EBS volumes
    try:
        vols = ec2.describe_volumes(Filters=[{"Name": "status", "Values": ["available"]}])
        for v in vols.get("Volumes", []):
            findings.append(
                {
                    "resource_type": "EBS Volume",
                    "resource_id": v["VolumeId"],
                    "size_gb": v["Size"],
                    "volume_type": v["VolumeType"],
                    "region": session.region_name,
                    "issue": "Unattached — incurring storage cost",
                    "estimated_monthly_cost_usd": round(v["Size"] * 0.10, 2),  # ~$0.10/GB for gp2
                }
            )
    except Exception as e:
        findings.append({"resource_type": "EBS", "error": str(e)})

    # Unused Elastic IPs
    try:
        eips = ec2.describe_addresses()
        for eip in eips.get("Addresses", []):
            if not eip.get("AssociationId"):
                findings.append(
                    {
                        "resource_type": "Elastic IP",
                        "resource_id": eip.get("AllocationId"),
                        "public_ip": eip.get("PublicIp"),
                        "issue": "Unassociated — $0.005/hr charge applies",
                        "estimated_monthly_cost_usd": round(0.005 * 24 * 30, 2),
                    }
                )
    except Exception as e:
        findings.append({"resource_type": "Elastic IP", "error": str(e)})

    # Stopped EC2 instances (still paying for EBS)
    try:
        instances = ec2.describe_instances(
            Filters=[{"Name": "instance-state-name", "Values": ["stopped"]}]
        )
        for r in instances.get("Reservations", []):
            for i in r.get("Instances", []):
                name = next(
                    (t["Value"] for t in i.get("Tags", []) if t["Key"] == "Name"), i["InstanceId"]
                )
                findings.append(
                    {
                        "resource_type": "EC2 Instance (stopped)",
                        "resource_id": i["InstanceId"],
                        "name": name,
                        "instance_type": i["InstanceType"],
                        "issue": "Stopped but EBS volumes still incurring cost",
                    }
                )
    except Exception as e:
        findings.append({"resource_type": "EC2 stopped", "error": str(e)})

    return json.dumps(
        {"idle_resources_found": len(findings), "findings": findings}, indent=2
    )
