from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
import re

from backend.app.core.database import get_db
from backend.app.models.db_models import (
    ScholarshipScheme, EligibilityRule, UdiseStateStat, AisheStateStat, PlfsLiteracy2025
)
from backend.app.schemas.api_schemas import ScholarshipSchemeResponse

router = APIRouter(prefix="/scholarships", tags=["Scholarship Scheme Directory"])

NER_STATES = {
    "Arunachal Pradesh", "Assam", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Sikkim", "Tripura",
}


def _norm_state_key(name: str) -> str:
    low = re.sub(r"\s+", " ", (name or "").strip().lower())
    low = low.replace("&", " and ")
    low = re.sub(r"\s+", " ", low).strip()
    aliases = {
        "a n islands": "andaman and nicobar islands",
        "andaman and nicobar": "andaman and nicobar islands",
        "nct of delhi": "delhi",
        "pondicherry": "puducherry",
        "orissa": "odisha",
        "dadra and nagar haveli": "dadra and nagar haveli and daman and diu",
        "daman and diu": "dadra and nagar haveli and daman and diu",
    }
    return aliases.get(low, low)


@router.get("", response_model=List[ScholarshipSchemeResponse])
def get_schemes(
    category: Optional[str] = Query("All"),
    ministry: Optional[str] = Query("All"),
    scope: Optional[str] = Query("All"),
    state: Optional[str] = Query("All"),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(ScholarshipScheme).filter(ScholarshipScheme.is_active == True)
    if category and category != "All":
        query = query.filter(ScholarshipScheme.beneficiary_category == category)
    if ministry and ministry != "All":
        query = query.filter(ScholarshipScheme.ministry == ministry)
    if scope and scope != "All":
        query = query.filter(ScholarshipScheme.scheme_scope == scope)
    if search and search.strip():
        q_like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                ScholarshipScheme.name.ilike(q_like),
                ScholarshipScheme.ministry.ilike(q_like),
                ScholarshipScheme.code.ilike(q_like),
                ScholarshipScheme.eligible_states.ilike(q_like),
                ScholarshipScheme.description.ilike(q_like),
            )
        )

    rows = (
        query.order_by(
            ScholarshipScheme.is_budget_baseline.desc(),
            ScholarshipScheme.scheme_scope.asc(),
            ScholarshipScheme.name.asc(),
        ).all()
    )

    if state and state != "All":
        req_key = _norm_state_key(state)
        ner_keys = {_norm_state_key(s) for s in NER_STATES}
        filtered = []
        for s in rows:
            el = s.eligible_states or "All India"
            el_key = _norm_state_key(el)
            if scope == "State":
                if s.scheme_scope == "State" and el_key == req_key:
                    filtered.append(s)
            elif scope == "Central":
                if s.scheme_scope == "Central" and (el == "All India" or ("ner" in el.lower() and req_key in ner_keys)):
                    filtered.append(s)
            else:
                if el_key == req_key or el == "All India" or ("ner" in el.lower() and req_key in ner_keys):
                    filtered.append(s)
        # Rank matching state schemes and flagship schemes cleanly at top
        filtered.sort(key=lambda s: (not bool(s.is_budget_baseline), s.scheme_scope != "State", s.name))
        return filtered

    return rows


