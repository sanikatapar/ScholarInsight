from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from backend.app.core.database import get_db
from backend.app.core.security import require_role
from backend.app.models.db_models import ScholarshipScheme, EligibilityRule, User
from backend.app.schemas.api_schemas import EligibilityCheckRequest, EligibilityResult

router = APIRouter(prefix="/eligibility", tags=["Configurable Eligibility Rules"])

NER_STATES = {
    "arunachal pradesh", "assam", "manipur", "meghalaya",
    "mizoram", "nagaland", "sikkim", "tripura",
}

AUTHORITY_DISCLAIMER = (
    "Advisory pre-screening only based on documented NSP/AICTE/UGC guidelines. "
    "Final verification, institution endorsement, and disbursement approval rest solely with the official scholarship authority."
)

SCHEME_DOCUMENTS: Dict[str, List[str]] = {
    "NSP-PMS-SC": ["Income Certificate", "SC Caste Certificate", "Previous Qualifying Marksheet", "Institution Bonafide", "Aadhaar-linked Bank Passbook"],
    "NSP-PMS-ST": ["Income Certificate", "ST Tribe Certificate", "Previous Qualifying Marksheet", "Institution Bonafide", "Aadhaar-linked Bank Passbook"],
    "NSP-CSS-COLL": ["Income Certificate", "Class XII Marksheet (Top 20th percentile)", "College Enrolment Proof", "Bank Account Passbook"],
    "AICTE-PRAGATI-GIRLS": ["Income Certificate", "Qualifying Exam Marksheet", "AICTE Institution Admission Proof", "Aadhaar Card"],
    "NSP-MCM-MINORITY": ["Income Certificate", "Minority Community Self-Declaration", "Previous Academic Marksheet", "Fee Receipt & Bonafide"],
    "UGC-ISHAN-UDAY": ["NER Permanent Domicile Certificate", "Income Certificate", "Class XII Marksheet", "UG Degree Admission Proof"],
    "NSP-NMMSS-SCHOOL": ["Income Certificate", "NMMSS State Qualifying Test & Class VIII/X Record", "School Enrolment Verification"],
    "AICTE-SAKSHAM-PWD": ["UDID / Disability Certificate (>= 40%)", "Income Certificate", "AICTE Institution Admission Proof", "Marksheet"],
}


def _normalize_edu_tokens(level_str: str) -> set[str]:
    low = (level_str or "").lower()
    tokens = set()
    if any(k in low for k in ("pre-matric", "secondary", "ix", "x", "school")):
        tokens.add("school_secondary")
    if any(k in low for k in ("post-matric", "higher secondary", "xi", "xii")):
        tokens.add("post_matric")
    if any(k in low for k in ("technical", "diploma", "professional")):
        tokens.add("technical_professional")
    if any(k in low for k in ("undergraduate", "postgraduate", "college", "university", "degree")):
        tokens.add("higher_ed_degree")
    return tokens


def _education_level_matches(scheme_level: str, applicant_level: str) -> bool:
    s_toks = _normalize_edu_tokens(scheme_level)
    a_toks = _normalize_edu_tokens(applicant_level)
    if not s_toks or not a_toks:
        return True
    if s_toks & a_toks:
        return True
    if "post_matric" in s_toks and ("higher_ed_degree" in a_toks or "technical_professional" in a_toks):
        return True
    return False


def _eval_dynamic_rule(rule: EligibilityRule, req: EligibilityCheckRequest) -> tuple[bool, str]:
    param = rule.parameter_name
    op = rule.operator
    target = str(rule.target_value).strip()
    val_map = {
        "annual_family_income_inr": req.annual_family_income_inr,
        "academic_percentage": req.academic_percentage,
        "category": req.category,
        "gender": req.gender,
        "education_level": req.education_level,
        "domicile_state": req.domicile_state or "",
        "is_differently_abled": str(bool(req.is_differently_abled)),
    }
    if param not in val_map:
        return True, f"Rule '{rule.rule_name}' reviewed"

    actual = val_map[param]
    try:
        if op in ("<=", ">=", "<", ">"):
            a_num = float(actual)
            t_num = float(target)
            ok = (
                a_num <= t_num if op == "<=" else
                a_num >= t_num if op == ">=" else
                a_num < t_num if op == "<" else
                a_num > t_num
            )
            return ok, f"{rule.rule_name}: {a_num:g} {op} {t_num:g}"
        elif op == "==":
            ok = str(actual).strip().lower() == target.lower()
            return ok, f"{rule.rule_name}: '{actual}' matches '{target}'"
        elif op == "in":
            choices = {c.strip().lower() for c in target.split(",")}
            ok = str(actual).strip().lower() in choices
            return ok, f"{rule.rule_name}: '{actual}' in [{target}]"
    except (ValueError, TypeError):
        return True, f"Rule '{rule.rule_name}' checked"
    return True, f"Rule '{rule.rule_name}' checked"


