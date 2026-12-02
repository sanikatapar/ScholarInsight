import os
import json
from typing import Optional
import pandas as pd
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.models.db_models import (
    UdiseStateStat, UdiseDistrict2025, AisheStateStat,
    PlfsLiteracy2025, PlfsEducationEmployment2025,
    PopulationProjection2026, DatasetRegistry, District, ScholarshipScheme
)

router = APIRouter(prefix="/modern", tags=["Modern Government Datasets Analytics"])


def _model_to_dict(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns if c.name != "id"}


@router.get("/overview")
def get_modern_overview(
    year: str = Query("2025-26"),
    db: Session = Depends(get_db),
):
    """Unified verified national & state overview across UDISE+ (2023-24 to 2025-26), AISHE 2023-24, PLFS 2025, and NCP 2026."""
    allowed_years = {"2023-24", "2024-25", "2025-26"}
    selected_year = year if year in allowed_years else "2025-26"
    udise_ind = (
        db.query(UdiseStateStat)
        .filter(UdiseStateStat.year == selected_year, UdiseStateStat.is_all_india == True)
        .first()
    )
    udise_states = (
        db.query(UdiseStateStat)
        .filter(UdiseStateStat.year == selected_year, UdiseStateStat.is_all_india == False)
        .all()
    )
    udise_districts_count = db.query(UdiseDistrict2025).count()

    aishe_ind = db.query(AisheStateStat).filter(AisheStateStat.state_name == "All India").first()
    aishe_states = (
        db.query(AisheStateStat)
        .filter(AisheStateStat.state_name != "All India")
        .all()
    )

    plfs_lit_ind = (
        db.query(PlfsLiteracy2025)
        .filter(PlfsLiteracy2025.state_name == "All India", PlfsLiteracy2025.sector == "rural+urban")
        .first()
    )
    plfs_lit_states = (
        db.query(PlfsLiteracy2025)
        .filter(PlfsLiteracy2025.state_name != "All India", PlfsLiteracy2025.sector == "rural+urban")
        .all()
    )
    plfs_emp_all = (
        db.query(PlfsEducationEmployment2025)
        .filter(
            PlfsEducationEmployment2025.state_name == "All India",
            PlfsEducationEmployment2025.sector == "rural+urban",
            PlfsEducationEmployment2025.gender == "person",
        )
        .all()
    )
    pop_ind = db.query(PopulationProjection2026).filter(PopulationProjection2026.state_name == "All India").first()

    lit_sorted = sorted(
        [r for r in plfs_lit_states if r.person_literacy_7plus is not None],
        key=lambda x: x.person_literacy_7plus,
        reverse=True,
    )
    highest_lit = lit_sorted[0] if lit_sorted else None
    lowest_lit = lit_sorted[-1] if lit_sorted else None

    ger_sorted = sorted(
        [r for r in aishe_states if r.ger_total is not None],
        key=lambda x: x.ger_total,
        reverse=True,
    )
    highest_ger = ger_sorted[0] if ger_sorted else None
    lowest_ger = ger_sorted[-1] if ger_sorted else None

    emp_map = {e.education_level: e for e in plfs_emp_all}

    # State-wise summary joining UDISE+ 2025-26, PLFS 2025 literacy, and AISHE 2023-24 GER for clear comparison charts
    lit_map = {r.state_name: r for r in plfs_lit_states}
    aishe_map = {r.state_name: r for r in aishe_states}
    state_summary = []
    for u in sorted(udise_states, key=lambda x: x.state_name):
        lit_r = lit_map.get(u.state_name)
        ai_r = aishe_map.get(u.state_name)
        state_summary.append({
            "state_name": u.state_name,
            "total_schools": u.total_schools,
            "schools_govt": u.schools_govt,
            "schools_govt_aided": u.schools_govt_aided,
            "schools_pvt_unaided": u.schools_pvt_unaided,
            "schools_rural": u.schools_rural,
            "schools_urban": u.schools_urban,
            "total_students": u.total_students,
            "enrolment_govt": u.enrolment_govt,
            "enrolment_govt_aided": u.enrolment_govt_aided,
            "enrolment_pvt_unaided": u.enrolment_pvt_unaided,
            "total_teachers": u.total_teachers,
            "overall_ptr": u.overall_ptr,
            "electricity_pct": u.electricity_pct,
            "drinking_water_pct": u.drinking_water_pct,
            "girls_toilet_pct": u.girls_toilet_pct,
            "computer_pct": u.computer_pct,
            "internet_pct": u.internet_pct,
            "smart_classroom_func_pct": u.smart_classroom_func_pct,
            "infrastructure_composite_pct": u.infrastructure_composite_pct,
            "digital_readiness_pct": u.digital_readiness_pct,
            "dropout_preparatory_pct": u.dropout_preparatory_pct,
            "dropout_middle_pct": u.dropout_middle_pct,
            "dropout_secondary_pct": u.dropout_secondary_pct,
            "plfs_literacy_7plus": lit_r.person_literacy_7plus if lit_r else None,
            "plfs_male_literacy_7plus": lit_r.male_literacy_7plus if lit_r else None,
            "plfs_female_literacy_7plus": lit_r.female_literacy_7plus if lit_r else None,
            "aishe_ger_total": ai_r.ger_total if ai_r else None,
            "aishe_gpi_all": ai_r.gpi_all if ai_r else None,
            "aishe_heis": ai_r.total_institutions_registered if ai_r else None,
        })

    # Compute key analytical findings strictly from observed records
    findings = []
    if udise_ind and plfs_lit_ind and aishe_ind:
        findings.append(
            f"UDISE+ 2025-26 records {udise_ind.total_schools:,} schools, {udise_ind.total_students:,} students, and {udise_ind.total_teachers:,} teachers across {udise_districts_count} districts (PTR {udise_ind.overall_ptr})."
        )
        findings.append(
            f"Basic school utilities are near-universal (water {udise_ind.drinking_water_pct}%, girls' toilets {udise_ind.girls_toilet_pct}%, electricity {udise_ind.electricity_pct}%), while digital infrastructure lags (computers {udise_ind.computer_pct}%, internet {udise_ind.internet_pct}%, smart classrooms {udise_ind.smart_classroom_func_pct}%)."
        )
        findings.append(
            f"PLFS Jan-Dec 2025 reports 81.1% national literacy (7+ yrs: Male {plfs_lit_ind.male_literacy_7plus}%, Female {plfs_lit_ind.female_literacy_7plus}%); {highest_lit.state_name} leads at {highest_lit.person_literacy_7plus}% vs {lowest_lit.state_name} at {lowest_lit.person_literacy_7plus}%."
        )
        findings.append(
            f"AISHE 2023-24 tracks {aishe_ind.total_institutions_registered:,} higher education institutions and {aishe_ind.enrolment_total:,} students with {aishe_ind.ger_total}% GER and {aishe_ind.gpi_all} Gender Parity Index."
        )

    return {
        "school_education_2025_26": {
            "reference_year": selected_year,
            "total_districts": udise_districts_count,
            "total_schools": udise_ind.total_schools if udise_ind else 0,
            "schools_govt": udise_ind.schools_govt if udise_ind else 0,
            "schools_govt_aided": udise_ind.schools_govt_aided if udise_ind else 0,
            "schools_pvt_unaided": udise_ind.schools_pvt_unaided if udise_ind else 0,
            "schools_rural": udise_ind.schools_rural if udise_ind else 0,
            "schools_urban": udise_ind.schools_urban if udise_ind else 0,
            "total_students": udise_ind.total_students if udise_ind else 0,
            "students_boys": udise_ind.students_boys if udise_ind else 0,
            "students_girls": udise_ind.students_girls if udise_ind else 0,
            "enrolment_govt": udise_ind.enrolment_govt if udise_ind else 0,
            "enrolment_govt_aided": udise_ind.enrolment_govt_aided if udise_ind else 0,
            "enrolment_pvt_unaided": udise_ind.enrolment_pvt_unaided if udise_ind else 0,
            "total_teachers": udise_ind.total_teachers if udise_ind else 0,
            "teachers_male": udise_ind.teachers_male if udise_ind else 0,
            "teachers_female": udise_ind.teachers_female if udise_ind else 0,
            "girls_enrolment_pct": udise_ind.girls_enrolment_pct if udise_ind else None,
            "overall_ptr": udise_ind.overall_ptr if udise_ind else None,
            "electricity_pct": udise_ind.electricity_pct if udise_ind else None,
            "drinking_water_pct": udise_ind.drinking_water_pct if udise_ind else None,
            "girls_toilet_pct": udise_ind.girls_toilet_pct if udise_ind else None,
            "computer_pct": udise_ind.computer_pct if udise_ind else None,
            "internet_pct": udise_ind.internet_pct if udise_ind else None,
            "smart_classroom_func_pct": udise_ind.smart_classroom_func_pct if udise_ind else None,
            "dropout_preparatory_pct": udise_ind.dropout_preparatory_pct if udise_ind else None,
            "dropout_middle_pct": udise_ind.dropout_middle_pct if udise_ind else None,
            "dropout_secondary_pct": udise_ind.dropout_secondary_pct if udise_ind else None,
            "transition_middle_to_sec_pct": udise_ind.transition_middle_to_sec_pct if udise_ind else None,
        },
        "higher_education_2023_24": {
            "reference_year": "2023-24",
            "universities": aishe_ind.universities_registered if aishe_ind else 0,
            "colleges": aishe_ind.colleges_registered if aishe_ind else 0,
            "standalone": aishe_ind.standalone_registered if aishe_ind else 0,
            "total_institutions": aishe_ind.total_institutions_registered if aishe_ind else 0,
            "enrolment_total": aishe_ind.enrolment_total if aishe_ind else 0,
            "enrolment_male": aishe_ind.enrolment_male if aishe_ind else 0,
            "enrolment_female": aishe_ind.enrolment_female if aishe_ind else 0,
            "ger_total": aishe_ind.ger_total if aishe_ind else None,
            "gpi_all": aishe_ind.gpi_all if aishe_ind else None,
            "teachers_total": aishe_ind.teachers_total if aishe_ind else 0,
            "highest_ger_state": {"state": highest_ger.state_name, "ger": highest_ger.ger_total} if highest_ger else None,
            "lowest_ger_state": {"state": lowest_ger.state_name, "ger": lowest_ger.ger_total} if lowest_ger else None,
        },
        "literacy_and_employment_2025": {
            "survey_period": "Jan-Dec 2025",
            "literacy_person_7plus": plfs_lit_ind.person_literacy_7plus if plfs_lit_ind else None,
            "literacy_male_7plus": plfs_lit_ind.male_literacy_7plus if plfs_lit_ind else None,
            "literacy_female_7plus": plfs_lit_ind.female_literacy_7plus if plfs_lit_ind else None,
            "highest_literacy_state": {"state": highest_lit.state_name, "rate": highest_lit.person_literacy_7plus} if highest_lit else None,
            "lowest_literacy_state": {"state": lowest_lit.state_name, "rate": lowest_lit.person_literacy_7plus} if lowest_lit else None,
            "lfpr_all_15plus": emp_map["all_levels"].lfpr if "all_levels" in emp_map else None,
            "wpr_all_15plus": emp_map["all_levels"].wpr if "all_levels" in emp_map else None,
            "ur_all_15plus": emp_map["all_levels"].ur if "all_levels" in emp_map else None,
            "ur_graduate": emp_map["graduate"].ur if "graduate" in emp_map else None,
            "ur_secondary_and_above": emp_map["secondary_and_above"].ur if "secondary_and_above" in emp_map else None,
        },
        "demographics": {
            "pop_2011_census": pop_ind.pop_2011_census if pop_ind else None,
            "pop_2026_projected": pop_ind.pop_2026_proj if pop_ind else None,
        },
        "state_summary": state_summary,
        "findings": findings,
    }


