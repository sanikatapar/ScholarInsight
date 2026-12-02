import sys
import os
import re
import sqlite3
import datetime
from typing import Dict, Any, List
import fastapi
from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.security import require_role
from backend.app.models.db_models import (
    User, DatasetRegistry, ETLJob, District, UdiseDistrict2025,
    MLModel, AuditLog, SystemSetting, ScholarshipScheme
)

router = APIRouter(prefix="/admin", tags=["System Monitoring & Platform Settings"])

BACKUP_DIR = os.path.join(settings.DATA_DIR, "backups")
os.makedirs(BACKUP_DIR, exist_ok=True)


@router.get("/system-info")
def get_system_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only overview of platform health, users, datasets, processing jobs, and runtime metrics."""
    db_file = os.path.join(settings.DATA_DIR, "scholarinsight.db")
    db_size_mb = round(os.path.getsize(db_file) / (1024 * 1024), 2) if os.path.exists(db_file) else 0.0

    users = db.query(User).all()
    datasets = db.query(DatasetRegistry).all()
    jobs = db.query(ETLJob).order_by(ETLJob.created_at.desc()).limit(10).all()

    return {
        "runtime": {
            "python_version": sys.version.split()[0],
            "fastapi_version": fastapi.__version__,
            "database_engine": "SQLite",
            "database_size_mb": db_size_mb,
            "server_time_utc": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        },
        "counts": {
            "total_users": len(users),
            "active_users": sum(1 for u in users if u.is_active),
            "admin_users": sum(1 for u in users if u.role == "Admin"),
            "analyst_users": sum(1 for u in users if u.role == "Analyst"),
            "total_datasets": len(datasets),
            "active_datasets": sum(1 for d in datasets if d.status == "Active"),
            "uploaded_datasets": sum(1 for d in datasets if str(d.file_path).startswith("data/uploads")),
            "udise_2025_26_districts": db.query(UdiseDistrict2025).count(),
            "baseline_districts": db.query(District).count(),
            "trained_ml_models": db.query(MLModel).count(),
            "scholarship_schemes": db.query(ScholarshipScheme).count(),
            "total_etl_jobs": db.query(ETLJob).count(),
            "audit_events": db.query(AuditLog).count(),
        },
        "recent_jobs": [
            {
                "id": j.id,
                "dataset_name": j.dataset_name,
                "step_name": j.step_name,
                "rows_before": j.rows_before,
                "rows_after": j.rows_after,
                "status": j.status,
                "created_at": j.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for j in jobs
        ],
    }


@router.get("/settings")
def get_system_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.id.asc()).all()
    return [
        {
            "setting_key": r.setting_key,
            "setting_value": r.setting_value,
            "category": r.category,
            "label": r.label,
            "description": r.description,
            "updated_by": r.updated_by,
            "updated_at": r.updated_at.strftime("%Y-%m-%d %H:%M:%S") if r.updated_at else None,
        }
        for r in rows
    ]


@router.put("/settings")
def update_system_settings(
    updates: Dict[str, str] = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only update of persistent platform settings."""
    if not updates:
        raise HTTPException(status_code=400, detail="No settings provided.")

    existing = {r.setting_key: r for r in db.query(SystemSetting).all()}
    updated_keys: List[str] = []

    for key, raw_val in updates.items():
        if key not in existing:
            raise HTTPException(status_code=400, detail=f"Unknown setting key: '{key}'")
        val_str = str(raw_val).strip()

        # Validate constrained settings
        if key == "default_dataset_vintage" and val_str not in ("udise_2025_26", "historical_2015_16"):
            raise HTTPException(status_code=400, detail="default_dataset_vintage must be 'udise_2025_26' or 'historical_2015_16'")
        if key == "max_upload_size_mb":
            try:
                num = int(val_str)
                if num < 1 or num > 200:
                    raise ValueError()
            except ValueError:
                raise HTTPException(status_code=400, detail="max_upload_size_mb must be an integer between 1 and 200")
        if key == "anomaly_contamination_pct":
            try:
                num = int(val_str)
                if num < 1 or num > 25:
                    raise ValueError()
            except ValueError:
                raise HTTPException(status_code=400, detail="anomaly_contamination_pct must be an integer between 1 and 25")
        if key == "allow_analyst_exports" and val_str.lower() not in ("true", "false"):
            raise HTTPException(status_code=400, detail="allow_analyst_exports must be 'true' or 'false'")

        row = existing[key]
        row.setting_value = val_str.lower() if key == "allow_analyst_exports" else val_str
        row.updated_by = current_user.email
        row.updated_at = datetime.datetime.utcnow()
        updated_keys.append(key)

    db.add(AuditLog(
        user_email=current_user.email,
        action="SYSTEM_SETTINGS_UPDATED",
        entity="Platform Settings",
        details=f"Updated settings: {', '.join(updated_keys)}",
    ))
    db.commit()
    return {"message": "Platform settings saved", "updated_keys": updated_keys}


