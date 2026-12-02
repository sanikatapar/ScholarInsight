"""
Build standardized, clean modern datasets and metadata registry for ScholarInsight:
1. data/processed/udise/udise_states_2023_2026.csv (UDISE+ 2023-24 to 2025-26)
2. data/processed/udise/udise_districts_2025_26.csv (UDISE+ 2025-26, 784 districts)
3. data/processed/integrated/historical_comparison_state.csv (Census 2011 & U-DISE 2015-16 vs 2025-26/PLFS 2025)
4. data/metadata/dataset_registry.json & data/metadata/data_dictionary.json
"""
import os
import sys
import json
from datetime import datetime, timezone
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scripts.common_normalizer import normalize_state_name, parse_number

os.makedirs("data/processed/udise", exist_ok=True)
os.makedirs("data/processed/integrated", exist_ok=True)
os.makedirs("data/metadata", exist_ok=True)


def safe_pct(num, den):
    if num is None or den is None or pd.isna(num) or pd.isna(den) or den <= 0:
        return None
    return round(float(num) / float(den) * 100.0, 2)


def safe_ratio(num, den):
    if num is None or den is None or pd.isna(num) or pd.isna(den) or den <= 0:
        return None
    return round(float(num) / float(den), 2)


def safe_mean(vals):
    valid = [float(v) for v in vals if v is not None and not pd.isna(v)]
    if not valid:
        return None
    return round(sum(valid) / len(valid), 2)