@router.get("/school-education")
def get_modern_school_education(
    state: Optional[str] = Query("All"),
    year: Optional[str] = Query("2025-26"),
    search: Optional[str] = Query(None),
    limit: int = Query(800, le=1000),
    db: Session = Depends(get_db),
):
    """UDISE+ 2023-24 to 2025-26 state/national time series + 784 district indicators."""
    all_india_series = (
        db.query(UdiseStateStat)
        .filter(UdiseStateStat.is_all_india == True)
        .order_by(UdiseStateStat.year.asc())
        .all()
    )
    state_rows = (
        db.query(UdiseStateStat)
        .filter(UdiseStateStat.year == year, UdiseStateStat.is_all_india == False)
        .order_by(UdiseStateStat.state_name.asc())
        .all()
    )

    d_query = db.query(UdiseDistrict2025)
    if state and state != "All":
        d_query = d_query.filter(UdiseDistrict2025.state_name == state)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        d_query = d_query.filter(
            (UdiseDistrict2025.district_name.ilike(pattern))
            | (UdiseDistrict2025.state_name.ilike(pattern))
        )
    districts = d_query.order_by(UdiseDistrict2025.state_name.asc(), UdiseDistrict2025.district_name.asc()).limit(limit).all()

    return {
        "reference_years": ["2023-24", "2024-25", "2025-26"],
        "selected_year": year,
        "all_india_time_series": [_model_to_dict(r) for r in all_india_series],
        "states": [_model_to_dict(r) for r in state_rows],
        "districts_count": len(districts),
        "districts": [_model_to_dict(d) for d in districts],
    }


