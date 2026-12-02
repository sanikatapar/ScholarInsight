from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.app.core.database import get_db
from backend.app.models.db_models import ScholarshipScheme, EligibilityRule
from backend.app.schemas.api_schemas import ScholarshipSchemeResponse

router = APIRouter(prefix="/scholarships", tags=["Scholarship Scheme Directory"])

@router.get("", response_model=List[ScholarshipSchemeResponse])
def get_schemes(
    category: Optional[str] = Query("All"),
    ministry: Optional[str] = Query("All"),
    db: Session = Depends(get_db)
):
    query = db.query(ScholarshipScheme)
    if category and category != "All":
        query = query.filter(ScholarshipScheme.beneficiary_category == category)
    if ministry and ministry != "All":
        query = query.filter(ScholarshipScheme.ministry == ministry)
    
    return query.all()

@router.get("/{scheme_id}")
def get_scheme_with_rules(scheme_id: int, db: Session = Depends(get_db)):
    scheme = db.query(ScholarshipScheme).filter(ScholarshipScheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    rules = db.query(EligibilityRule).filter(EligibilityRule.scheme_id == scheme_id).all()
    return {
        "scheme": scheme,
        "rules": [
            {
                "id": r.id,
                "rule_name": r.rule_name,
                "parameter_name": r.parameter_name,
                "operator": r.operator,
                "target_value": r.target_value,
                "is_mandatory": r.is_mandatory
            }
            for r in rules
        ]
    }