def build_udise_states():
    with open("data/raw/udise/udise_state_stats_2023_2026.json", "r", encoding="utf-8") as f:
        raw = json.load(f)

    rows = []
    for rec in raw:
        st_name = "All India" if rec.get("regionType") == 10 else normalize_state_name(rec.get("regionName", ""))
        tot_sch = parse_number(rec.get("totSch") or rec.get("totSchools"))
        tot_stu = parse_number(rec.get("tenrF2Sec") or rec.get("totStudents"))
        tot_tch = parse_number(rec.get("ttch") or rec.get("totTch"))
        stu_b = parse_number(rec.get("totStudentB"))
        stu_g = parse_number(rec.get("totStudentG"))
        tch_m = parse_number(rec.get("totTchM"))
        tch_f = parse_number(rec.get("totTchF"))

        elec = parse_number(rec.get("elecPer"))
        water = parse_number(rec.get("waterPer"))
        toilet_g = parse_number(rec.get("toiletGPer"))
        toilet_b = parse_number(rec.get("toiletBPer"))
        comp = parse_number(rec.get("compPer"))
        internet = parse_number(rec.get("internetPer"))
        smart = parse_number(rec.get("smartPerFun"))
        lib = parse_number(rec.get("libBbnkRcorPer"))
        handwash = parse_number(rec.get("handwashPer"))
        ramp = parse_number(rec.get("rampWithHandrailPer"))

        rows.append({
            "year": rec.get("yearDesc"),
            "udise_state_code": str(rec.get("regionCd") or rec.get("regionCode") or ""),
            "state_name": st_name,
            "is_all_india": rec.get("regionType") == 10,
            "total_schools": int(tot_sch) if tot_sch is not None else None,
            "schools_govt": parse_number(rec.get("totSchoolGovt") or rec.get("tschGovt")),
            "schools_govt_aided": parse_number(rec.get("totSchoolGovtAided") or rec.get("tschGovtAided")),
            "schools_pvt_unaided": parse_number(rec.get("totSchoolPvt") or rec.get("tschPvtUnaided")),
            "schools_rural": parse_number(rec.get("totSchoolRural")),
            "schools_urban": parse_number(rec.get("totSchoolUrban")),
            "total_students": int(tot_stu) if tot_stu is not None else None,
            "students_boys": int(stu_b) if stu_b is not None else None,
            "students_girls": int(stu_g) if stu_g is not None else None,
            "girls_enrolment_pct": safe_pct(stu_g, tot_stu),
            "enrolment_foundational": parse_number(rec.get("tenrF")),
            "enrolment_preparatory": parse_number(rec.get("tenrP")),
            "enrolment_middle": parse_number(rec.get("tenrM")),
            "enrolment_secondary": parse_number(rec.get("tenrS")),
            "enrolment_sc": parse_number(rec.get("tenrF2SecSc")),
            "enrolment_st": parse_number(rec.get("tenrF2SecSt")),
            "enrolment_obc": parse_number(rec.get("tenrF2SecObc")),
            "enrolment_minority": parse_number(rec.get("tenrF2SecMinority")),
            "enrolment_govt": parse_number(rec.get("tenrF2SecGov")),
            "enrolment_govt_aided": parse_number(rec.get("tenrF2SecGovAided")),
            "enrolment_pvt_unaided": parse_number(rec.get("tenrF2SecPvtUnaided")),
            "total_teachers": int(tot_tch) if tot_tch is not None else None,
            "teachers_male": int(tch_m) if tch_m is not None else None,
            "teachers_female": int(tch_f) if tch_f is not None else None,
            "female_teacher_pct": safe_pct(tch_f, tot_tch),
            "overall_ptr": safe_ratio(tot_stu, tot_tch),
            "ptr_foundational": parse_number(rec.get("foundation")),
            "ptr_preparatory": parse_number(rec.get("preparatory")),
            "ptr_middle": parse_number(rec.get("middle")),
            "ptr_secondary": parse_number(rec.get("secondary")),
            "ger_foundational": parse_number(rec.get("fger")),
            "ger_preparatory": parse_number(rec.get("pger")),
            "ger_middle": parse_number(rec.get("mger")),
            "ger_higher_secondary": parse_number(rec.get("gerHSec")),
            "gpi_primary": parse_number(rec.get("gpiPry")),
            "gpi_upper_primary": parse_number(rec.get("gpiUPry")),
            "gpi_secondary": parse_number(rec.get("gpiSec")),
            "electricity_pct": elec,
            "electricity_func_pct": parse_number(rec.get("elecPerFun")),
            "drinking_water_pct": water,
            "girls_toilet_pct": toilet_g,
            "boys_toilet_pct": toilet_b,
            "handwash_pct": handwash,
            "computer_pct": comp,
            "internet_pct": internet,
            "smart_classroom_func_pct": smart,
            "library_pct": lib,
            "ramp_handrail_pct": ramp,
            "infrastructure_composite_pct": safe_mean([elec, water, toilet_g, comp, internet]),
            "digital_readiness_pct": safe_mean([comp, internet, smart]),
            "dropout_preparatory_pct": parse_number(rec.get("dpt")),
            "dropout_middle_pct": parse_number(rec.get("dmt")),
            "dropout_secondary_pct": parse_number(rec.get("dst")),
            "transition_foundational_to_prep_pct": parse_number(rec.get("tft")),
            "transition_prep_to_middle_pct": parse_number(rec.get("tmt")),
            "transition_middle_to_sec_pct": parse_number(rec.get("tst")),
            "pgi_score": parse_number(rec.get("overallScore")),
            "pgi_grade": rec.get("overallGrade"),
        })

    df = pd.DataFrame(rows).sort_values(["year", "is_all_india", "state_name"]).reset_index(drop=True)
    out = "data/processed/udise/udise_states_2023_2026.csv"
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} UDISE+ state-year rows -> {out}")
    return df


