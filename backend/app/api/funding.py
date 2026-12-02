from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.db_models import User
from backend.app.schemas.api_schemas import FundingSimulationRequest
from backend.app.services.funding_simulator import FundingSimulator

router = APIRouter(prefix="/funding", tags=["Scholarship Funding Analytics"])


@router.get("/summary")
def get_funding_summary(db: Session = Depends(get_db)):
    return FundingSimulator.get_schemes_summary(db)


@router.post("/simulate")
def simulate_scenario(
    req: FundingSimulationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if req.total_budget_allocated_inr < 0:
        raise HTTPException(status_code=400, detail="Available budget must be zero or greater.")
    if req.avg_grant_inr <= 0:
        raise HTTPException(status_code=400, detail="Assumed scholarship amount per student must be greater than zero.")
    if req.income_ceiling_inr < 0:
        raise HTTPException(status_code=400, detail="Income ceiling cannot be negative.")
    if not (0.0 <= req.merit_cutoff_pct <= 100.0):
        raise HTTPException(status_code=400, detail="Merit threshold must be between 0 and 100%.")
    if not (0.0 <= req.coverage_rate_pct <= 100.0):
        raise HTTPException(status_code=400, detail="Target take-up rate must be between 0 and 100%.")
    try:
        return FundingSimulator.simulate_scenario(
            db=db,
            scenario_name=req.scenario_name,
            income_ceiling_inr=req.income_ceiling_inr,
            merit_cutoff_pct=req.merit_cutoff_pct,
            coverage_rate_pct=req.coverage_rate_pct,
            total_budget_allocated_inr=req.total_budget_allocated_inr,
            avg_grant_inr=req.avg_grant_inr,
            target_state=req.target_state,
            target_district=req.target_district,
            infra_share_pct=req.infra_share_pct,
            digital_share_pct=req.digital_share_pct,
            teacher_share_pct=req.teacher_share_pct,
            scholarship_share_pct=req.scholarship_share_pct,
            user_email=current_user.email,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Funding simulation failed.")


@router.get("/compare")
def compare_scenarios(
    ids: Optional[str] = Query(None, description="Comma-separated scenario IDs"),
    db: Session = Depends(get_db)
):
    scenario_ids = [int(i.strip()) for i in ids.split(",") if i.strip().isdigit()] if ids else None
    return FundingSimulator.compare_scenarios(db, scenario_ids)


@router.get("/scenarios")
def get_saved_scenarios(db: Session = Depends(get_db)):
    return FundingSimulator.compare_scenarios(db)
