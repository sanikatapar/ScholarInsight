import os
import re
import io
import json
import datetime
from typing import List, Optional, Dict, Any
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_role
from backend.app.models.db_models import DatasetRegistry, ETLJob, AuditLog, User, SystemSetting
from backend.app.schemas.api_schemas import DatasetRegistryResponse

router = APIRouter(prefix="/datasets", tags=["Dataset Management & Provenance"])

UPLOAD_DIR = os.path.join(settings.DATA_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def _get_max_upload_bytes(db: Session) -> int:
    setting = db.query(SystemSetting).filter(SystemSetting.setting_key == "max_upload_size_mb").first()
    try:
        mb = int(setting.setting_value) if setting else 25
    except (ValueError, TypeError):
        mb = 25
    return max(mb, 1) * 1024 * 1024


def _parse_uploaded_tabular(filename: str, content: bytes, required_columns_raw: Optional[str] = None) -> Dict[str, Any]:
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext or 'unknown'}'. Allowed formats: .csv, .xlsx, .xls"
        )
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        if ext == ".csv":
            try:
                df = pd.read_csv(io.BytesIO(content))
            except UnicodeDecodeError:
                df = pd.read_csv(io.BytesIO(content), encoding="latin-1")
        else:
            df = pd.read_excel(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unable to parse tabular file: {exc}")

    if df.empty or len(df.columns) == 0:
        raise HTTPException(status_code=400, detail="Dataset contains zero rows or zero columns.")

    # Clean whitespace in column names
    df.columns = [str(c).strip() for c in df.columns]
    cols = list(df.columns)

    req_cols = [c.strip() for c in (required_columns_raw or "").split(",") if c.strip()]
    missing_req = [c for c in req_cols if c not in cols]

    missing_total = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())

    # Detect invalid/mixed entries: object columns where >= 60% of non-null values look numeric but some do not
    invalid_entries = 0
    invalid_details: List[str] = []
    column_profiles = []
    for c in cols:
        s = df[c]
        null_cnt = int(s.isna().sum())
        non_null = s.dropna()
        dtype_str = str(s.dtype)
        col_invalid = 0
        if not pd.api.types.is_numeric_dtype(s) and len(non_null) > 0:
            coerced = pd.to_numeric(non_null.astype(str).str.replace(",", "").str.strip(), errors="coerce")
            num_valid = int(coerced.notna().sum())
            num_fail = int(coerced.isna().sum())
            if num_valid > 0 and num_fail > 0 and (num_valid / len(non_null)) >= 0.6:
                col_invalid = num_fail
                invalid_entries += num_fail
                invalid_details.append(f"Column '{c}' has {num_fail} non-numeric entries among numeric values.")
        column_profiles.append({
            "name": c,
            "dtype": dtype_str,
            "missing_count": null_cnt,
            "unique_count": int(non_null.nunique()),
            "invalid_count": col_invalid,
        })

    validation_errors = []
    if missing_req:
        validation_errors.append(f"Missing required columns: {', '.join(missing_req)}")

    preview_df = df.head(15).copy()
    preview_rows = json.loads(preview_df.to_json(orient="records", date_format="iso"))

    return {
        "df": df,
        "ext": ext,
        "columns": cols,
        "row_count": int(len(df)),
        "column_count": int(len(cols)),
        "missing_cells": missing_total,
        "duplicate_rows": duplicate_rows,
        "invalid_entries": invalid_entries,
        "invalid_details": invalid_details,
        "validation_passed": len(validation_errors) == 0,
        "validation_errors": validation_errors,
        "column_profiles": column_profiles,
        "preview_rows": preview_rows,
    }


def _bump_version(ver: Optional[str]) -> str:
    if not ver:
        return "2.0"
    m = re.search(r"(\d+)(?:\.(\d+))?", ver)
    if not m:
        return f"{ver}.2"
    major = int(m.group(1)) + 1
    return f"{major}.0"


