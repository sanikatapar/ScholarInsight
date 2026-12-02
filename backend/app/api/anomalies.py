from fastapi import APIRouter, Depends, Query, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.db_models import AnomalyRecord, AuditLog, User, District, UdiseDistrict2025

router = APIRouter(prefix="/anomalies", tags=["Anomaly Monitoring & Audit Queue"])


@router.get("")
def get_anomalies(
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    if dataset == "udise_2025_26":
        q = db.query(UdiseDistrict2025).filter(UdiseDistrict2025.is_anomaly == True)
        if state and state != "All":
            q = q.filter(UdiseDistrict2025.state_name == state)
        rows = q.order_by(UdiseDistrict2025.anomaly_score.desc()).all()
        out = []
        for u in rows:
            reasons = []
            if (u.electricity_pct or 100) < 60:
                reasons.append("Low school electricity coverage")
            if (u.computer_pct or 100) < 25:
                reasons.append("Severe computer availability gap")
            if (u.overall_ptr or 0) > 40:
                reasons.append("Elevated Pupil-Teacher Ratio")
            if (u.dropout_secondary_pct or 0) > 15:
                reasons.append("High secondary dropout rate")
            if not reasons:
                reasons.append("Multivariate UDISE+ 2025-26 infrastructure/outcome outlier")
            sev = "High" if len(reasons) >= 2 else "Medium"
            if severity and severity != "All" and sev != severity:
                continue
            out.append({
                "id": u.id,
                "district_id": u.id,
                "district_name": u.district_name,
                "state_name": u.state_name,
                "feature_name": "UDISE+ 2025-26 Multivariate",
                "observed_value": round(float(u.infrastructure_composite_pct or 0), 1),
                "expected_range": "National 2025-26 Baseline",
                "method": "Isolation Forest (N=784)",
                "severity": sev,
                "review_status": "Auto-Flagged",
                "notes": "; ".join(reasons),
                "created_at": "UDISE+ 2025-26",
                "schools_with_electricity_pct": round(float(u.electricity_pct or 0), 1),
                "schools_with_computer_pct": round(float(u.computer_pct or 0), 1),
                "pupil_teacher_ratio": round(float(u.overall_ptr or 0), 1),
                "dropout_secondary_pct": round(float(u.dropout_secondary_pct or 0), 1),
                "pgi_score": round(float(u.pgi_score or 0), 1),
                "anomaly_score": round(float(u.anomaly_score or 0), 3),
            })
        return out
    query = db.query(AnomalyRecord)
    if severity and severity != "All":
        query = query.filter(AnomalyRecord.severity == severity)
    if status and status != "All":
        query = query.filter(AnomalyRecord.review_status == status)
    if state and state != "All":
        query = query.filter(AnomalyRecord.state_name == state)

    records = query.order_by(AnomalyRecord.id.asc()).all()

    # Deduplicate by district_id while attaching contributing district metrics
    seen = set()
    district_ids = [r.district_id for r in records]
    dist_map = {
        d.id: d
        for d in db.query(District).filter(District.id.in_(district_ids)).all()
    } if district_ids else {}

    results = []
    for r in records:
        if r.district_id in seen:
            continue
        seen.add(r.district_id)
        d = dist_map.get(r.district_id)
        results.append({
            "id": r.id,
            "district_id": r.district_id,
            "district_name": r.district_name,
            "state_name": r.state_name,
            "feature_name": r.feature_name,
            "observed_value": r.observed_value,
            "expected_range": r.expected_range,
            "method": r.method,
            "severity": r.severity,
            "review_status": r.review_status,
            "notes": r.notes,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "overall_literacy": round(float(d.overall_literacy), 1) if (d and d.overall_literacy is not None) else None,
            "female_literacy": round(float(d.female_literacy), 1) if (d and d.female_literacy is not None) else None,
            "schools_with_electricity_pct": round(float(d.schools_with_electricity_pct or 0), 1) if d else None,
            "schools_with_computer_pct": round(float(d.schools_with_computer_pct or 0), 1) if d else None,
            "pupil_teacher_ratio": round(float(d.pupil_teacher_ratio or 0), 1) if d else None,
            "composite_educational_index": round(float(d.composite_educational_index or 0), 1) if d else None,
            "anomaly_score": round(float(d.anomaly_score or 0), 3) if d else None,
        })
    return results


@router.patch("/{anomaly_id}/status")
def update_anomaly_status(
    anomaly_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    record = db.query(AnomalyRecord).filter(AnomalyRecord.id == anomaly_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Anomaly record not found")

    new_status = payload.get("review_status")
    notes = payload.get("notes")

    if new_status:
        record.review_status = new_status
    if notes:
        record.notes = (record.notes or "") + f" | [Note: {notes}]"

    audit = AuditLog(
        user_email=current_user.email,
        action="ANOMALY_STATUS_UPDATE",
        entity=f"AnomalyRecord #{anomaly_id}",
        details=f"Updated status of {record.district_name} to '{new_status}'"
    )
    db.add(audit)
    db.commit()

    return {"message": "Status updated successfully", "id": anomaly_id, "new_status": record.review_status}