def build_udise_districts():
    with open("data/raw/udise/udise_district_highlights_2025_26.json", "r", encoding="utf-8") as f:
        raw = json.load(f)

    rows = []
    for rec in raw:
        st_name = normalize_state_name(rec.get("udiseStateName", ""))
        d_name = str(rec.get("udiseDistrictName") or rec.get("regionName") or "").strip().title()
        tot_sch = parse_number(rec.get("totSch"))
        tot_stu = parse_number(rec.get("tenrF2Sec"))
        tot_tch = parse_number(rec.get("ttch"))
        enr_govt = parse_number(rec.get("tenrF2SecGov"))
        enr_pvt = parse_number(rec.get("tenrF2SecPvtUnaided"))
        sch_govt = parse_number(rec.get("tschGovt"))
        sch_pvt = parse_number(rec.get("tschPvtUnaided"))
        enr_sc = parse_number(rec.get("tenrF2SecSc"))
        enr_st = parse_number(rec.get("tenrF2SecSt"))
        enr_obc = parse_number(rec.get("tenrF2SecObc"))
        enr_min = parse_number(rec.get("tenrF2SecMinority"))

        elec = parse_number(rec.get("elecPer"))
        water = parse_number(rec.get("waterPer"))
        toilet_g = parse_number(rec.get("toiletGPer"))
        toilet_b = parse_number(rec.get("toiletBPer"))
        comp = parse_number(rec.get("compPer"))
        internet = parse_number(rec.get("internetPer"))
        smart = parse_number(rec.get("smartPerFun"))
        lib = parse_number(rec.get("libBbnkRcorPer"))
        handwash = parse_number(rec.get("handwashPer"))
        ramp = parse_number(rec.get("rampWithHandrailPer"))

        rows.append({
            "year": rec.get("yearDesc", "2025-26"),
            "udise_state_code": str(rec.get("udiseStateCode", "")),
            "state_name": st_name,
            "udise_district_code": str(rec.get("udiseDistrictCode") or rec.get("regionCode") or ""),
            "district_name": d_name,
            "total_schools": int(tot_sch) if tot_sch is not None else None,
            "schools_govt": int(sch_govt) if sch_govt is not None else None,
            "schools_pvt_unaided": int(sch_pvt) if sch_pvt is not None else None,
            "govt_school_pct": safe_pct(sch_govt, tot_sch),
            "total_students": int(tot_stu) if tot_stu is not None else None,
            "enrolment_foundational": parse_number(rec.get("tenrF")),
            "enrolment_preparatory": parse_number(rec.get("tenrP")),
            "enrolment_middle": parse_number(rec.get("tenrM")),
            "enrolment_secondary": parse_number(rec.get("tenrS")),
            "enrolment_sc": enr_sc,
            "enrolment_st": enr_st,
            "enrolment_obc": enr_obc,
            "enrolment_minority": enr_min,
            "sc_enrolment_pct": safe_pct(enr_sc, tot_stu),
            "st_enrolment_pct": safe_pct(enr_st, tot_stu),
            "govt_enrolment_pct": safe_pct(enr_govt, tot_stu),
            "pvt_enrolment_pct": safe_pct(enr_pvt, tot_stu),
            "total_teachers": int(tot_tch) if tot_tch is not None else None,
            "overall_ptr": safe_ratio(tot_stu, tot_tch),
            "ptr_foundational": parse_number(rec.get("foundation")),
            "ptr_preparatory": parse_number(rec.get("preparatory")),
            "ptr_middle": parse_number(rec.get("middle")),
            "ptr_secondary": parse_number(rec.get("secondary")),
            "electricity_pct": elec,
            "electricity_func_pct": parse_number(rec.get("elecPerFun")),
            "drinking_water_pct": water,
            "girls_toilet_pct": toilet_g,
            "girls_toilet_func_pct": parse_number(rec.get("toiletGPerFun")),
            "boys_toilet_pct": toilet_b,
            "handwash_pct": handwash,
            "computer_pct": comp,
            "computer_func_pct": parse_number(rec.get("compPerFun")),
            "internet_pct": internet,
            "smart_classroom_func_pct": smart,
            "library_pct": lib,
            "playground_pct": parse_number(rec.get("pgroundPer")),
            "ramp_handrail_pct": ramp,
            "infrastructure_composite_pct": safe_mean([elec, water, toilet_g, comp, internet]),
            "digital_readiness_pct": safe_mean([comp, internet, smart]),
            "dropout_preparatory_pct": parse_number(rec.get("dpt")),
            "dropout_middle_pct": parse_number(rec.get("dmt")),
            "dropout_secondary_pct": parse_number(rec.get("dst")),
            "transition_foundational_to_prep_pct": parse_number(rec.get("tft")),
            "transition_prep_to_middle_pct": parse_number(rec.get("tmt")),
            "transition_middle_to_sec_pct": parse_number(rec.get("tst")),
            "pgi_score": parse_number(rec.get("overallScore")),
            "pgi_grade": rec.get("overallGrade"),
        })

    df = pd.DataFrame(rows).sort_values(["state_name", "district_name"]).reset_index(drop=True)
    out = "data/processed/udise/udise_districts_2025_26.csv"
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} UDISE+ 2025-26 district rows -> {out}")
    return df