@router.get("/higher-education")
def get_modern_higher_education(
    state: Optional[str] = Query("All"),
    db: Session = Depends(get_db),
):
    """AISHE Final Report 2023-24 National & State/UT higher education statistics."""
    rows = db.query(AisheStateStat).order_by(AisheStateStat.state_name.asc()).all()
    all_india = next((_model_to_dict(r) for r in rows if r.state_name == "All India"), None)
    states = [_model_to_dict(r) for r in rows if r.state_name != "All India"]
    if state and state != "All":
        states = [s for s in states if s["state_name"] == state]

    return {
        "reference_year": "2023-24",
        "source": "AISHE Final Report 2023-24, Ministry of Education",
        "all_india": all_india,
        "states": states,
    }


@router.get("/education-employment")
def get_modern_education_employment(
    state: str = Query("All India"),
    sector: str = Query("rural+urban"),
    gender: str = Query("person"),
    db: Session = Depends(get_db),
):
    """PLFS Jan-Dec 2025 literacy rates and labour market indicators by education level."""
    # 1. Curve by education level for selected state/sector/gender
    edu_order = [
        "not_literate", "literate_upto_primary", "middle", "secondary",
        "higher_secondary", "diploma_certificate", "graduate",
        "post_graduate_and_above", "secondary_and_above", "all_levels"
    ]
    curve_rows = (
        db.query(PlfsEducationEmployment2025)
        .filter(
            PlfsEducationEmployment2025.state_name == state,
            PlfsEducationEmployment2025.sector == sector,
            PlfsEducationEmployment2025.gender == gender,
        )
        .all()
    )
    curve_map = {r.education_level: _model_to_dict(r) for r in curve_rows}
    ordered_curve = [curve_map[lvl] for lvl in edu_order if lvl in curve_map]

    # 2. Rural vs Urban comparison for All India across genders
    ru_rows = (
        db.query(PlfsEducationEmployment2025)
        .filter(
            PlfsEducationEmployment2025.state_name == state,
            PlfsEducationEmployment2025.education_level.in_(["not_literate", "secondary", "graduate", "post_graduate_and_above", "all_levels"]),
            PlfsEducationEmployment2025.gender == "person",
        )
        .all()
    )

    # 3. State-wise literacy 2025 & Graduate / Secondary+ UR
    lit_rows = (
        db.query(PlfsLiteracy2025)
        .filter(PlfsLiteracy2025.sector == sector)
        .order_by(PlfsLiteracy2025.state_name.asc())
        .all()
    )
    grad_rows = (
        db.query(PlfsEducationEmployment2025)
        .filter(
            PlfsEducationEmployment2025.sector == sector,
            PlfsEducationEmployment2025.gender == gender,
            PlfsEducationEmployment2025.education_level.in_(["graduate", "secondary_and_above", "all_levels"]),
        )
        .all()
    )
    grad_pivot = {}
    for g in grad_rows:
        entry = grad_pivot.setdefault(g.state_name, {"state_name": g.state_name})
        entry[f"lfpr_{g.education_level}"] = g.lfpr
        entry[f"wpr_{g.education_level}"] = g.wpr
        entry[f"ur_{g.education_level}"] = g.ur

    return {
        "survey_period": "January - December 2025",
        "source": "PLFS Annual Report 2025, NSO / MoSPI",
        "selected_state": state,
        "selected_sector": sector,
        "selected_gender": gender,
        "education_employment_curve": ordered_curve,
        "rural_urban_comparison": [_model_to_dict(r) for r in ru_rows],
        "literacy_states": [_model_to_dict(r) for r in lit_rows],
        "state_labour_summary": list(grad_pivot.values()),
    }


