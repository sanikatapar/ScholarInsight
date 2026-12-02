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
import datetime
import re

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
    res = pipeline.run_pipeline(pipeline_config=run_cfg, db=db, user_email=current_user.email)

    # Register cleaned CSV artifact in DatasetRegistry if requested so it appears immediately in Explore Data
    cleaned_rel = res.get("cleaned_file_path")
    if cleaned_rel:
        safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", run_cfg["dataset_name"]).strip("_")
        cleaned_key = f"cleaned_{safe_slug}"
        abs_cleaned = os.path.join(settings.BASE_DIR, cleaned_rel)
        existing_cleaned = db.query(DatasetRegistry).filter(DatasetRegistry.dataset_key == cleaned_key).first()
        src_title = run_cfg["dataset_name"]
        if dataset_id is not None:
            src_ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
            if src_ds:
                src_title = src_ds.title
        if existing_cleaned:
            existing_cleaned.row_count = res["rows_after"]
            existing_cleaned.column_count = len(res["columns"])
            existing_cleaned.file_size_bytes = os.path.getsize(abs_cleaned) if os.path.exists(abs_cleaned) else 0
            existing_cleaned.quality_summary = {
                "missing_cells": res["profile_after"]["total_nulls"],
                "duplicate_rows": res["profile_after"]["duplicate_rows"],
                "invalid_entries": res["profile_after"]["invalid_values"],
                "transformations": res["transformations_log"],
            }
            existing_cleaned.updated_at = datetime.datetime.utcnow()
            db.commit()
            res["cleaned_dataset_id"] = existing_cleaned.id
        else:
            new_cleaned = DatasetRegistry(
                dataset_key=cleaned_key,
                title=f"{src_title} (ETL Cleaned)",
                source_name=f"Processed from {src_title}",
                author=current_user.full_name,
                license="Processed Analytical Output",
                version="1.0 (Cleaned)",
                file_path=cleaned_rel,
                row_count=res["rows_after"],
                column_count=len(res["columns"]),
                file_size_bytes=os.path.getsize(abs_cleaned) if os.path.exists(abs_cleaned) else 0,
                collection_date="Processed Copy",
                category="ETL Preprocessed",
                provenance_notes=f"Cleaned via ETL pipeline by {current_user.email}. Original dataset untouched.",
                quality_summary={
                    "missing_cells": res["profile_after"]["total_nulls"],
                    "duplicate_rows": res["profile_after"]["duplicate_rows"],
                    "invalid_entries": res["profile_after"]["invalid_values"],
                    "transformations": res["transformations_log"],
                },
                status="Active",
                updated_at=datetime.datetime.utcnow(),
            )
            db.add(new_cleaned)
            db.commit()
            db.refresh(new_cleaned)
            res["cleaned_dataset_id"] = new_cleaned.id

    return res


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


