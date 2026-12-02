import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
import pandas as pd

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.db_models import (
    User, SystemSetting, DatasetRegistry, ETLJob, MLModel, FundingScenario, AuditLog
)
from backend.app.services.report_generator import ReportGenerator
from backend.app.services.stats_engine import get_analysis_dataframe

router = APIRouter(prefix="/reports", tags=["Reports & Analytical Exports"])


def _check_export_permission(db: Session, current_user: User):
    """Enforce Admin system setting `allow_analyst_exports` cleanly on backend."""
    if current_user.role == "Admin":
        return
    setting = db.query(SystemSetting).filter(SystemSetting.setting_key == "allow_analyst_exports").first()
    if setting and str(setting.setting_value).strip().lower() == "false":
        raise HTTPException(
            status_code=403,
            detail="Exports are currently disabled for Analysts by an Administrator."
        )


@router.get("/excel")
def download_excel_report(
    state: str = Query("All"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and stream formatted multi-tab Excel report."""
    _check_export_permission(db, current_user)
    output = ReportGenerator.generate_excel_summary(db, state=state)
    data = output.getvalue()
    if not data:
        raise HTTPException(status_code=500, detail="Generated Excel workbook was empty.")
    scope = state if state and state != "All" else "All India"
    db.add(AuditLog(user_email=current_user.email, action="REPORT_EXPORT_XLSX", entity=scope, details=f"Exported Excel workbook ({scope})"))
    db.commit()
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_National_Report_2026.xlsx"'},
    )


@router.get("/pdf")
def download_pdf_report(
    state: str = Query("All"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and stream publication-quality PDF audit report."""
    _check_export_permission(db, current_user)
    output = ReportGenerator.generate_pdf_report(db, state=state)
    data = output.getvalue()
    if not data:
        raise HTTPException(status_code=500, detail="Generated PDF report was empty.")
    scope = state if state and state != "All" else "All India"
    db.add(AuditLog(user_email=current_user.email, action="REPORT_EXPORT_PDF", entity=scope, details=f"Exported PDF analytical report ({scope})"))
    db.commit()
    return Response(
        content=data,
        media_type="application/pdf",
        headers={'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_Executive_Audit_Report.pdf"'},
    )


@router.get("/csv")
def download_csv_data(
    dataset: str = Query("udise_2025_26"),
    state: str = Query("All"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download district analytics as CSV for selected dataset (`udise_2025_26` or `historical_2015_16`)."""
    _check_export_permission(db, current_user)
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="Selected dataset contains zero records.")
    csv_str = df.to_csv(index=False)
    filename = (
        "SCHOLARINSIGHT_UDISE_2025_26_Districts.csv"
        if dataset == "udise_2025_26"
        else "SCHOLARINSIGHT_Historical_Districts_Cleaned.csv"
    )
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@router.get("/ml-csv")
def download_ml_evaluation_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export saved ML models, metrics, schema version, and CV scores as CSV."""
    _check_export_permission(db, current_user)
    models = db.query(MLModel).order_by(MLModel.created_at.desc()).all()
    rows = []
    for m in models:
        mets = m.metrics or {}
        rows.append({
            "model_name": m.model_name,
            "algorithm": m.algorithm,
            "task_type": m.task_type,
            "target_variable": m.target_variable,
            "dataset": mets.get("dataset", ""),
            "is_proxy_task": mets.get("is_proxy_task", False),
            "train_score": round(float(m.train_score or 0), 4),
            "test_score": round(float(m.test_score or 0), 4),
            "r2_or_accuracy": mets.get("r2_score", mets.get("accuracy")),
            "mae": mets.get("mae"),
            "mse": mets.get("mse"),
            "rmse": mets.get("rmse"),
            "cv_mean": mets.get("cv_mean_r2", mets.get("cv_mean")),
            "n_train": mets.get("n_train"),
            "n_test": mets.get("n_test"),
            "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S") if m.created_at else "",
        })
    df = pd.DataFrame(rows)
    return Response(
        content=df.to_csv(index=False),
        media_type="text/csv",
        headers={'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_ML_Evaluations.csv"'},
    )


@router.get("/funding-csv")
def download_funding_scenarios_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export policy funding simulation scenarios as CSV (explicitly labelled as simulation estimates)."""
    _check_export_permission(db, current_user)
    scenarios = db.query(FundingScenario).order_by(FundingScenario.created_at.desc()).all()
    rows = [
        {
            "scenario_name": s.scenario_name,
            "academic_year_baseline": s.academic_year,
            "simulation_note": "Mathematical proxy simulation (not DBT disbursement data)",
            "income_ceiling_inr": s.income_ceiling_inr,
            "merit_cutoff_pct": s.merit_cutoff_pct,
            "target_coverage_rate_pct": s.target_coverage_rate_pct,
            "budget_allocated_crores": round((s.total_budget_allocated_inr or 0) / 1e7, 2),
            "estimated_beneficiaries": s.estimated_beneficiaries_count,
            "simulated_demand_crores": round((s.estimated_disbursement_inr or 0) / 1e7, 2),
            "variance_crores": round((s.variance_inr or 0) / 1e7, 2),
            "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S") if s.created_at else "",
        }
        for s in scenarios
    ]
    df = pd.DataFrame(rows)
    return Response(
        content=df.to_csv(index=False),
        media_type="text/csv",
        headers={'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_Funding_Simulations.csv"'},
    )


@router.get("/etl-csv")
def download_etl_quality_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export dataset registry and ETL preprocessing history as CSV."""
    _check_export_permission(db, current_user)
    datasets = db.query(DatasetRegistry).order_by(DatasetRegistry.id.asc()).all()
    rows = [
        {
            "id": d.id,
            "dataset_key": d.dataset_key,
            "title": d.title,
            "source_name": d.source_name,
            "reference_year": d.collection_date,
            "version": d.version,
            "row_count": d.row_count,
            "column_count": d.column_count,
            "status": d.status,
            "file_path": d.file_path,
            "updated_at": d.updated_at.strftime("%Y-%m-%d %H:%M:%S") if d.updated_at else "",
        }
        for d in datasets
    ]
    df = pd.DataFrame(rows)
    return Response(
        content=df.to_csv(index=False),
        media_type="text/csv",
        headers={'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_Dataset_Registry_Quality.csv"'},
    )