@router.get("/historical-comparison")
def get_historical_comparison(db: Session = Depends(get_db)):
    """Longitudinal comparison: Census 2011 & U-DISE 2015-16 vs PLFS 2025, UDISE+ 2025-26 & NCP 2026."""
    csv_path = os.path.join(settings.PROCESSED_DATA_DIR, "integrated", "historical_comparison_state.csv")
    if not os.path.exists(csv_path):
        return {"rows": [], "national_summary": {}}

    df = pd.read_csv(csv_path)
    records = []
    for row in df.to_dict(orient="records"):
        records.append({k: (None if pd.isna(v) else v) for k, v in row.items()})

    # Authentic national comparison benchmarks from DB
    hist_districts_total = db.query(District).count()
    modern_districts_total = db.query(UdiseDistrict2025).count()
    u26_ind = db.query(UdiseStateStat).filter(UdiseStateStat.year == "2025-26", UdiseStateStat.is_all_india == True).first()
    plfs_ind = db.query(PlfsLiteracy2025).filter(PlfsLiteracy2025.state_name == "All India", PlfsLiteracy2025.sector == "rural+urban").first()
    pop_ind = db.query(PopulationProjection2026).filter(PopulationProjection2026.state_name == "All India").first()

    d15 = pd.read_csv(os.path.join(settings.RAW_DATA_DIR, "2015_16_Districtwise.csv"))
    sch_15 = int(d15["SCHTOT"].sum())
    elec_15 = round(float(d15["SELETOT"].sum() / sch_15 * 100), 2)
    gtoil_15 = round(float(d15["SGTOILTOT"].sum() / sch_15 * 100), 2)
    comp_15 = round(float(d15["SCOMPTOT"].sum() / sch_15 * 100), 2)

    return {
        "national_summary": {
            "districts_2015_16": hist_districts_total,
            "districts_2025_26": modern_districts_total,
            "census_2011_literacy_pct": 74.04,
            "plfs_2025_literacy_pct": plfs_ind.person_literacy_7plus if plfs_ind else None,
            "pop_2011_census": pop_ind.pop_2011_census if pop_ind else None,
            "pop_2026_projected": pop_ind.pop_2026_proj if pop_ind else None,
            "udise_2015_16_elem_schools": sch_15,
            "udise_2025_26_all_schools": u26_ind.total_schools if u26_ind else None,
            "udise_2015_16_electricity_pct": elec_15,
            "udise_2025_26_electricity_pct": u26_ind.electricity_pct if u26_ind else None,
            "udise_2015_16_girls_toilet_pct": gtoil_15,
            "udise_2025_26_girls_toilet_pct": u26_ind.girls_toilet_pct if u26_ind else None,
            "udise_2015_16_computer_pct": comp_15,
            "udise_2025_26_computer_pct": u26_ind.computer_pct if u26_ind else None,
        },
        "methodological_notes": [
            "U-DISE 2015-16 archive tracks 680 districts across Elementary-offering schools; UDISE+ 2025-26 tracks 784 districts across all school levels (Pre-Primary/Foundational to Class 12).",
            "Census 2011 literacy (74.04%) reflects full decennial household enumeration, whereas PLFS 2025 (81.1% age 7+) is an NSO calendar-year household sample survey.",
            "Direct state deltas for Jammu & Kashmir, Ladakh, and Dadra & Nagar Haveli & Daman & Diu are intentionally withheld due to 2019-2020 UT reorganizations."
        ],
        "rows": records,
    }