@router.get("", response_model=List[DatasetRegistryResponse])
def get_datasets(db: Session = Depends(get_db)):
    return db.query(DatasetRegistry).order_by(DatasetRegistry.id.asc()).all()


@router.get("/{dataset_id}", response_model=DatasetRegistryResponse)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return ds


def _safe_abs_dataset_path(stored_path: str) -> str:
    abs_path = stored_path if os.path.isabs(stored_path) else os.path.join(settings.BASE_DIR, stored_path)
    real_base = os.path.realpath(settings.BASE_DIR)
    real_target = os.path.realpath(abs_path)
    if not (real_target == real_base or real_target.startswith(real_base + os.sep)):
        raise HTTPException(status_code=403, detail="Invalid dataset file path.")
    return real_target


@router.get("/{dataset_id}/preview")
def preview_registered_dataset(dataset_id: int, limit: int = 20, db: Session = Depends(get_db)):
    ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    abs_path = _safe_abs_dataset_path(ds.file_path)
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="Backing dataset file not found on disk")

    ext = os.path.splitext(abs_path)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(abs_path, nrows=limit)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(abs_path, nrows=limit)
    else:
        return {"columns": [], "rows": [], "note": f"Preview not supported for {ext} files."}

    rows = json.loads(df.to_json(orient="records", date_format="iso"))
    return {
        "dataset_id": ds.id,
        "title": ds.title,
        "version": ds.version,
        "columns": list(df.columns),
        "rows": rows,
        "quality_summary": ds.quality_summary,
    }


