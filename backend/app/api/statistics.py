from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.db_models import StatisticalAnalysisJob, AuditLog
from backend.app.schemas.api_schemas import (
    DescriptiveStatsResponse, HistogramDataResponse, BoxPlotDataResponse,
    CorrelationHeatmapResponse, HypothesisTestRequest, HypothesisTestResponse
)
from backend.app.services.stats_engine import (
    get_analysis_dataframe, calculate_descriptive_stats,
    get_histogram_with_kde, get_box_plot_stats,
    get_correlation_matrix, get_scatter_analysis, run_hypothesis_test,
    NUMERICAL_FEATURES, MODERN_NUMERICAL_FEATURES
)

router = APIRouter(prefix="/statistics", tags=["Statistical Analysis Engine"])

@router.get("/features", response_model=List[str])
def get_available_features(dataset: str = Query("historical_2015_16")):
    return MODERN_NUMERICAL_FEATURES if dataset == "udise_2025_26" else NUMERICAL_FEATURES

@router.get("/descriptive", response_model=DescriptiveStatsResponse)
def get_descriptive_stats(
    feature: str = Query("estimated_household_income_annual"),
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data available for selected filter.")
    return calculate_descriptive_stats(df, feature)

@router.get("/histogram", response_model=HistogramDataResponse)
def get_histogram(
    feature: str = Query("estimated_household_income_annual"),
    bins: int = Query(25, ge=5, le=100),
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data available for selected filter.")
    return get_histogram_with_kde(df, feature, n_bins=bins)

@router.get("/boxplot", response_model=BoxPlotDataResponse)
def get_boxplot(
    feature: str = Query("estimated_household_income_annual"),
    group_by: Optional[str] = Query("state_name"),
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data available for selected filter.")
    grp = None if group_by == "None" or state != "All" else group_by
    single_label = state if state != "All" else "National"
    return get_box_plot_stats(df, feature, group_by=grp, single_label=single_label)

@router.get("/scatter")
def get_scatter(
    x_feature: str = Query("schools_with_electricity_pct"),
    y_feature: str = Query("overall_literacy"),
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data available for selected filter.")
    try:
        return get_scatter_analysis(df, x_feature=x_feature, y_feature=y_feature)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/correlation", response_model=CorrelationHeatmapResponse)
def get_correlation(
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data available for selected filter.")
    return get_correlation_matrix(df)

@router.post("/hypothesis-test", response_model=HypothesisTestResponse)
def execute_hypothesis_test(
    req: HypothesisTestRequest,
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No district records available.")
    
    result = run_hypothesis_test(df, req.dict())

    # Record job in DB
    job = StatisticalAnalysisJob(
        test_type=result["test_type"],
        feature_x=req.feature_x,
        feature_y=req.feature_y,
        test_statistic=result["test_statistic"],
        p_value=result["p_value"],
        degrees_of_freedom=result.get("degrees_of_freedom"),
        null_hypothesis=result["null_hypothesis"],
        alternative_hypothesis=result["alternative_hypothesis"],
        is_significant=result["is_significant"],
        alpha=result["alpha"],
        conclusion=result["conclusion"],
        metrics_json=result["details"]
    )
    db.add(job)
    db.commit()

    return result

