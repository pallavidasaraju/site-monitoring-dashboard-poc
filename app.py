"""
app.py — Clinical Site Monitoring Dashboard
Streamlit POC for IQVIA Clinical Research Associate I application.

Demonstrates:
- SDV completion rates and ICF verification by site
- Protocol deviation tracking and CAPA status
- Site risk scoring (SDV gaps, deviations, CAPA burden)
- CAPA tracker by site and status
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sample_data import (
    generate_monitoring_data,
    compute_sdv_rates,
    get_protocol_deviations,
    compute_site_risk_score,
    get_capa_tracker,
)

# ── page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Clinical Site Monitoring Dashboard",
    page_icon="🏥",
    layout="wide",
)

st.title("Clinical Site Monitoring Dashboard")
st.markdown(
    "SDV completion, protocol deviation tracking, site risk scoring, and CAPA monitoring "
    "— IQVIA Clinical Research Associate I POC by Pallavi Dasaraju."
)

# ── load data ──────────────────────────────────────────────────────────────────
df = generate_monitoring_data()
sdv = compute_sdv_rates(df)
deviations = get_protocol_deviations(df)
risk = compute_site_risk_score(df)

# ── KPI metrics ────────────────────────────────────────────────────────────────
total_subjects = len(df)
sdv_complete_rate = round(df["sdv_complete"].mean() * 100, 1)
total_deviations = df["n_deviations"].sum()
open_capas = df[df["capa_open"] == True].shape[0]
critical_sites = len(risk[risk["risk_tier"].astype(str) == "Critical"])

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Subjects Monitored", total_subjects)
col2.metric("SDV Completion Rate", f"{sdv_complete_rate}%")
col3.metric("Protocol Deviations", int(total_deviations))
col4.metric("Open CAPAs", open_capas)
col5.metric("Critical Risk Sites", critical_sites)

st.divider()

# ── tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "SDV Status",
    "Protocol Deviations",
    "Site Risk Scoring",
    "CAPA Tracker",
])


# ── Tab 1: SDV Status ──────────────────────────────────────────────────────────
with tab1:
    st.subheader("Source Data Verification (SDV) Completion by Site")
    st.markdown(
        "Tracks the proportion of subjects with fully completed SDV at each site. "
        "Sites below 75% SDV completion are flagged for follow-up at the next monitoring visit."
    )

    fig_sdv = px.bar(
        sdv.sort_values("sdv_completion_rate"),
        x="sdv_completion_rate",
        y="site",
        orientation="h",
        color="sdv_completion_rate",
        color_continuous_scale=["#d73027", "#fee090", "#1a9850"],
        title="SDV Completion Rate by Site (%)",
        labels={"sdv_completion_rate": "SDV Completion (%)", "site": "Site"},
    )
    fig_sdv.add_vline(x=75, line_dash="dash", line_color="red", annotation_text="75% threshold")
    st.plotly_chart(fig_sdv, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Average SDV % by Site")
        fig_avg = px.bar(
            sdv.sort_values("avg_sdv_pct"),
            x="avg_sdv_pct",
            y="site",
            orientation="h",
            color="avg_sdv_pct",
            color_continuous_scale="Blues",
            title="Average SDV % Across Subjects by Site",
        )
        st.plotly_chart(fig_avg, use_container_width=True)

    with col_b:
        st.subheader("ICF Verification Rate by Site")
        fig_icf = px.bar(
            sdv.sort_values("icf_verification_rate"),
            x="icf_verification_rate",
            y="site",
            orientation="h",
            color="icf_verification_rate",
            color_continuous_scale=["#d73027", "#74c476"],
            title="ICF Verification Rate by Site (%)",
        )
        st.plotly_chart(fig_icf, use_container_width=True)

    st.subheader("SDV Data Table")
    st.dataframe(sdv.style.background_gradient(subset=["sdv_completion_rate"], cmap="RdYlGn"), use_container_width=True)


# ── Tab 2: Protocol Deviations ─────────────────────────────────────────────────
with tab2:
    st.subheader("Protocol Deviation Tracker")
    st.markdown(
        "Tracks protocol deviations by type and site, including open CAPA counts. "
        "This mirrors the deviation monitoring and CAPA identification performed during CRA site visits."
    )

    if len(deviations) > 0:
        fig_dev = px.bar(
            deviations,
            x="count",
            y="deviation_type",
            orientation="h",
            color="site",
            title="Protocol Deviations by Type and Site",
            labels={"count": "Count", "deviation_type": "Deviation Type"},
        )
        st.plotly_chart(fig_dev, use_container_width=True)

        # Deviations by site
        site_dev = df.groupby("site")["n_deviations"].sum().reset_index(name="total_deviations")
        fig_site_dev = px.bar(
            site_dev.sort_values("total_deviations", ascending=False),
            x="site",
            y="total_deviations",
            color="total_deviations",
            color_continuous_scale="Reds",
            title="Total Deviations by Site",
        )
        st.plotly_chart(fig_site_dev, use_container_width=True)

        st.subheader("Deviation Details with Open CAPAs")
        st.dataframe(deviations, use_container_width=True)
    else:
        st.success("No protocol deviations recorded in current monitoring cycle.")


# ── Tab 3: Site Risk Scoring ───────────────────────────────────────────────────
with tab3:
    st.subheader("Site Risk Scoring Dashboard")
    st.markdown(
        "Composite risk scores based on SDV completion gaps, protocol deviation rates, "
        "CAPA burden, ICF verification rates, and SAE timeliness. "
        "Critical and High risk sites require priority monitoring attention."
    )

    # Risk tier distribution
    tier_counts = risk["risk_tier"].astype(str).value_counts().reset_index()
    tier_counts.columns = ["risk_tier", "count"]
    tier_order = ["Low", "Medium", "High", "Critical"]
    tier_counts["risk_tier"] = pd.Categorical(tier_counts["risk_tier"], categories=tier_order, ordered=True)
    tier_counts = tier_counts.sort_values("risk_tier")

    fig_tier = px.bar(
        tier_counts,
        x="risk_tier",
        y="count",
        color="risk_tier",
        color_discrete_map={"Low": "#1a9850", "Medium": "#fee090", "High": "#f46d43", "Critical": "#d73027"},
        title="Site Risk Tier Distribution",
    )
    st.plotly_chart(fig_tier, use_container_width=True)

    # Risk score scatter
    fig_scatter = px.scatter(
        risk,
        x="sdv_complete_rate",
        y="avg_deviations",
        color="risk_tier",
        size="risk_score",
        hover_name="site",
        color_discrete_map={"Low": "#1a9850", "Medium": "#fee090", "High": "#f46d43", "Critical": "#d73027"},
        title="SDV Rate vs Protocol Deviation Rate by Site (size = risk score)",
        labels={
            "sdv_complete_rate": "SDV Completion Rate (%)",
            "avg_deviations": "Avg Protocol Deviations per Subject",
        },
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    st.subheader("Site Risk Score Table")
    st.dataframe(
        risk.style.background_gradient(subset=["risk_score"], cmap="RdYlGn_r"),
        use_container_width=True,
    )


# ── Tab 4: CAPA Tracker ────────────────────────────────────────────────────────
with tab4:
    st.subheader("CAPA Status Tracker")
    st.markdown(
        "Tracks corrective and preventive action (CAPA) status across sites. "
        "Open and Overdue CAPAs are flagged for priority follow-up at the next monitoring visit."
    )

    capa_df = df[df["capa_status"].notna()].copy()

    if len(capa_df) > 0:
        # CAPA status distribution
        capa_status_counts = capa_df["capa_status"].value_counts().reset_index()
        capa_status_counts.columns = ["capa_status", "count"]

        fig_capa_status = px.pie(
            capa_status_counts,
            names="capa_status",
            values="count",
            title="CAPA Status Distribution",
            color="capa_status",
            color_discrete_map={
                "Open": "#d73027",
                "In Progress": "#f46d43",
                "Overdue": "#7b2d8b",
                "Completed": "#74c476",
                "Verified": "#1a9850",
            },
        )
        st.plotly_chart(fig_capa_status, use_container_width=True)

        # CAPA by site
        capa_site = capa_df.groupby(["site", "capa_status"]).size().reset_index(name="count")
        fig_capa_site = px.bar(
            capa_site,
            x="site",
            y="count",
            color="capa_status",
            barmode="stack",
            title="CAPA Status by Site",
            color_discrete_map={
                "Open": "#d73027",
                "In Progress": "#f46d43",
                "Overdue": "#7b2d8b",
                "Completed": "#74c476",
                "Verified": "#1a9850",
            },
        )
        st.plotly_chart(fig_capa_site, use_container_width=True)

        # CAPA tracker table
        tracker = get_capa_tracker(df)
        if len(tracker) > 0:
            st.subheader("CAPA Summary by Site")
            st.dataframe(tracker, use_container_width=True)

        # Priority CAPA list
        overdue = capa_df[capa_df["capa_status"].isin(["Open", "Overdue"])][
            ["subject_id", "site", "visit_type", "deviation_type", "capa_status", "visit_date"]
        ].copy()
        if len(overdue) > 0:
            st.subheader(f"Priority CAPAs — Open & Overdue ({len(overdue)} items)")
            st.dataframe(overdue, use_container_width=True)
    else:
        st.success("No open CAPAs in current dataset.")

st.divider()
st.caption(
    "Clinical Site Monitoring Dashboard — POC built by Pallavi Dasaraju for the "
    "IQVIA Clinical Research Associate I role. Data is entirely synthetic."
)