@router.get("/{dataset_id}/explore")
def explore_registered_dataset(
    dataset_id: int,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
    db: Session = Depends(get_db),
):
    """Searchable, paginated exploration & numeric profiling for any registered tabular dataset (uploaded or ETL-cleaned)."""
    ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    abs_path = _safe_abs_dataset_path(ds.file_path)
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="Backing dataset file not found on disk")

    ext = os.path.splitext(abs_path)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(abs_path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(abs_path)
    else:
        raise HTTPException(status_code=400, detail=f"Tabular exploration not supported for '{ext}' files.")

    if search and search.strip():
        q = search.strip().lower()
        mask = df.apply(lambda row: row.astype(str).str.lower().str.contains(q, regex=False).any(), axis=1)
        df_filtered = df[mask]
    else:
        df_filtered = df

    total_filtered = int(len(df_filtered))
    safe_page = max(1, page)
    safe_size = min(max(1, page_size), 200)
    start = (safe_page - 1) * safe_size
    page_df = df_filtered.iloc[start:start + safe_size]

    numeric_cols = [str(c) for c in df.select_dtypes(include=["number"]).columns]
    missing_counts = {str(k): int(v) for k, v in df.isna().sum().items() if int(v) > 0}

    numeric_stats = {}
    for col in numeric_cols[:8]:
        s = pd.to_numeric(df_filtered[col], errors="coerce").dropna()
        if not s.empty:
            numeric_stats[col] = {
                "mean": round(float(s.mean()), 2),
                "median": round(float(s.median()), 2),
                "min": round(float(s.min()), 2),
                "max": round(float(s.max()), 2),
            }

    return {
        "dataset": {
            "id": ds.id,
            "dataset_key": ds.dataset_key,
            "title": ds.title,
            "source_name": ds.source_name,
            "version": ds.version,
            "collection_date": ds.collection_date,
            "category": ds.category,
            "status": ds.status,
            "total_rows": int(len(df)),
            "total_columns": int(len(df.columns)),
        },
        "columns": [str(c) for c in df.columns],
        "numeric_columns": numeric_cols,
        "missing_counts": missing_counts,
        "numeric_stats": numeric_stats,
        "total_filtered": total_filtered,
        "page": safe_page,
        "page_size": safe_size,
        "rows": json.loads(page_df.to_json(orient="records", date_format="iso")),
    }


@router.post("/preview")
async def preview_upload(
    file: UploadFile = File(...),
    required_columns: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Validate CSV/Excel file, inspect missing/duplicate/invalid entries, and preview rows prior to import."""
    content = await file.read()
    max_bytes = _get_max_upload_bytes(db)
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds configured maximum size ({max_bytes // (1024*1024)} MB).")

    parsed = _parse_uploaded_tabular(file.filename or "upload.csv", content, required_columns)
    return {
        "filename": file.filename,
        "file_size_bytes": len(content),
        "row_count": parsed["row_count"],
        "column_count": parsed["column_count"],
        "columns": parsed["columns"],
        "missing_cells": parsed["missing_cells"],
        "duplicate_rows": parsed["duplicate_rows"],
        "invalid_entries": parsed["invalid_entries"],
        "invalid_details": parsed["invalid_details"],
        "validation_passed": parsed["validation_passed"],
        "validation_errors": parsed["validation_errors"],
        "column_profiles": parsed["column_profiles"],
        "preview_rows": parsed["preview_rows"],
    }


@router.post("/upload", response_model=DatasetRegistryResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(""),
    source_name: str = Form("Uploaded Official Record"),
    reference_year: str = Form("2025-26"),
    category: str = Form("Education"),
    required_columns: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only CSV/Excel dataset import with quality validation, versioning, ETL job & audit logging."""
    content = await file.read()
    max_bytes = _get_max_upload_bytes(db)
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds maximum allowed size ({max_bytes // (1024*1024)} MB).")

    parsed = _parse_uploaded_tabular(file.filename or "dataset.csv", content, required_columns)
    if not parsed["validation_passed"]:
        raise HTTPException(status_code=400, detail="; ".join(parsed["validation_errors"]))

    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:48] or "dataset"
    timestamp_tag = datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    dataset_key = f"{slug}_{timestamp_tag}"
    safe_filename = f"{dataset_key}{parsed['ext']}"
    abs_save_path = os.path.join(UPLOAD_DIR, safe_filename)
    rel_save_path = os.path.join("data", "uploads", safe_filename)

    with open(abs_save_path, "wb") as f:
        f.write(content)

    quality_summary = {
        "missing_cells": parsed["missing_cells"],
        "duplicate_rows": parsed["duplicate_rows"],
        "invalid_entries": parsed["invalid_entries"],
        "invalid_details": parsed["invalid_details"],
        "columns": parsed["columns"],
    }

    ds = DatasetRegistry(
        dataset_key=dataset_key,
        title=title.strip(),
        source_name=source_name.strip(),
        author=current_user.full_name,
        license="Uploaded Managed Dataset",
        version="1.0",
        file_path=rel_save_path,
        row_count=parsed["row_count"],
        column_count=parsed["column_count"],
        file_size_bytes=len(content),
        collection_date=reference_year.strip(),
        category=category.strip() or "Education",
        provenance_notes=description.strip() or f"Imported by {current_user.email}",
        quality_summary=quality_summary,
        status="Active",
        updated_at=datetime.datetime.utcnow(),
    )
    db.add(ds)

    job = ETLJob(
        dataset_name=title.strip(),
        step_name="Dataset Upload & Validation",
        transformations_applied={
            "format": parsed["ext"],
            "missing_cells": parsed["missing_cells"],
            "duplicate_rows": parsed["duplicate_rows"],
            "invalid_entries": parsed["invalid_entries"],
        },
        rows_before=parsed["row_count"],
        rows_after=parsed["row_count"],
        missing_imputed_count=0,
        outliers_handled_count=parsed["invalid_entries"],
        execution_time_ms=12.0,
        status="SUCCESS",
    )
    db.add(job)

    audit = AuditLog(
        user_email=current_user.email,
        action="DATASET_UPLOADED",
        entity=f"Dataset: {title.strip()}",
        details=f"Imported {parsed['row_count']} rows x {parsed['column_count']} cols (v1.0, {parsed['ext']}).",
    )
    db.add(audit)
    db.commit()
    db.refresh(ds)
    return ds


@router.put("/{dataset_id}", response_model=DatasetRegistryResponse)
async def update_or_replace_dataset(
    dataset_id: int,
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    source_name: Optional[str] = Form(None),
    reference_year: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    required_columns: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only update of dataset metadata and/or replacement of CSV/Excel file with version increment."""
    ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if title is not None and title.strip():
        ds.title = title.strip()
    if description is not None:
        ds.provenance_notes = description.strip()
    if source_name is not None and source_name.strip():
        ds.source_name = source_name.strip()
    if reference_year is not None and reference_year.strip():
        ds.collection_date = reference_year.strip()
    if category is not None and category.strip():
        ds.category = category.strip()
    if status is not None and status in ("Active", "Historical", "Archived"):
        ds.status = status

    new_version = _bump_version(ds.version)
    rows_before = ds.row_count

    if file is not None and file.filename:
        content = await file.read()
        max_bytes = _get_max_upload_bytes(db)
        if len(content) > max_bytes:
            raise HTTPException(status_code=400, detail=f"File exceeds max size ({max_bytes // (1024*1024)} MB).")

        parsed = _parse_uploaded_tabular(file.filename, content, required_columns)
        if not parsed["validation_passed"]:
            raise HTTPException(status_code=400, detail="; ".join(parsed["validation_errors"]))

        timestamp_tag = datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S")
        safe_filename = f"{ds.dataset_key}_v{new_version.replace('.', '_')}_{timestamp_tag}{parsed['ext']}"
        abs_save_path = os.path.join(UPLOAD_DIR, safe_filename)
        rel_save_path = os.path.join("data", "uploads", safe_filename)
        with open(abs_save_path, "wb") as f:
            f.write(content)

        # Clean old uploaded file if inside data/uploads
        old_abs = os.path.join(settings.BASE_DIR, ds.file_path)
        if old_abs.startswith(UPLOAD_DIR) and os.path.exists(old_abs):
            try:
                os.remove(old_abs)
            except OSError:
                pass

        ds.file_path = rel_save_path
        ds.row_count = parsed["row_count"]
        ds.column_count = parsed["column_count"]
        ds.file_size_bytes = len(content)
        ds.quality_summary = {
            "missing_cells": parsed["missing_cells"],
            "duplicate_rows": parsed["duplicate_rows"],
            "invalid_entries": parsed["invalid_entries"],
            "invalid_details": parsed["invalid_details"],
            "columns": parsed["columns"],
        }

        db.add(ETLJob(
            dataset_name=ds.title,
            step_name=f"Dataset Replace (v{new_version})",
            transformations_applied={"format": parsed["ext"], "missing_cells": parsed["missing_cells"]},
            rows_before=rows_before,
            rows_after=parsed["row_count"],
            status="SUCCESS",
        ))

    ds.version = new_version
    ds.updated_at = datetime.datetime.utcnow()

    db.add(AuditLog(
        user_email=current_user.email,
        action="DATASET_UPDATED",
        entity=f"Dataset: {ds.title}",
        details=f"Updated dataset ID {ds.id} to version {ds.version}.",
    ))
    db.commit()
    db.refresh(ds)
    return ds


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only dataset removal. Cleans up files stored in data/uploads while preserving core raw system archives."""
    ds = db.query(DatasetRegistry).filter(DatasetRegistry.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    title = ds.title
    abs_path = _safe_abs_dataset_path(ds.file_path)
    is_cleaned_copy = os.path.basename(abs_path).startswith("cleaned_") and abs_path.startswith(os.path.realpath(settings.PROCESSED_DATA_DIR))
    if (abs_path.startswith(os.path.realpath(UPLOAD_DIR)) or is_cleaned_copy) and os.path.exists(abs_path):
        try:
            os.remove(abs_path)
        except OSError:
            pass

    db.delete(ds)
    db.add(AuditLog(
        user_email=current_user.email,
        action="DATASET_DELETED",
        entity=f"Dataset: {title}",
        details=f"Deleted dataset registry entry ID {dataset_id} ({title}).",
    ))
    db.commit()
    return {"message": f"Dataset '{title}' deleted.", "deleted_id": dataset_id}