@router.get("/data-sources")
def get_data_sources(db: Session = Depends(get_db)):
    """Serve verified dataset registry, live table counts, and migration summary."""
    reg_path = os.path.join(settings.DATA_DIR, "metadata", "dataset_registry.json")
    dict_path = os.path.join(settings.DATA_DIR, "metadata", "data_dictionary.json")

    registry = []
    if os.path.exists(reg_path):
        with open(reg_path, "r", encoding="utf-8") as f:
            registry = json.load(f)

    dictionary = {}
    if os.path.exists(dict_path):
        with open(dict_path, "r", encoding="utf-8") as f:
            dictionary = json.load(f)

    db_registry = [_model_to_dict(d) for d in db.query(DatasetRegistry).all()]

    return {
        "datasets": registry,
        "data_dictionary_summary": {
            k: {
                "file_path": v.get("file_path"),
                "row_count": v.get("row_count"),
                "column_count": v.get("column_count"),
            }
            for k, v in dictionary.items()
        },
        "database_tables": {
            "udise_state_stats": db.query(UdiseStateStat).count(),
            "udise_district_2025_26": db.query(UdiseDistrict2025).count(),
            "aishe_state_stats": db.query(AisheStateStat).count(),
            "plfs_literacy_2025": db.query(PlfsLiteracy2025).count(),
            "plfs_education_employment_2025": db.query(PlfsEducationEmployment2025).count(),
            "population_projections": db.query(PopulationProjection2026).count(),
            "historical_districts_2015_16": db.query(District).count(),
            "scholarship_schemes": db.query(ScholarshipScheme).count(),
        },
        "db_registry": db_registry,
    }