@router.get("/rules")
def get_all_rules(db: Session = Depends(get_db)):
    rules = db.query(EligibilityRule).all()
    results = []
    for r in rules:
        scheme = db.query(ScholarshipScheme).filter(ScholarshipScheme.id == r.scheme_id).first()
        results.append({
            "id": r.id,
            "scheme_id": r.scheme_id,
            "scheme_name": scheme.name if scheme else "Unknown",
            "rule_name": r.rule_name,
            "parameter_name": r.parameter_name,
            "operator": r.operator,
            "target_value": r.target_value,
            "is_mandatory": r.is_mandatory,
            "description": r.description,
        })
    return results


@router.post("/rules")
def create_or_update_rule(
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    rule_id = payload.get("id")
    if rule_id:
        rule = db.query(EligibilityRule).filter(EligibilityRule.id == rule_id).first()
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        rule.rule_name = payload.get("rule_name", rule.rule_name)
        rule.parameter_name = payload.get("parameter_name", rule.parameter_name)
        rule.operator = payload.get("operator", rule.operator)
        rule.target_value = str(payload.get("target_value", rule.target_value))
        rule.is_mandatory = bool(payload.get("is_mandatory", rule.is_mandatory))
    else:
        scheme_id = payload.get("scheme_id")
        if not scheme_id:
            raise HTTPException(status_code=400, detail="scheme_id is required")
        rule = EligibilityRule(
            scheme_id=scheme_id,
            rule_name=payload.get("rule_name", "Custom Rule"),
            parameter_name=payload.get("parameter_name", "annual_family_income_inr"),
            operator=payload.get("operator", "<="),
            target_value=str(payload.get("target_value", "250000")),
            is_mandatory=bool(payload.get("is_mandatory", True)),
            description=payload.get("description", "User configured rule"),
        )
        db.add(rule)

    db.commit()
    return {"message": "Eligibility rule saved successfully"}


@router.post("/evaluate", response_model=List[EligibilityResult])
def evaluate_eligibility(req: EligibilityCheckRequest, db: Session = Depends(get_db)):
    """Evaluate applicant profile against active schemes, education level, domicile & configurable rules."""
    if req.annual_family_income_inr < 0:
        raise HTTPException(status_code=400, detail="Annual family income cannot be negative.")
    if not (0.0 <= req.academic_percentage <= 100.0):
        raise HTTPException(status_code=400, detail="Academic percentage must be between 0 and 100.")
    if not (req.education_level or "").strip():
        raise HTTPException(status_code=400, detail="Education level is required.")

    schemes = db.query(ScholarshipScheme).filter(ScholarshipScheme.is_active == True).all()
    results = []

    for s in schemes:
        rules = db.query(EligibilityRule).filter(EligibilityRule.scheme_id == s.id).all()

        reasons: List[str] = []
        blocks: List[str] = []
        missing_criteria: List[str] = []
        score = 100
        checked_params = set()

        # 1. Income Ceiling
        checked_params.add("annual_family_income_inr")
        if req.annual_family_income_inr <= s.annual_income_ceiling_inr:
            reasons.append(
                f"Family income ₹{req.annual_family_income_inr:,.0f} meets ceiling of ₹{s.annual_income_ceiling_inr:,.0f}"
            )
        else:
            blocks.append(
                f"Family income ₹{req.annual_family_income_inr:,.0f} exceeds ceiling of ₹{s.annual_income_ceiling_inr:,.0f}"
            )
            score -= 40

        # 2. Academic Percentage
        checked_params.add("academic_percentage")
        if req.academic_percentage >= s.min_academic_percentage:
            reasons.append(
                f"Academic score {req.academic_percentage:.1f}% meets cutoff of {s.min_academic_percentage:.1f}%"
            )
        else:
            blocks.append(
                f"Academic score {req.academic_percentage:.1f}% is below cutoff of {s.min_academic_percentage:.1f}%"
            )
            score -= 35

        # 3. Education Level condition
        if _education_level_matches(s.level or "", req.education_level):
            reasons.append(f"Education level '{req.education_level}' aligns with '{s.level}'")
        else:
            blocks.append(f"Scheme targets '{s.level}', whereas applicant selected '{req.education_level}'")
            score -= 40

        # 4. Social Category & Disability condition
        checked_params.add("category")
        checked_params.add("is_differently_abled")
        if s.beneficiary_category == "PwD":
            if req.is_differently_abled:
                reasons.append("Applicant satisfies Specially-Abled (PwD >= 40%) criterion")
            else:
                blocks.append("Scheme is restricted to Specially-Abled (PwD) applicants")
                score -= 50
        elif s.beneficiary_category not in ("All", "Girls"):
            if not (req.category or "").strip():
                missing_criteria.append(f"Social category confirmation required ({s.beneficiary_category})")
                score -= 20
            elif s.beneficiary_category.upper() == req.category.upper():
                reasons.append(f"Social category '{req.category}' matches scheme target")
            else:
                blocks.append(f"Scheme is reserved for {s.beneficiary_category} category candidates")
                score -= 45

        # 5. Gender criterion
        checked_params.add("gender")
        if s.gender_criteria == "Female Only":
            if not (req.gender or "").strip():
                missing_criteria.append("Applicant gender confirmation required (Female Only)")
                score -= 20
            elif req.gender.lower() == "female":
                reasons.append("Meets Female-only beneficiary requirement")
            else:
                blocks.append("Scheme is reserved exclusively for female candidates")
                score -= 50

        # 6. Scheme-specific Domicile condition (UGC Ishan Uday NER) — distinguish missing state vs ineligible state
        if s.code == "UGC-ISHAN-UDAY":
            if req.domicile_state and req.domicile_state != "All":
                if req.domicile_state.strip().lower() in NER_STATES:
                    reasons.append(f"Domicile '{req.domicile_state}' is an eligible North Eastern state")
                else:
                    blocks.append(
                        f"Ishan Uday applies strictly to domiciled students from the 8 North Eastern states (got '{req.domicile_state}')"
                    )
                    score -= 45
            else:
                missing_criteria.append(
                    "Domicile State / UT required to verify 8 North Eastern Region (NER) state eligibility"
                )
                score -= 15

        # 7. Evaluate any additional configurable EligibilityRule rows in DB
        for r in rules:
            if r.parameter_name in checked_params:
                continue
            ok, msg = _eval_dynamic_rule(r, req)
            if ok:
                reasons.append(msg)
            elif r.is_mandatory:
                blocks.append(f"Mandatory rule failed — {msg}")
                score -= 35

        if len(blocks) == 0 and len(missing_criteria) == 0 and score >= 50:
            status = "Fully Eligible"
        elif len(blocks) == 0 and len(missing_criteria) > 0:
            status = "Missing Profile Info"
        elif len(blocks) == 1 and score >= 25:
            status = "Partially Eligible"
        else:
            status = "Disqualified"

        results.append({
            "scheme_id": s.id,
            "scheme_name": s.name,
            "scheme_code": s.code,
            "ministry": s.ministry,
            "education_level": s.level,
            "academic_year": s.academic_year or "2024-25",
            "source_type": s.source_type or "National Scholarship Portal (NSP) Guidelines",
            "source_url": s.source_url or "https://scholarships.gov.in/All-Scholarships",
            "website_url": s.website_url or "https://scholarships.gov.in",
            "authority_disclaimer": AUTHORITY_DISCLAIMER,
            "grant_amount_annual_inr": s.grant_amount_annual_inr,
            "status": status,
            "match_score": max(0, score),
            "reasons": reasons,
            "blocks": blocks,
            "missing_criteria": missing_criteria,
            "required_documents": SCHEME_DOCUMENTS.get(
                s.code, ["Income Certificate", "Qualifying Academic Marksheet", "Institution Verification", "Aadhaar/Bank Passbook"]
            ),
        })

    rank_order = {"Fully Eligible": 3, "Missing Profile Info": 2, "Partially Eligible": 1, "Disqualified": 0}
    results.sort(
        key=lambda x: (rank_order.get(x["status"], 0), x["match_score"], x["grant_amount_annual_inr"]),
        reverse=True,
    )
    return results
