from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.services.stats_engine import get_analysis_dataframe

router = APIRouter(prefix="/eda", tags=["Exploratory Data Analysis"])

HISTORICAL_EDA_METRICS = [
    "overall_literacy", "female_literacy", "urban_pop_pct",
    "schools_with_electricity_pct", "schools_with_computer_pct",
    "pupil_teacher_ratio", "estimated_household_income_annual",
    "composite_educational_index",
]

MODERN_EDA_METRICS = [
    "infrastructure_composite_pct", "digital_readiness_pct",
    "electricity_pct", "computer_pct", "internet_pct",
    "smart_classroom_func_pct", "overall_ptr",
    "dropout_secondary_pct", "transition_middle_to_sec_pct", "pgi_score",
]


@router.get("/profile")
def get_eda_profile(
    state: str = "All",
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db),
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data available.")

    total_rows, total_cols = df.shape
    missing_series = df.isnull().sum()
    missing_summary = {col: int(cnt) for col, cnt in missing_series.items() if cnt > 0}

    key_metrics = [
        km for km in (MODERN_EDA_METRICS if dataset == "udise_2025_26" else HISTORICAL_EDA_METRICS)
        if km in df.columns
    ]

    missing_by_column = []
    summaries = []
    for km in key_metrics:
        miss_cnt = int(df[km].isnull().sum())
        miss_pct = round((miss_cnt / max(total_rows, 1)) * 100, 2)
        missing_by_column.append({
            "feature": km,
            "missing_count": miss_cnt,
            "missing_pct": miss_pct,
            "completeness_pct": round(100.0 - miss_pct, 2),
        })
        s = df[km].dropna()
        if not s.empty:
            summaries.append({
                "feature": km,
                "mean": round(float(s.mean()), 2),
                "std": round(float(s.std()), 2) if len(s) > 1 else 0.0,
                "min": round(float(s.min()), 2),
                "q25": round(float(s.quantile(0.25)), 2),
                "median": round(float(s.median()), 2),
                "q75": round(float(s.quantile(0.75)), 2),
                "max": round(float(s.max()), 2),
                "missing": miss_cnt,
            })

    corr = df[key_metrics].corr().round(3).fillna(0.0).to_dict() if len(key_metrics) >= 2 else {}

    return {
        "dataset": dataset,
        "dataset_name": (
            "UDISE+ 2025–26 District Profile"
            if dataset == "udise_2025_26"
            else "District-level Education & Demographics Master (2011 / 2015–16)"
        ),
        "total_districts": total_rows,
        "total_attributes": total_cols,
        "missing_summary": missing_summary,
        "missing_by_column": missing_by_column,
        "key_metrics_summary": summaries,
        "correlations": corr,
    }
