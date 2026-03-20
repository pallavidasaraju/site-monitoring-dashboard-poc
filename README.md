# Site Monitoring Dashboard POC

A Python/Streamlit proof-of-concept demonstrating clinical trial site monitoring capabilities for a CRA role — SDV completion tracking, protocol deviation logging, monitoring visit report (MVR) management, and site performance dashboards.

## What It Does

- **SDV Tracking** — site-level source data verification completion rates and outstanding queries
- **Protocol Deviation Log** — deviation severity tracking with CAPA status monitoring
- **MVR Dashboard** — monitoring visit report pipeline with overdue visit alerts
- **Site Performance** — composite site health scoring for CRA portfolio management

## Architecture

```
site-monitoring-dashboard-poc/
├── app.py              # Streamlit dashboard
├── sample_data.py      # Synthetic data generators
├── tests/
│   └── test_site_monitoring.py
├── requirements.txt
└── README.md
```

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests

```bash
pytest tests/ -v
```

Built by Pallavi Dasaraju as a proof of concept for the Clinical Research Associate I role at IQVIA.