def build_historical_comparison(df_udise_st: pd.DataFrame):
    # Historical U-DISE 2015-16 aggregated by normalized canonical state
    d15 = pd.read_csv("data/raw/2015_16_Districtwise.csv")
    d15["state_name"] = d15["STATNAME"].astype(str).apply(normalize_state_name)

    hist_rows = []
    for st, grp in d15.groupby("state_name"):
        sch = grp["SCHTOT"].sum()
        enr = grp["ENRTOT"].sum()
        tch = grp["TCHTOT"].sum()
        ele = grp["SELETOT"].sum()
        gtoil = grp["SGTOILTOT"].sum()
        comp = grp["SCOMPTOT"].sum()
        # Population-weighted Census 2011 literacy from district averages
        lit_valid = grp.dropna(subset=["OVERALL_LI", "TOTPOPULAT"])
        census_lit = None
        if not lit_valid.empty and lit_valid["TOTPOPULAT"].sum() > 0:
            census_lit = round(float((lit_valid["OVERALL_LI"] * lit_valid["TOTPOPULAT"]).sum() / lit_valid["TOTPOPULAT"].sum()), 2)
        hist_rows.append({
            "state_name": st,
            "districts_2015_16": int(len(grp)),
            "census_2011_literacy_pct": census_lit,
            "udise_2015_16_elem_schools": int(sch),
            "udise_2015_16_elem_enrolment": int(enr),
            "udise_2015_16_elem_teachers": int(tch),
            "udise_2015_16_electricity_pct": safe_pct(ele, sch),
            "udise_2015_16_girls_toilet_pct": safe_pct(gtoil, sch),
            "udise_2015_16_computer_pct": safe_pct(comp, sch),
        })
    df_hist = pd.DataFrame(hist_rows)

    # UDISE+ 2025-26 states
    u26 = df_udise_st[(df_udise_st["year"] == "2025-26") & (~df_udise_st["is_all_india"])].copy()
    # District counts per state in 2025-26
    d26 = pd.read_csv("data/processed/udise/udise_districts_2025_26.csv")
    d26_counts = d26.groupby("state_name")["udise_district_code"].count().rename("districts_2025_26").reset_index()
    u26 = u26.merge(d26_counts, on="state_name", how="left")

    # PLFS 2025 Literacy (rural+urban, 7+)
    plfs_lit = pd.read_csv("data/processed/plfs/plfs_literacy_2025.csv")
    plfs_lit_all = plfs_lit[plfs_lit["sector"] == "rural+urban"][
        ["state_name", "person_literacy_7plus", "male_literacy_7plus", "female_literacy_7plus"]
    ].rename(columns={
        "person_literacy_7plus": "plfs_2025_literacy_pct",
        "male_literacy_7plus": "plfs_2025_male_literacy_pct",
        "female_literacy_7plus": "plfs_2025_female_literacy_pct",
    })

    # Population Projections 2011 vs 2026
    pop = pd.read_csv("data/processed/integrated/population_projections_2011_2036.csv")
    pop_sub = pop[["state_name", "pop_2011_census", "pop_2026_proj"]]

    # AISHE 2023-24 context
    aishe = pd.read_csv("data/processed/aishe/aishe_states_2023_24.csv")
    aishe_sub = aishe[["state_name", "total_institutions_registered", "enrolment_total", "ger_total", "gpi_all"]].rename(columns={
        "total_institutions_registered": "aishe_2023_24_heis",
        "enrolment_total": "aishe_2023_24_enrolment",
        "ger_total": "aishe_2023_24_ger_pct",
        "gpi_all": "aishe_2023_24_gpi",
    })

    # PLFS 2025 Educated UR context
    plfs_emp = pd.read_csv("data/processed/plfs/plfs_education_employment_2025.csv")
    plfs_ur = plfs_emp[
        (plfs_emp["sector"] == "rural+urban")
        & (plfs_emp["gender"] == "person")
        & (plfs_emp["education_level"].isin(["graduate", "all_levels"]))
    ].pivot(index="state_name", columns="education_level", values=["lfpr", "ur"])
    plfs_ur.columns = [f"plfs_2025_{m}_{e}" for m, e in plfs_ur.columns]
    plfs_ur = plfs_ur.reset_index()

    merged = u26[[
        "state_name", "districts_2025_26", "total_schools", "total_students", "total_teachers",
        "overall_ptr", "electricity_pct", "drinking_water_pct", "girls_toilet_pct",
        "computer_pct", "internet_pct", "smart_classroom_func_pct", "infrastructure_composite_pct",
        "dropout_secondary_pct", "ger_higher_secondary"
    ]].rename(columns={
        "total_schools": "udise_2025_26_schools",
        "total_students": "udise_2025_26_students",
        "total_teachers": "udise_2025_26_teachers",
        "overall_ptr": "udise_2025_26_ptr",
        "electricity_pct": "udise_2025_26_electricity_pct",
        "drinking_water_pct": "udise_2025_26_water_pct",
        "girls_toilet_pct": "udise_2025_26_girls_toilet_pct",
        "computer_pct": "udise_2025_26_computer_pct",
        "internet_pct": "udise_2025_26_internet_pct",
        "smart_classroom_func_pct": "udise_2025_26_smart_class_pct",
        "infrastructure_composite_pct": "udise_2025_26_infra_composite_pct",
        "dropout_secondary_pct": "udise_2025_26_dropout_sec_pct",
        "ger_higher_secondary": "udise_2025_26_ger_hsec_pct",
    })

    for extra in [df_hist, plfs_lit_all, pop_sub, aishe_sub, plfs_ur]:
        merged = merged.merge(extra, on="state_name", how="left")

    # Compute genuine deltas where both historical and modern observations exist
    merged["literacy_change_pp_2011_to_2025"] = (
        merged["plfs_2025_literacy_pct"] - merged["census_2011_literacy_pct"]
    ).round(2)
    merged["electricity_change_pp_2015_to_2025"] = (
        merged["udise_2025_26_electricity_pct"] - merged["udise_2015_16_electricity_pct"]
    ).round(2)
    merged["computer_change_pp_2015_to_2025"] = (
        merged["udise_2025_26_computer_pct"] - merged["udise_2015_16_computer_pct"]
    ).round(2)
    merged["girls_toilet_change_pp_2015_to_2025"] = (
        merged["udise_2025_26_girls_toilet_pct"] - merged["udise_2015_16_girls_toilet_pct"]
    ).round(2)
    merged["comparability_note"] = np.where(
        merged["state_name"].isin(["Jammu & Kashmir", "Ladakh", "Dadra & Nagar Haveli and Daman & Diu"]),
        "UT boundaries reorganized after 2016 (J&K/Ladakh split in 2019; DNH & Daman&Diu merged in 2020); direct 2015-16 vs 2025-26 deltas withheld.",
        "U-DISE 2015-16 covers Elementary-offering schools; UDISE+ 2025-26 covers Pre-Primary to Class 12. Census 2011 is full enumeration vs PLFS 2025 household survey."
    )
    # Withhold direct 2015-16 school infra delta where UT boundaries changed
    reorg_mask = merged["state_name"].isin(["Jammu & Kashmir", "Ladakh", "Dadra & Nagar Haveli and Daman & Diu"])
    for col in [
        "electricity_change_pp_2015_to_2025",
        "computer_change_pp_2015_to_2025",
        "girls_toilet_change_pp_2015_to_2025",
        "literacy_change_pp_2011_to_2025",
    ]:
        merged.loc[reorg_mask, col] = np.nan

    out = "data/processed/integrated/historical_comparison_state.csv"
    merged.to_csv(out, index=False)
    print(f"Saved {len(merged)} integrated state comparison rows -> {out}")
    return merged


