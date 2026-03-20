"""
tests/test_monitoring.py — Unit tests for Clinical Site Monitoring Dashboard POC.
"""

import pytest
import pandas as pd
import numpy as np
from sample_data import (
    generate_monitoring_data,
    compute_sdv_rates,
    get_protocol_deviations,
    compute_site_risk_score,
    get_capa_tracker,
)


# ── Monitoring data tests ──────────────────────────────────────────────────────

class TestMonitoringData:

    def test_returns_dataframe(self):
        df = generate_monitoring_data()
        assert isinstance(df, pd.DataFrame)

    def test_default_length(self):
        df = generate_monitoring_data()
        assert len(df) == 80

    def test_custom_length(self):
        df = generate_monitoring_data(n=20)
        assert len(df) == 20

    def test_required_columns(self):
        df = generate_monitoring_data()
        required = [
            "subject_id", "site", "visit_type", "sdv_complete",
            "n_deviations", "capa_open", "capa_status",
            "icf_verified", "ip_accountable", "sae_reported_timely",
        ]
        for col in required:
            assert col in df.columns, f"Missing column: {col}"

    def test_subject_ids_unique(self):
        df = generate_monitoring_data()
        assert df["subject_id"].nunique() == len(df)

    def test_sdv_complete_is_boolean(self):
        df = generate_monitoring_data()
        assert df["sdv_complete"].dtype == bool

    def test_capa_open_is_boolean(self):
        df = generate_monitoring_data()
        assert df["capa_open"].dtype == bool

    def test_n_deviations_nonnegative(self):
        df = generate_monitoring_data()
        assert (df["n_deviations"] >= 0).all()

    def test_sdv_pct_range(self):
        df = generate_monitoring_data()
        assert df["sdv_pct"].between(0, 100).all()

    def test_valid_visit_types(self):
        df = generate_monitoring_data()
        valid = {"Site Initiation Visit", "Routine Monitoring Visit", "Close-Out Visit"}
        assert set(df["visit_type"]).issubset(valid)

    def test_capa_status_null_for_no_deviations(self):
        df = generate_monitoring_data()
        no_dev = df[df["n_deviations"] == 0]
        # capa_status should be None for subjects with no deviations
        assert no_dev["capa_status"].isna().all()

    def test_reproducibility(self):
        import random as _random
        import numpy as _np
        _random.seed(42)
        _np.random.seed(42)
        df1 = generate_monitoring_data(n=10)
        _random.seed(42)
        _np.random.seed(42)
        df2 = generate_monitoring_data(n=10)
        pd.testing.assert_frame_equal(df1, df2)


# ── SDV rates tests ────────────────────────────────────────────────────────────

class TestSDVRates:

    def test_returns_dataframe(self):
        df = generate_monitoring_data()
        result = compute_sdv_rates(df)
        assert isinstance(result, pd.DataFrame)

    def test_required_columns(self):
        df = generate_monitoring_data()
        result = compute_sdv_rates(df)
        required = [
            "site", "total_subjects", "sdv_complete_count",
            "avg_sdv_pct", "sdv_completion_rate",
        ]
        for col in required:
            assert col in result.columns, f"Missing column: {col}"

    def test_completion_rate_range(self):
        df = generate_monitoring_data()
        result = compute_sdv_rates(df)
        assert result["sdv_completion_rate"].between(0, 100).all()

    def test_avg_sdv_pct_range(self):
        df = generate_monitoring_data()
        result = compute_sdv_rates(df)
        assert result["avg_sdv_pct"].between(0, 100).all()

    def test_sdv_complete_count_le_total(self):
        df = generate_monitoring_data()
        result = compute_sdv_rates(df)
        assert (result["sdv_complete_count"] <= result["total_subjects"]).all()

    def test_total_subjects_matches_data(self):
        df = generate_monitoring_data()
        result = compute_sdv_rates(df)
        assert result["total_subjects"].sum() == len(df)


# ── Protocol deviations tests ──────────────────────────────────────────────────

class TestProtocolDeviations:

    def test_returns_dataframe(self):
        df = generate_monitoring_data()
        result = get_protocol_deviations(df)
        assert isinstance(result, pd.DataFrame)

    def test_required_columns(self):
        df = generate_monitoring_data()
        result = get_protocol_deviations(df)
        if len(result) > 0:
            required = ["site", "deviation_type", "count", "capa_open_count"]
            for col in required:
                assert col in result.columns, f"Missing column: {col}"

    def test_count_nonnegative(self):
        df = generate_monitoring_data()
        result = get_protocol_deviations(df)
        if len(result) > 0:
            assert (result["count"] >= 0).all()

    def test_capa_count_le_total_count(self):
        df = generate_monitoring_data()
        result = get_protocol_deviations(df)
        if len(result) > 0:
            assert (result["capa_open_count"] <= result["count"]).all()


# ── Site risk score tests ──────────────────────────────────────────────────────

class TestSiteRiskScore:

    def test_returns_dataframe(self):
        df = generate_monitoring_data()
        result = compute_site_risk_score(df)
        assert isinstance(result, pd.DataFrame)

    def test_required_columns(self):
        df = generate_monitoring_data()
        result = compute_site_risk_score(df)
        required = ["site", "risk_score", "risk_tier", "avg_deviations", "capa_open_rate"]
        for col in required:
            assert col in result.columns, f"Missing column: {col}"

    def test_risk_score_range(self):
        df = generate_monitoring_data()
        result = compute_site_risk_score(df)
        assert result["risk_score"].between(0, 100).all()

    def test_risk_tier_valid_categories(self):
        df = generate_monitoring_data()
        result = compute_site_risk_score(df)
        valid = {"Low", "Medium", "High", "Critical"}
        non_null = result["risk_tier"].dropna().astype(str)
        assert set(non_null).issubset(valid)

    def test_sorted_by_risk_descending(self):
        df = generate_monitoring_data()
        result = compute_site_risk_score(df)
        scores = result["risk_score"].tolist()
        assert scores == sorted(scores, reverse=True), "Risk scores should be sorted descending"

    def test_high_capa_rate_increases_risk(self):
        df = generate_monitoring_data()
        result = compute_site_risk_score(df)
        high_risk = result[result["risk_tier"].astype(str).isin(["High", "Critical"])]
        low_risk = result[result["risk_tier"].astype(str) == "Low"]
        if len(high_risk) > 0 and len(low_risk) > 0:
            assert high_risk["risk_score"].mean() > low_risk["risk_score"].mean()


# ── CAPA tracker tests ─────────────────────────────────────────────────────────

class TestCapaTracker:

    def test_returns_dataframe(self):
        df = generate_monitoring_data()
        result = get_capa_tracker(df)
        assert isinstance(result, pd.DataFrame)

    def test_site_column_present(self):
        df = generate_monitoring_data()
        result = get_capa_tracker(df)
        if len(result) > 0:
            assert "site" in result.columns

    def test_values_nonnegative(self):
        df = generate_monitoring_data()
        result = get_capa_tracker(df)
        if len(result) > 0:
            numeric_cols = result.select_dtypes(include=[np.number]).columns
            assert (result[numeric_cols] >= 0).all().all()