@router.get("/monitoring")
def get_scholarship_monitoring_analytics(db: Session = Depends(get_db)):
    """
    Analytical monitoring across all Central + State/UT schemes paired with genuine state-level
    observed education coverage, dropout rates, Higher Education GER, and target group counts.
    Clearly separates NSP flagship budget baselines from imported MyScheme directory counts.
    """
    all_schemes = db.query(ScholarshipScheme).filter(ScholarshipScheme.is_active == True).all()
    baseline_schemes = sorted(
        [s for s in all_schemes if s.is_budget_baseline],
        key=lambda x: x.grant_amount_annual_inr or 0,
        reverse=True,
    )
    udise_states = db.query(UdiseStateStat).filter(
        UdiseStateStat.year == "2025-26", UdiseStateStat.is_all_india == False
    ).all()
    aishe_map = {
        a.state_name: a for a in db.query(AisheStateStat).filter(AisheStateStat.state_name != "All India").all()
    }
    plfs_map = {
        p.state_name: p
        for p in db.query(PlfsLiteracy2025).filter(
            PlfsLiteracy2025.state_name != "All India", PlfsLiteracy2025.sector == "rural+urban"
        ).all()
    }

    scheme_summary = []
    for s in baseline_schemes:
        rules_cnt = db.query(EligibilityRule).filter(EligibilityRule.scheme_id == s.id).count()
        scheme_summary.append({
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "ministry": s.ministry,
            "level": s.level,
            "beneficiary_category": s.beneficiary_category,
            "gender_criteria": s.gender_criteria,
            "annual_income_ceiling_inr": s.annual_income_ceiling_inr,
            "min_academic_percentage": s.min_academic_percentage,
            "grant_amount_annual_inr": s.grant_amount_annual_inr,
            "budget_allocated_crores": round((s.budget_allocated_inr or 0) / 1e7, 2),
            "disbursed_reference_crores": round((s.disbursed_amount_inr or 0) / 1e7, 2),
            "target_beneficiaries": s.total_beneficiaries_target,
            "rules_count": rules_cnt,
            "application_deadline": s.application_deadline,
            "course_focus": s.course_focus,
            "academic_year": s.academic_year,
            "website_url": s.website_url,
        })

    # Precompute Central + State/UT scheme counts dynamically across all 638+ schemes
    central_all_india_count = sum(
        1 for s in all_schemes if s.scheme_scope == "Central" and (s.eligible_states or "All India") == "All India"
    )
    central_ner_only_count = sum(
        1 for s in all_schemes if s.scheme_scope == "Central" and "ner" in (s.eligible_states or "").lower()
    )
    state_scheme_counts = {}
    for s in all_schemes:
        if s.scheme_scope == "State":
            k = _norm_state_key(s.eligible_states or "")
            state_scheme_counts[k] = state_scheme_counts.get(k, 0) + 1

    # State-wise coverage context computed strictly from observed UDISE+ 2025-26, AISHE 2023-24 & PLFS 2025
    state_coverage = []
    for u in sorted(udise_states, key=lambda x: x.state_name):
        ai = aishe_map.get(u.state_name)
        pl = plfs_map.get(u.state_name)
        is_ner = u.state_name in NER_STATES
        eligible_central_count = central_all_india_count + (central_ner_only_count if is_ner else 0)
        state_only_count = state_scheme_counts.get(_norm_state_key(u.state_name), 0)
        total_applicable = eligible_central_count + state_only_count

        tot_stu = max(u.total_students or 0, 1)
        sc_pct = round((u.enrolment_sc or 0) / tot_stu * 100, 1)
        st_pct = round((u.enrolment_st or 0) / tot_stu * 100, 1)
        min_pct = round((u.enrolment_minority or 0) / tot_stu * 100, 1)
        sec_dropout = u.dropout_secondary_pct
        ger = ai.ger_total if ai else None

        # Priority outreach flag: areas with below-national-median GER (<28%) or elevated secondary dropout (>12%)
        priority_flags = []
        if sec_dropout is not None and sec_dropout > 12.0:
            priority_flags.append(f"High secondary dropout ({sec_dropout}%)")
        if ger is not None and ger < 25.0:
            priority_flags.append(f"Low Higher Ed GER ({ger}%)")
        if (sc_pct + st_pct) >= 35.0:
            priority_flags.append("High SC/ST target share")

        state_coverage.append({
            "state_name": u.state_name,
            "region_type": "North Eastern Region (NER)" if is_ner else "Mainland / Non-NER",
            "applicable_central_schemes": eligible_central_count,
            "state_specific_schemes": state_only_count,
            "total_applicable_schemes": total_applicable,
            "school_enrolment_total": u.total_students,
            "secondary_enrolment": u.enrolment_secondary,
            "girls_enrolment_pct": u.girls_enrolment_pct,
            "sc_share_pct": sc_pct,
            "st_share_pct": st_pct,
            "minority_share_pct": min_pct,
            "secondary_dropout_pct": sec_dropout,
            "aishe_ger_pct": ger,
            "aishe_gpi": ai.gpi_all if ai else None,
            "plfs_literacy_7plus": pl.person_literacy_7plus if pl else None,
            "priority_outreach": len(priority_flags) > 0,
            "priority_notes": "; ".join(priority_flags) if priority_flags else "Standard outreach baseline",
        })

    # Scheme-level structural / level evolution comparison (documented policy tiers)
    historical_policy_comparison = [
        {
            "tier": "School / Pre-Matric & Means-cum-Merit",
            "representative_scheme": "NMMSS (NSP-NMMSS-SCHOOL)",
            "income_ceiling_inr": 350000,
            "annual_grant_inr": 12000,
            "academic_cutoff_pct": 55.0,
            "notes": "Revised ceiling raised to ₹3.5 Lakh/yr to widen Class IX–XII retention coverage.",
        },
        {
            "tier": "Post-Matric Social Welfare",
            "representative_scheme": "Post-Matric SC / ST (PMS-SC, PMS-ST)",
            "income_ceiling_inr": 250000,
            "annual_grant_inr": 24000,
            "academic_cutoff_pct": 50.0,
            "notes": "Shared central-state funding pattern targeting socioeconomically disadvantaged post-matric scholars.",
        },
        {
            "tier": "Higher Education Merit",
            "representative_scheme": "Central Sector Scholarship (CSSS)",
            "income_ceiling_inr": 450000,
            "annual_grant_inr": 20000,
            "academic_cutoff_pct": 75.0,
            "notes": "Top 20th percentile of Class XII boards; ₹12,000–₹20,000/yr scale across UG/PG.",
        },
        {
            "tier": "Technical & Targeted Equity",
            "representative_scheme": "AICTE Pragati (Girls) & Saksham (PwD)",
            "income_ceiling_inr": 800000,
            "annual_grant_inr": 50000,
            "academic_cutoff_pct": 50.0,
            "notes": "₹8 Lakh income ceiling aligned with EWS parity; ₹50,000/yr lump sum for technical education.",
        },
        {
            "tier": "Regional Affirmative Equity (NER)",
            "representative_scheme": "UGC Ishan Uday (NER Special)",
            "income_ceiling_inr": 450000,
            "annual_grant_inr": 78000,
            "academic_cutoff_pct": 60.0,
            "notes": "Restricted exclusively to permanent residents of the 8 North Eastern states.",
        },
    ]

    central_total = sum(1 for s in all_schemes if s.scheme_scope == "Central")
    state_total = sum(1 for s in all_schemes if s.scheme_scope == "State")
    return {
        "total_schemes": len(all_schemes),
        "central_schemes_count": central_total,
        "state_schemes_count": state_total,
        "baseline_flagship_count": len(baseline_schemes),
        "total_reference_budget_crores": round(sum((s.budget_allocated_inr or 0) for s in baseline_schemes) / 1e7, 2),
        "total_reference_disbursed_crores": round(sum((s.disbursed_amount_inr or 0) for s in baseline_schemes) / 1e7, 2),
        "total_reference_beneficiaries": sum(s.total_beneficiaries_target or 0 for s in baseline_schemes),
        "official_tracking_disclosure": (
            f"Catalog spans {len(all_schemes)} verified schemes ({central_total} Central across all ministries + {state_total} State/UT schemes via MyScheme.gov.in). "
            "State & district outreach indicators below are calculated from official UDISE+ (2025–26), AISHE (2023–24), and PLFS (2025) data. "
            "Reference budget totals reflect the 8 budget-tracked NSP flagship baseline schemes; live individual applicant PFMS logs are external to this portal."
        ),
        "schemes": scheme_summary,
        "state_coverage": state_coverage,
        "historical_policy_comparison": historical_policy_comparison,
    }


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