def _safe_backup_path(filename: str) -> str:
    if not re.match(r"^[a-zA-Z0-9._-]+\.db$", filename or ""):
        raise HTTPException(status_code=400, detail="Invalid backup filename.")
    real_dir = os.path.realpath(BACKUP_DIR)
    target = os.path.realpath(os.path.join(BACKUP_DIR, filename))
    if not target.startswith(real_dir + os.sep):
        raise HTTPException(status_code=403, detail="Access denied for backup file path.")
    return target


@router.get("/backups")
def list_database_backups(
    current_user: User = Depends(require_role(["Admin"])),
):
    """Admin-only list of SQLite database snapshots inside data/backups."""
    files = []
    for fname in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if not fname.endswith(".db"):
            continue
        fp = os.path.join(BACKUP_DIR, fname)
        stat = os.stat(fp)
        files.append({
            "filename": fname,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "created_at": datetime.datetime.utcfromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S UTC"),
        })
    return files


@router.post("/backups/create")
def create_database_backup(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Create a consistent online atomic SQLite database backup using sqlite3.Connection.backup()."""
    user_email = current_user.email
    live_db = os.path.join(settings.DATA_DIR, "scholarinsight.db")
    if not os.path.exists(live_db):
        raise HTTPException(status_code=404, detail="Primary SQLite database file not found.")

    ts = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    backup_name = f"scholarinsight_backup_{ts}.db"
    backup_path = os.path.join(BACKUP_DIR, backup_name)

    src_conn = sqlite3.connect(live_db)
    dst_conn = sqlite3.connect(backup_path)
    try:
        with dst_conn:
            src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    size_mb = round(os.path.getsize(backup_path) / (1024 * 1024), 2)
    db.add(AuditLog(
        user_email=user_email,
        action="DATABASE_BACKUP_CREATED",
        entity=backup_name,
        details=f"Created atomic SQLite backup ({size_mb} MB).",
    ))
    db.commit()
    return {"message": "Database backup created", "filename": backup_name, "size_mb": size_mb}


@router.get("/backups/{filename}/download")
def download_database_backup(
    filename: str,
    current_user: User = Depends(require_role(["Admin"])),
):
    target = _safe_backup_path(filename)
    if not os.path.exists(target):
        raise HTTPException(status_code=404, detail="Backup file not found.")
    return FileResponse(target, media_type="application/octet-stream", filename=filename)


@router.post("/backups/{filename}/restore")
def restore_database_backup(
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    """Validate snapshot integrity and atomically restore SQLite DB after saving a pre-restore safety copy."""
    user_email = current_user.email
    src_path = _safe_backup_path(filename)
    if not os.path.exists(src_path):
        raise HTTPException(status_code=404, detail="Backup file not found.")

    live_db = os.path.join(settings.DATA_DIR, "scholarinsight.db")
    if not os.path.exists(live_db):
        raise HTTPException(status_code=404, detail="Live database file not found.")

    # Verify backup file integrity before restoring
    chk_conn = sqlite3.connect(src_path)
    try:
        check_res = chk_conn.execute("PRAGMA integrity_check").fetchone()
        if not check_res or check_res[0].lower() != "ok":
            raise HTTPException(status_code=400, detail="Backup file failed SQLite integrity check.")
    finally:
        chk_conn.close()

    # Create pre-restore safety snapshot
    ts = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safety_name = f"pre_restore_safety_{ts}.db"
    safety_path = os.path.join(BACKUP_DIR, safety_name)

    live_conn = sqlite3.connect(live_db)
    safe_conn = sqlite3.connect(safety_path)
    try:
        with safe_conn:
            live_conn.backup(safe_conn)
    finally:
        safe_conn.close()
        live_conn.close()

    db.close()

    # Perform online atomic restore
    bkp_conn = sqlite3.connect(src_path)
    dst_conn = sqlite3.connect(live_db)
    try:
        with dst_conn:
            bkp_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        bkp_conn.close()

    # Log recovery event in fresh session
    db.add(AuditLog(
        user_email=user_email,
        action="DATABASE_RESTORED",
        entity=filename,
        details=f"Restored database from {filename} (pre-restore safety copy: {safety_name}).",
    ))
    db.commit()
    return {
        "message": f"Database restored from '{filename}' (safety backup saved as '{safety_name}').",
        "restored_from": filename,
        "safety_backup": safety_name,
    }

