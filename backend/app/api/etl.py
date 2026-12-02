import os
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import pandas as pd

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.security import require_role
from backend.app.models.db_models import ETLJob, DatasetRegistry, User
from backend.app.services.etl_pipeline import ETLPipeline
from backend.app.services.stats_engine import get_analysis_dataframe

router = APIRouter(prefix="/etl", tags=["Data Upload & ETL Laboratory"])


def _resolve_etl_dataframe(db: Session, dataset: str = "udise_2025_26", dataset_id: Optional[int] = None):
    """Resolve DataFrame safely from a registered dataset ID or canonical dataset vintage without mutating source files."""
    if dataset_id is not None:
        ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
        if not ds:
            raise HTTPException(status_code=404, detail="Registered dataset not found.")
        abs_path = ds.file_path if os.path.isabs(ds.file_path) else os.path.join(settings.BASE_DIR, ds.file_path)
        if not os.path.exists(abs_path):
            raise HTTPException(status_code=404, detail="Backing dataset file not found on disk.")
        ext = os.path.splitext(abs_path)[1].lower()
        if ext == ".csv":
            df = pd.read_csv(abs_path)
        elif ext in (".xlsx", ".xls"):
            df = pd.read_excel(abs_path)
        else:
            raise HTTPException(status_code=400, detail=f"ETL preprocessing supports tabular CSV/Excel files (got '{ext}').")
        return df, ds.dataset_key

    df = get_analysis_dataframe(db, dataset=dataset)
    if df.empty:
        raise HTTPException(status_code=404, detail="No dataset available for ETL preview.")
    return df, dataset


@router.get("/preview")
def preview_dataset(
    dataset: str = Query("udise_2025_26"),
    dataset_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    df, resolved_key = _resolve_etl_dataframe(db, dataset=dataset, dataset_id=dataset_id)
    pipeline = ETLPipeline(df)
    profile = pipeline.get_summary_profile(df)
    sample = df.head(15).fillna("").to_dict(orient="records")

    return {
        "dataset_key": resolved_key,
        "profile": profile,
        "sample": sample,
        "columns": [str(c) for c in df.columns],
    }


@router.post("/run")
def run_etl_pipeline(
    config: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    dataset = str(config.get("dataset", "udise_2025_26"))
    dataset_id = config.get("dataset_id")
    df, resolved_key = _resolve_etl_dataframe(db, dataset=dataset, dataset_id=dataset_id)

    run_cfg = {
        **config,
        "dataset_name": config.get("dataset_name") or resolved_key,
    }
    pipeline = ETLPipeline(df)
    return pipeline.run_pipeline(pipeline_config=run_cfg, db=db, user_email=current_user.email)


@router.get("/download-cleaned")
def download_cleaned_dataset(
    dataset_key: str = Query("udise_2025_26"),
):
    import re
    safe_key = re.sub(r"[^a-zA-Z0-9_-]+", "_", dataset_key).strip("_") or "dataset"
    filename = f"cleaned_{safe_key}.csv"
    abs_path = os.path.join(settings.PROCESSED_DATA_DIR, filename)
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="No cleaned dataset artifact generated yet for this key.")
    return FileResponse(abs_path, media_type="text/csv", filename=filename)


@router.get("/jobs")
def get_etl_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    jobs = db.query(ETLJob).order_by(ETLJob.created_at.desc()).limit(20).all()
    return [
        {
            "id": j.id,
            "dataset_name": j.dataset_name,
            "step_name": j.step_name,
            "rows_before": j.rows_before,
            "rows_after": j.rows_after,
            "missing_imputed_count": j.missing_imputed_count,
            "outliers_handled_count": j.outliers_handled_count,
            "execution_time_ms": j.execution_time_ms,
            "status": j.status,
            "transformations_applied": j.transformations_applied,
            "created_at": j.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
        for j in jobs
    ]