@router.post("/combine")
def combine_datasets(
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only Combine / Merge two registered tabular datasets on a canonical join key without altering source files."""
    left_id = payload.get("left_dataset_id")
    right_id = payload.get("right_dataset_id")
    if not left_id or not right_id:
        raise HTTPException(status_code=400, detail="Both left_dataset_id and right_dataset_id are required.")
    if int(left_id) == int(right_id):
        raise HTTPException(status_code=400, detail="Select two distinct datasets to combine.")

    df_left, key_left = _resolve_etl_dataframe(db, dataset_id=int(left_id))
    df_right, key_right = _resolve_etl_dataframe(db, dataset_id=int(right_id))

    join_key = str(payload.get("join_key") or "state_name").strip()
    if join_key not in df_left.columns:
        raise HTTPException(status_code=400, detail=f"Join key '{join_key}' not found in primary dataset '{key_left}'.")
    right_key = str(payload.get("right_join_key") or join_key).strip()
    if right_key not in df_right.columns:
        raise HTTPException(status_code=400, detail=f"Join key '{right_key}' not found in secondary dataset '{key_right}'.")

    how = str(payload.get("how") or "inner").lower()
    if how not in ("inner", "left", "outer"):
        how = "inner"

    from scripts.common_normalizer import normalize_state_name

    df_l = df_left.copy()
    df_r = df_right.copy()
    if "state" in join_key.lower():
        df_l["_merge_key"] = df_l[join_key].astype(str).apply(normalize_state_name)
        df_r["_merge_key"] = df_r[right_key].astype(str).apply(normalize_state_name)
    else:
        df_l["_merge_key"] = df_l[join_key].astype(str).str.strip().str.lower()
        df_r["_merge_key"] = df_r[right_key].astype(str).str.strip().str.lower()

    # Deduplicate right side on merge key to avoid Cartesian blowups unless multiple allowed
    df_r_clean = df_r.drop_duplicates(subset=["_merge_key"]).copy()
    merged = df_l.merge(df_r_clean, on="_merge_key", how=how, suffixes=("", f"_{key_right[:14]}"))
    merged = merged.drop(columns=["_merge_key"])

    if merged.empty:
        raise HTTPException(status_code=400, detail=f"Merge produced 0 matching rows on key '{join_key}'. Verify key values.")

    output_name = str(payload.get("output_name") or f"Combined {key_left} + {key_right}").strip()
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", output_name.lower()).strip("_")[:48] or "combined_dataset"
    ts_tag = datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    combined_key = f"combined_{slug}_{ts_tag}"
    filename = f"combined_{slug}_{ts_tag}.csv"
    abs_out = os.path.join(settings.PROCESSED_DATA_DIR, filename)
    rel_out = os.path.join("data", "processed", filename)
    merged.to_csv(abs_out, index=False)

    from backend.app.models.db_models import AuditLog

    new_ds = DatasetRegistry(
        dataset_key=combined_key,
        title=output_name,
        source_name=f"ETL Merged ({key_left} ⋈ {key_right} on {join_key})",
        author=current_user.full_name,
        license="Combined Analytical Dataset",
        version="1.0 (Combined)",
        file_path=rel_out,
        row_count=int(len(merged)),
        column_count=int(len(merged.columns)),
        file_size_bytes=os.path.getsize(abs_out),
        collection_date="Combined ETL Output",
        category="ETL Preprocessed",
        provenance_notes=f"Merged {key_left} ({len(df_l)} rows) + {key_right} ({len(df_r)} rows) via {how} join on '{join_key}'.",
        quality_summary={
            "missing_cells": int(merged.isna().sum().sum()),
            "duplicate_rows": int(merged.duplicated().sum()),
            "join_key": join_key,
            "join_type": how,
        },
        status="Active",
        updated_at=datetime.datetime.utcnow(),
    )
    db.add(new_ds)
    db.add(ETLJob(
        dataset_name=output_name,
        step_name=f"Combine Datasets ({how} join on {join_key})",
        transformations_applied=[f"Merged {len(df_l)} × {len(df_r)} rows -> {len(merged)} rows × {len(merged.columns)} cols."],
        rows_before=int(len(df_l)),
        rows_after=int(len(merged)),
        status="SUCCESS",
    ))
    db.add(AuditLog(
        user_email=current_user.email,
        action="ETL_DATASETS_COMBINED",
        entity=output_name,
        details=f"Combined {key_left} and {key_right} on '{join_key}' ({how} join) -> {len(merged)} rows.",
    ))
    db.commit()
    db.refresh(new_ds)

    return {
        "combined_dataset_id": new_ds.id,
        "dataset_key": combined_key,
        "title": output_name,
        "rows_after": int(len(merged)),
        "column_count": int(len(merged.columns)),
        "columns": [str(c) for c in merged.columns],
        "file_path": rel_out,
        "sample": merged.head(10).fillna("").to_dict(orient="records"),
    }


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