def build_metadata_and_dictionary():
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    registry = [
        {
            "dataset_key": "udise_plus_2025_26",
            "name": "UDISE+ School Education & District Highlights (2023-24 to 2025-26)",
            "department": "Department of School Education & Literacy (DoSEL), Ministry of Education, Govt. of India",
            "reference_period": "Academic Years 2023-24, 2024-25, and 2025-26 (Latest: 2025-26)",
            "publication_year": "2026",
            "download_date": now_iso,
            "source_url": "https://udiseplus.gov.in/",
            "api_endpoint": "https://api.udiseplus.gov.in/open-services/v1.1/",
            "granularity": "National, 36 States/UTs (3-year series), and 784 Districts (2025-26)",
            "record_counts": {"state_year_rows": 111, "district_rows_2025_26": 784},
            "status": "Active Primary",
            "key_indicators": [
                "Total schools & management split (Govt, Aided, Private)",
                "NEP 2020 stage enrolment (Foundational, Preparatory, Middle, Secondary)",
                "Teachers, gender split & stage-wise PTR",
                "Infrastructure % (Electricity, Drinking Water, Girls' Toilets, Computers, Internet, Smart Classrooms)",
                "Dropout rates & stage transition rates",
                "PGI-D District Performance Score & Grade"
            ],
            "limitations": "District open-API micro-table (784 districts) provides stage & social-category totals rather than district-level student gender totals (student/teacher gender breakdown is published at State/UT and National levels). Official GER follows NEP 5+3+3+4 age groups."
        },
        {
            "dataset_key": "aishe_2023_24",
            "name": "AISHE Final Report 2023-24 (All India Survey on Higher Education)",
            "department": "Department of Higher Education, Ministry of Education, Govt. of India",
            "reference_period": "Academic Year 2023-24",
            "publication_year": "2026",
            "download_date": now_iso,
            "source_url": "https://aishe.gov.in/",
            "document_url": "https://cdnbbsr.s3waas.gov.in/s392049debbe566ca5782a3045cf300a3c/uploads/2026/07/202607131602421770.pdf",
            "granularity": "National + 36 States/UTs",
            "record_counts": {"rows": 37},
            "status": "Active Primary",
            "key_indicators": [
                "Universities (1,289), Colleges (48,246), Standalone Institutions (15,221)",
                "Total higher education enrolment (4,50,01,123) by gender, level (Ph.D., PG, UG, Diploma) and SC/ST/OBC",
                "Gross Enrolment Ratio (GER 18-23 yrs: 30.0%) & Gender Parity Index (GPI: 1.08)",
                "College density per lakh 18-23 population (32) & Teachers (17,32,294) / PTR (25)"
            ],
            "limitations": "State/UT-level final report aggregates (district-level AISHE institution tables are not published at full GER/enrolment granularity in the PDF report). Per official Table 19 notes, AISHE 2023-24 GER denominator uses Census 2011-based 18-23 age-group population."
        },
        {
            "dataset_key": "plfs_2025",
            "name": "PLFS Annual Report 2025 (Periodic Labour Force Survey)",
            "department": "National Statistics Office (NSO), Ministry of Statistics & Programme Implementation (MoSPI)",
            "reference_period": "Calendar Year January - December 2025",
            "publication_year": "2026 (March 2026; Revised May 2026)",
            "download_date": now_iso,
            "source_url": "https://www.mospi.gov.in/",
            "document_url": "https://www.mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf",
            "granularity": "National + 36 States/UTs across Rural/Urban/All, Male/Female/Person, 10 Education Levels",
            "record_counts": {"literacy_rows": 111, "education_employment_rows": 3330},
            "status": "Active Primary",
            "key_indicators": [
                "2025 Literacy Rate (Age 7+ All-India: 81.1%, Male: 87.5%, Female: 74.9%) by Rural/Urban",
                "Labour Force Participation Rate (LFPR, 15+ Usual Status ps+ss)",
                "Worker Population Ratio (WPR, 15+)",
                "Unemployment Rate (UR, 15+) across 10 educational levels (All India UR: 3.1%, Graduate UR: 11.2%)"
            ],
            "limitations": "Household sample survey estimates (Usual Status ps+ss for ages 15+, calendar year 2025 revamped sampling design); must not be treated as a decennial Census enumeration or pooled directly with school enrolment counts."
        },
        {
            "dataset_key": "population_projections_2011_2036",
            "name": "Population Projections for India & States 2011-2036 (Technical Group Report)",
            "department": "National Commission on Population, Ministry of Health & Family Welfare (MoHFW)",
            "reference_period": "2011 Census Base + Quinquennial Projections (2016, 2021, 2026, 2031, 2036)",
            "publication_year": "2019 (Official Continuing Series)",
            "download_date": now_iso,
            "source_url": "https://nhm.gov.in/New_Updates_2018/Report_Population_Projection_2019.pdf",
            "granularity": "National + 36 States/UTs",
            "record_counts": {"rows": 37},
            "status": "Active Supporting",
            "key_indicators": [
                "2011 Census Total Population (1,210,855,000)",
                "2026 Official Projected Population (1,423,435,000; Male 729.6M, Female 693.8M)",
                "2031 & 2036 State-wise Demographic Projections"
            ],
            "limitations": "Official demographic projections interpolated/extrapolated from Census 2011 cohort-component methodology rather than direct Census counts."
        },
        {
            "dataset_key": "census_pca_2011_historical",
            "name": "Census of India 2011 — Primary Census Abstract (Historical Baseline)",
            "department": "Office of the Registrar General & Census Commissioner, Ministry of Home Affairs",
            "reference_period": "Census 2011",
            "publication_year": "2013",
            "download_date": "Retained Legacy Baseline",
            "source_url": "https://censusindia.gov.in/",
            "granularity": "640 Census Districts (Baseline)",
            "record_counts": {"rows": 640},
            "status": "Historical Baseline",
            "key_indicators": ["District Total Population", "2011 Literacy Rate (Overall/Male/Female)", "SC/ST Population Shares", "Urbanization Rate"],
            "limitations": "Retained strictly as the historical Census baseline prior to 2014-2025 state/district reorganizations."
        },
        {
            "dataset_key": "udise_2015_16_historical",
            "name": "U-DISE 2015-16 District & State Archive (Historical Baseline)",
            "department": "National University of Educational Planning and Administration (NUEPA) / DoSEL",
            "reference_period": "Academic Year 2015-16",
            "publication_year": "2016",
            "download_date": "Retained Legacy Baseline",
            "source_url": "https://udiseplus.gov.in/",
            "granularity": "680 Historical Districts & 36 States/UTs",
            "record_counts": {"district_rows": 680, "elementary_state_rows": 36},
            "status": "Historical Baseline",
            "key_indicators": ["2015-16 Elementary Schools & Enrolment", "2015-16 Electricity, Girls' Toilet, Computer Coverage", "GeoJSON 594-polygon district linkage"],
            "limitations": "Covers pre-2017 district boundaries (680 districts) and pre-NEP Elementary definitions; retained for longitudinal infrastructure shift comparison and legacy district map comparison."
        },
        {
            "dataset_key": "nsp_scholarship_schemes_2025",
            "name": "National Scholarship Portal (NSP) & AICTE/UGC Central Schemes Reference",
            "department": "Department of Higher Education, DoSEL, MoMA, MoSJE, MoTA, AICTE, UGC",
            "reference_period": "2024-25 / 2025-26 Scheme Guidelines",
            "publication_year": "2025",
            "download_date": "Curated Official Reference",
            "source_url": "https://scholarships.gov.in/",
            "granularity": "8 Central Scholarship Schemes & 23 Rule Criteria",
            "record_counts": {"schemes": 8, "rules": 23},
            "status": "Active Reference",
            "key_indicators": ["Income ceilings", "Minimum academic cutoffs", "Annual grant amounts", "Budget allocated & disbursed estimates"],
            "limitations": "Scheme allocation/disbursement baselines represent scheme-level reference parameters for funding simulation."
        }
    ]

    with open("data/metadata/dataset_registry.json", "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

    # Generate concise data dictionary across processed datasets
    dictionary = {}
    targets = {
        "udise_states_2023_2026": "data/processed/udise/udise_states_2023_2026.csv",
        "udise_districts_2025_26": "data/processed/udise/udise_districts_2025_26.csv",
        "aishe_states_2023_24": "data/processed/aishe/aishe_states_2023_24.csv",
        "plfs_literacy_2025": "data/processed/plfs/plfs_literacy_2025.csv",
        "plfs_education_employment_2025": "data/processed/plfs/plfs_education_employment_2025.csv",
        "population_projections_2011_2036": "data/processed/integrated/population_projections_2011_2036.csv",
        "historical_comparison_state": "data/processed/integrated/historical_comparison_state.csv",
    }
    for name, path in targets.items():
        if os.path.exists(path):
            df = pd.read_csv(path)
            dictionary[name] = {
                "file_path": path,
                "row_count": int(len(df)),
                "column_count": int(len(df.columns)),
                "columns": [
                    {
                        "name": col,
                        "dtype": str(df[col].dtype),
                        "non_null_count": int(df[col].notna().sum()),
                        "null_count": int(df[col].isna().sum()),
                    }
                    for col in df.columns
                ],
            }

    with open("data/metadata/data_dictionary.json", "w", encoding="utf-8") as f:
        json.dump(dictionary, f, indent=2)
    print("Saved data/metadata/dataset_registry.json and data/metadata/data_dictionary.json")


def main():
    df_udise_st = build_udise_states()
    build_udise_districts()
    build_historical_comparison(df_udise_st)
    build_metadata_and_dictionary()


if __name__ == "__main__":
    main()

