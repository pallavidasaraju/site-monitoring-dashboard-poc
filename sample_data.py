"""
sample_data.py — Synthetic data generator for Clinical Site Monitoring Dashboard POC.

Generates realistic (but entirely synthetic) data for:
- Clinical trial site monitoring visits (SIV, routine, close-out)
- Source data verification (SDV) completion rates
- Protocol deviation and CAPA tracking
- Site risk scoring for CRA monitoring
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# ── reproducibility ────────────────────────────────────────────────────────────
random.seed(42)
np.random.seed(42)

# ── constants ──────────────────────────────────────────────────────────────────
SITES = [f"SITE-{i:02d}" for i in range(1, 17)]

COUNTRIES = ["UK", "Germany", "France", "Spain", "Netherlands", "Belgium", "Italy", "Sweden"]

VISIT_TYPES = ["Site Initiation Visit", "Routine Monitoring Visit", "Close-Out Visit"]

VISIT_STATUSES = ["Planned", "Completed", "Report Pending", "Report Issued", "Overdue"]

DEVIATION_TYPES = [
    "Informed consent not obtained prior to procedure",
    "Protocol eligibility criteria not met",
    "IP storage temperature excursion",
    "SAE not reported within required timeframe",
    "Prohibited concomitant medication",
    "Missed study visit window",
    "eCRF data entry error not corrected",
    "Delegation log not updated",
]

CAPA_STATUSES = ["Open", "In Progress", "Completed", "Overdue", "Verified"]

THERAPEUTIC_AREAS = ["Oncology", "Cardiology", "Neurology", "Endocrinology", "Immunology"]

INVESTIGATORS = [f"Dr. Investigator {i}" for i in range(1, 13)]


def generate_monitoring_data(n: int = 80) -> pd.DataFrame:
    """
    Generate synthetic clinical site monitoring visit and subject-level data.

    Each row represents a subject record at a monitoring visit, capturing
    SDV completion, protocol deviations, and CAPA status.

    Parameters
    ----------
    n : int
        Number of subject-visit records to generate (default 80).

    Returns
    -------
    pd.DataFrame
        Subject-level monitoring data including SDV status, deviations, and CAPA.
    """
    records = []
    base_date = datetime(2024, 1, 1)

    for i in range(n):
        site = random.choice(SITES)
        visit_type = random.choice(VISIT_TYPES)
        visit_date = base_date + timedelta(days=random.randint(0, 400))
        sdv_complete = random.random() > 0.25
        n_deviations = random.choices([0, 0, 0, 1, 1, 2, 3], weights=[35, 20, 15, 15, 8, 5, 2])[0]
        capa_open = n_deviations > 0 and random.random() > 0.4

        if capa_open:
            capa_status = random.choice(["Open", "In Progress", "Overdue"])
        elif n_deviations > 0:
            capa_status = random.choice(["Completed", "Verified"])
        else:
            capa_status = None

        icf_verified = random.random() > 0.05
        ip_accountable = random.random() > 0.08
        sae_reported = random.random() > 0.03

        records.append({
            "subject_id": f"SUBJ-{i + 1:04d}",
            "site": site,
            "country": random.choice(COUNTRIES),
            "therapeutic_area": random.choice(THERAPEUTIC_AREAS),
            "investigator": random.choice(INVESTIGATORS),
            "visit_type": visit_type,
            "visit_date": visit_date.strftime("%Y-%m-%d"),
            "sdv_complete": sdv_complete,
            "sdv_pct": random.uniform(80, 100) if sdv_complete else random.uniform(20, 79),
            "n_deviations": n_deviations,
            "deviation_type": random.choice(DEVIATION_TYPES) if n_deviations > 0 else None,
            "capa_open": capa_open,
            "capa_status": capa_status,
            "icf_verified": icf_verified,
            "ip_accountable": ip_accountable,
            "sae_reported_timely": sae_reported,
            "mvr_issued": visit_date + timedelta(days=random.randint(3, 14)),
        })

    return pd.DataFrame(records)


def compute_sdv_rates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute SDV completion rates by site.

    Parameters
    ----------
    df : pd.DataFrame
        Monitoring data from generate_monitoring_data().

    Returns
    -------
    pd.DataFrame
        Site-level SDV completion statistics.
    """
    sdv_stats = (
        df.groupby("site")
        .agg(
            total_subjects=("subject_id", "count"),
            sdv_complete_count=("sdv_complete", "sum"),
            avg_sdv_pct=("sdv_pct", "mean"),
            icf_verified_count=("icf_verified", "sum"),
            ip_accountable_count=("ip_accountable", "sum"),
        )
        .reset_index()
    )
    sdv_stats["sdv_completion_rate"] = (
        sdv_stats["sdv_complete_count"] / sdv_stats["total_subjects"] * 100
    ).round(1)
    sdv_stats["avg_sdv_pct"] = sdv_stats["avg_sdv_pct"].round(1)
    sdv_stats["icf_verification_rate"] = (
        sdv_stats["icf_verified_count"] / sdv_stats["total_subjects"] * 100
    ).round(1)
    return sdv_stats.sort_values("sdv_completion_rate").reset_index(drop=True)


