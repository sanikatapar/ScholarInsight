from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import numpy as np

from backend.app.core.database import get_db
from backend.app.models.db_models import District, State, ScholarshipScheme

router = APIRouter(prefix="/dashboard", tags=["Executive Dashboard"])


def _safe_mean(values: List[float]) -> float:
    valid = [float(v) for v in values if v is not None]
    return float(np.mean(valid)) if valid else 0.0


@router.get("/kpi")
def get_dashboard_kpis(state: str = Query("All"), db: Session = Depends(get_db)):
    """
    Calculate genuine, data-driven executive KPIs strictly from imported U-DISE (2015-16)
    and Census (2011) database records. Missing values are excluded from means rather than treated as 0.
    """
    query = db.query(District)
    if state and state != "All":
        query = query.filter(District.state_name == state)
    districts = query.all()

    total_districts = len(districts)
    if total_districts == 0:
        return {
            "total_districts": 0,
            "total_states_ut": 0,
            "total_population_analyzed": 0,
            "national_avg_literacy": 0,
            "national_avg_male_literacy": 0,
            "national_avg_female_literacy": 0,
            "gender_literacy_gap": 0,
            "schools_with_electricity_pct": 0,
            "schools_with_water_pct": 0,
            "schools_with_computer_pct": 0,
            "schools_with_girls_toilet_pct": 0,
            "avg_pupil_teacher_ratio": 0,
            "total_schools_monitored": 0,
            "data_completeness_pct": 100.0,
            "total_scholarship_schemes": 0,
            "anomalies_detected_count": 0,
            "highest_literacy_state": None,
            "lowest_literacy_state": None,
            "top_performing_districts": [],
            "high_priority_districts": [],
            "cluster_distribution": {},
            "key_findings": [],
        }

    states_count = db.query(State).count() if state == "All" else 1
    schemes_count = db.query(ScholarshipScheme).filter(ScholarshipScheme.is_active == True).count()

    total_pop = sum(float(d.population) for d in districts if d.population is not None)
    total_schools = sum(float(d.total_schools) for d in districts if d.total_schools is not None)

    avg_lit = _safe_mean([d.overall_literacy for d in districts])
    avg_male_lit = _safe_mean([d.male_literacy for d in districts])
    avg_female_lit = _safe_mean([d.female_literacy for d in districts])
    gender_gap = round(avg_male_lit - avg_female_lit, 2) if (avg_male_lit and avg_female_lit) else 0.0

    avg_water = _safe_mean([d.schools_with_water_pct for d in districts])
    avg_elec = _safe_mean([d.schools_with_electricity_pct for d in districts])
    avg_comp = _safe_mean([d.schools_with_computer_pct for d in districts])
    avg_toilet = _safe_mean([d.schools_with_girls_toilet_pct for d in districts])
    avg_ptr = _safe_mean([d.pupil_teacher_ratio for d in districts])

    anomalies_count = sum(1 for d in districts if d.is_anomaly)

    # Data completeness audit across core non-null indicators
    valid_fields = ["population", "overall_literacy", "schools_with_electricity_pct", "schools_with_water_pct"]
    total_checks = total_districts * len(valid_fields)
    valid_checks = sum(
        sum(1 for f in valid_fields if getattr(d, f, None) is not None and getattr(d, f) > 0)
        for d in districts
    )
    completeness_pct = round((valid_checks / max(total_checks, 1)) * 100, 1)

    # Compute state-level literacy rankings from valid non-null districts
    all_districts = districts if (state and state != "All") else db.query(District).all()
    state_lit_buckets: Dict[str, List[float]] = {}
    for d in all_districts:
        if d.overall_literacy is not None and d.overall_literacy > 0:
            state_lit_buckets.setdefault(d.state_name, []).append(float(d.overall_literacy))

    state_avgs = [
        {"name": st, "avg_literacy": round(float(np.mean(vals)), 2), "districts_count": len(vals)}
        for st, vals in state_lit_buckets.items()
        if vals
    ]
    state_avgs.sort(key=lambda x: x["avg_literacy"], reverse=True)
    highest_state = state_avgs[0] if state_avgs else None
    lowest_state = state_avgs[-1] if state_avgs else None

    # Districts with valid literacy for top/priority ranking
    valid_lit_districts = [d for d in districts if d.overall_literacy is not None]
    ranking_pool = valid_lit_districts if valid_lit_districts else districts

    sorted_by_index_desc = sorted(ranking_pool, key=lambda x: x.composite_educational_index or 0, reverse=True)
    top_districts = [
        {
            "id": d.id,
            "name": d.name,
            "state": d.state_name,
            "composite_index": round(d.composite_educational_index or 0, 1),
            "literacy": round(d.overall_literacy, 1) if d.overall_literacy is not None else None,
            "electricity_pct": round(d.schools_with_electricity_pct or 0, 1),
            "computer_pct": round(d.schools_with_computer_pct or 0, 1),
            "cluster": d.cluster_label,
        }
        for d in sorted_by_index_desc[:5]
    ]

    high_priority = [
        {
            "id": d.id,
            "name": d.name,
            "state": d.state_name,
            "composite_index": round(d.composite_educational_index or 0, 1),
            "literacy": round(d.overall_literacy, 1) if d.overall_literacy is not None else None,
            "electricity_pct": round(d.schools_with_electricity_pct or 0, 1),
            "computer_pct": round(d.schools_with_computer_pct or 0, 1),
            "dropout_risk": round(d.dropout_risk_index or 0, 1),
            "reason": d.anomaly_reason or "Low literacy & infrastructure gap",
        }
        for d in sorted(ranking_pool, key=lambda x: x.composite_educational_index or 0)[:5]
    ]

    # Cluster distribution
    cluster_counts: Dict[str, int] = {}
    for d in districts:
        lbl = d.cluster_label or "Unassigned"
        cluster_counts[lbl] = cluster_counts.get(lbl, 0) + 1

    # Dynamic Key Findings strictly derived from observed values
    key_findings = []
    scope_label = "nationally" if (state == "All" or not state) else f"in {state}"
    if highest_state and lowest_state and (state == "All" or not state):
        spread = round(highest_state["avg_literacy"] - lowest_state["avg_literacy"], 1)
        key_findings.append(
            f"State-level literacy varies by {spread} percentage points: {highest_state['name']} leads at {highest_state['avg_literacy']:.1f}% while {lowest_state['name']} averages {lowest_state['avg_literacy']:.1f}%."
        )
    elif len(ranking_pool) >= 2:
        top_d = sorted(ranking_pool, key=lambda x: x.overall_literacy or 0, reverse=True)[0]
        bot_d = sorted(ranking_pool, key=lambda x: x.overall_literacy or 0)[0]
        key_findings.append(
            f"Within {state}, district literacy ranges from {bot_d.overall_literacy:.1f}% ({bot_d.name}) to {top_d.overall_literacy:.1f}% ({top_d.name})."
        )

    key_findings.append(
        f"Mean literacy {scope_label} is {avg_lit:.1f}%, with a {gender_gap:.1f} percentage-point gender gap (Male {avg_male_lit:.1f}% vs Female {avg_female_lit:.1f}%)."
    )
    key_findings.append(
        f"Digital & power infrastructure lag basic amenities: {avg_elec:.1f}% of schools have electricity and {avg_comp:.1f}% have computers, compared with {avg_water:.1f}% reporting drinking water."
    )
    if high_priority:
        hp = high_priority[0]
        key_findings.append(
            f"Lowest composite educational index in scope is {hp['name']} ({hp['state']}) at {hp['composite_index']}/100 ({hp['literacy']}% literacy, {hp['electricity_pct']}% school electrification)."
        )
    key_findings.append(
        f"Multivariate Isolation Forest flagged {anomalies_count} of {total_districts} districts for extreme divergence from national infrastructure and literacy norms."
    )

    return {
        "total_districts": total_districts,
        "districts_with_literacy": len(valid_lit_districts),
        "total_states_ut": states_count,
        "total_population_analyzed": total_pop,
        "national_avg_literacy": round(avg_lit, 2),
        "national_avg_male_literacy": round(avg_male_lit, 2),
        "national_avg_female_literacy": round(avg_female_lit, 2),
        "gender_literacy_gap": gender_gap,
        "schools_with_electricity_pct": round(avg_elec, 1),
        "schools_with_water_pct": round(avg_water, 1),
        "schools_with_computer_pct": round(avg_comp, 1),
        "schools_with_girls_toilet_pct": round(avg_toilet, 1),
        "avg_pupil_teacher_ratio": round(avg_ptr, 1),
        "total_schools_monitored": total_schools,
        "data_completeness_pct": completeness_pct,
        "total_scholarship_schemes": schemes_count,
        "anomalies_detected_count": anomalies_count,
        "highest_literacy_state": highest_state,
        "lowest_literacy_state": lowest_state,
        "top_performing_districts": top_districts,
        "high_priority_districts": high_priority,
        "cluster_distribution": cluster_counts,
        "key_findings": key_findings,
    }


