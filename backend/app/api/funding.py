from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.core.database import get_db
from backend.app.schemas.api_schemas import FundingSimulationRequest
from backend.app.services.funding_simulator import FundingSimulator

router = APIRouter(prefix="/funding", tags=["Scholarship Funding Analytics"])


@router.get("/summary")
def get_funding_summary(db: Session = Depends(get_db)):
    return FundingSimulator.get_schemes_summary(db)


@router.post("/simulate")
def simulate_scenario(req: FundingSimulationRequest, db: Session = Depends(get_db)):
    if req.total_budget_allocated_inr < 0:
        raise HTTPException(status_code=400, detail="Available budget must be zero or greater.")
    if req.avg_grant_inr <= 0:
        raise HTTPException(status_code=400, detail="Assumed scholarship amount per student must be greater than zero.")
    try:
        return FundingSimulator.simulate_scenario(
            db=db,
            scenario_name=req.scenario_name,
            income_ceiling_inr=req.income_ceiling_inr,
            merit_cutoff_pct=req.merit_cutoff_pct,
            coverage_rate_pct=req.coverage_rate_pct,
            total_budget_allocated_inr=req.total_budget_allocated_inr,
            avg_grant_inr=req.avg_grant_inr,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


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