def get_protocol_deviations(df: pd.DataFrame) -> pd.DataFrame:
    """
    Get protocol deviation records with CAPA status.

    Parameters
    ----------
    df : pd.DataFrame
        Monitoring data from generate_monitoring_data().

    Returns
    -------
    pd.DataFrame
        Records where at least one protocol deviation was observed.
    """
    deviations = df[df["n_deviations"] > 0].copy()
    deviation_summary = (
        deviations.groupby(["site", "deviation_type"])
        .agg(
            count=("subject_id", "count"),
            capa_open_count=("capa_open", "sum"),
        )
        .reset_index()
        .sort_values("count", ascending=False)
        .reset_index(drop=True)
    )
    return deviation_summary


def compute_site_risk_score(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute site risk scores based on SDV rates, deviations, and CAPA status.

    Higher risk scores indicate sites requiring increased monitoring attention.

    Parameters
    ----------
    df : pd.DataFrame
        Monitoring data from generate_monitoring_data().

    Returns
    -------
    pd.DataFrame
        Site-level risk scores and risk tier classification.
    """
    site_stats = (
        df.groupby("site")
        .agg(
            total_subjects=("subject_id", "count"),
            sdv_complete_rate=("sdv_complete", "mean"),
            avg_deviations=("n_deviations", "mean"),
            capa_open_rate=("capa_open", "mean"),
            icf_verification_rate=("icf_verified", "mean"),
            ip_accountability_rate=("ip_accountable", "mean"),
            sae_timeliness_rate=("sae_reported_timely", "mean"),
        )
        .reset_index()
    )

    # Risk scoring: higher score = higher risk
    sdv_risk = (1 - site_stats["sdv_complete_rate"]) * 30
    deviation_risk = site_stats["avg_deviations"].clip(0, 3) / 3 * 25
    capa_risk = site_stats["capa_open_rate"] * 20
    icf_risk = (1 - site_stats["icf_verification_rate"]) * 15
    sae_risk = (1 - site_stats["sae_timeliness_rate"]) * 10

    site_stats["risk_score"] = (
        sdv_risk + deviation_risk + capa_risk + icf_risk + sae_risk
    ).clip(0, 100).round(1)

    site_stats["risk_tier"] = pd.cut(
        site_stats["risk_score"],
        bins=[0, 20, 40, 65, 100],
        labels=["Low", "Medium", "High", "Critical"],
        include_lowest=True,
    )

    cols = [
        "site", "total_subjects", "sdv_complete_rate", "avg_deviations",
        "capa_open_rate", "risk_score", "risk_tier",
    ]
    result = site_stats[cols].copy()
    result["sdv_complete_rate"] = (result["sdv_complete_rate"] * 100).round(1)
    result["capa_open_rate"] = (result["capa_open_rate"] * 100).round(1)
    result["avg_deviations"] = result["avg_deviations"].round(2)
    return result.sort_values("risk_score", ascending=False).reset_index(drop=True)


def get_capa_tracker(df: pd.DataFrame) -> pd.DataFrame:
    """
    Get CAPA tracker summary with open, in-progress, and overdue counts by site.

    Parameters
    ----------
    df : pd.DataFrame
        Monitoring data from generate_monitoring_data().

    Returns
    -------
    pd.DataFrame
        CAPA status breakdown by site.
    """
    capa_df = df[df["capa_status"].notna()].copy()
    tracker = (
        capa_df.groupby(["site", "capa_status"])
        .size()
        .reset_index(name="count")
        .pivot_table(index="site", columns="capa_status", values="count", fill_value=0)
        .reset_index()
    )
    return tracker


# ── entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = generate_monitoring_data()
    print(f"Monitoring records: {len(df)}")
    print(f"\nSDV rates:\n{compute_sdv_rates(df).head()}")
    print(f"\nProtocol deviations:\n{get_protocol_deviations(df).head()}")
    print(f"\nSite risk scores:\n{compute_site_risk_score(df).head()}")
    print(f"\nCAPA tracker:\n{get_capa_tracker(df).head()}")