@router.get("/state-comparisons")
def get_state_comparisons(db: Session = Depends(get_db)):
    """Return genuine state-level aggregated statistics computed from non-null district records."""
    states = db.query(State).all()
    districts = db.query(District).all()

    by_state: Dict[str, List[District]] = {}
    for d in districts:
        by_state.setdefault(d.state_name, []).append(d)

    results = []
    for s in states:
        dists = by_state.get(s.name, [])
        avg_lit = _safe_mean([d.overall_literacy for d in dists if d.overall_literacy is not None and d.overall_literacy > 0])
        avg_male = _safe_mean([d.male_literacy for d in dists if d.male_literacy is not None and d.male_literacy > 0])
        avg_female = _safe_mean([d.female_literacy for d in dists if d.female_literacy is not None and d.female_literacy > 0])
        avg_elec = _safe_mean([d.schools_with_electricity_pct for d in dists])
        avg_comp = _safe_mean([d.schools_with_computer_pct for d in dists])
        avg_water = _safe_mean([d.schools_with_water_pct for d in dists])
        avg_toilet = _safe_mean([d.schools_with_girls_toilet_pct for d in dists])
        avg_comp_idx = _safe_mean([d.composite_educational_index for d in dists])
        avg_ptr = _safe_mean([d.pupil_teacher_ratio for d in dists])
        total_pop = sum(float(d.population or 0) for d in dists)

        results.append({
            "code": s.code,
            "name": s.name,
            "category": s.category,
            "districts_count": len(dists),
            "avg_literacy": round(avg_lit, 2),
            "avg_male_literacy": round(avg_male, 2),
            "avg_female_literacy": round(avg_female, 2),
            "literacy_gap": round(avg_male - avg_female, 2) if (avg_male and avg_female) else 0.0,
            "avg_electricity_pct": round(avg_elec, 1),
            "avg_computer_pct": round(avg_comp, 1),
            "avg_water_pct": round(avg_water, 1),
            "avg_girls_toilet_pct": round(avg_toilet, 1),
            "avg_composite_index": round(avg_comp_idx, 1),
            "avg_ptr": round(avg_ptr, 1),
            "total_population": total_pop,
        })

    results.sort(key=lambda x: x["avg_literacy"], reverse=True)
    return results
