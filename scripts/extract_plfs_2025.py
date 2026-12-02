"""
Extract official PLFS Annual Report 2025 (January - December 2025, MoSPI/NSO)
state-wise literacy rates and education-level labour force indicators (LFPR, WPR, UR).
"""
import os
import sys
import pdfplumber
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scripts.common_normalizer import normalize_state_name, parse_number

PDF_PATH = os.path.join("data", "raw", "plfs", "PLFS_Annual_Report_2025.pdf")
OUT_DIR = os.path.join("data", "processed", "plfs")
os.makedirs(OUT_DIR, exist_ok=True)

EDU_COLS = [
    "not_literate",
    "literate_upto_primary",
    "middle",
    "secondary",
    "higher_secondary",
    "diploma_certificate",
    "graduate",
    "post_graduate_and_above",
    "secondary_and_above",
    "all_levels",
]

# Exact page mapping verified in PLFS Annual Report 2025
# Each table spans 9 pages: rural (male, female, person), urban (male, female, person), rural+urban (male, female, person)
SUB_GROUPS = [
    ("rural", "male"),
    ("rural", "female"),
    ("rural", "person"),
    ("urban", "male"),
    ("urban", "female"),
    ("urban", "person"),
    ("rural+urban", "male"),
    ("rural+urban", "female"),
    ("rural+urban", "person"),
]


def parse_plfs_table_page(page):
    tables = page.extract_tables()
    if not tables:
        return []
    rows = []
    for r in tables[0]:
        if not r or not r[0]:
            continue
        raw_st = str(r[0]).replace("\n", " ").strip()
        if raw_st.startswith("(") or "state" in raw_st.lower() or "table" in raw_st.lower():
            continue
        st = normalize_state_name(raw_st)
        if not st:
            continue
        rows.append((st, r[1:]))
    return rows


def main():
    with pdfplumber.open(PDF_PATH) as pdf:
        # 1. Extract Table (7): Literacy Rate (pages 85, 86, 87 -> rural, urban, rural+urban)
        lit_records = []
        for sector, pno in [("rural", 85), ("urban", 86), ("rural+urban", 87)]:
            for st, vals in parse_plfs_table_page(pdf.pages[pno - 1]):
                if len(vals) >= 6:
                    lit_records.append({
                        "state_name": st,
                        "survey_period": "Jan-Dec 2025",
                        "sector": sector,
                        "male_literacy_7plus": parse_number(vals[0]),
                        "male_literacy_5plus": parse_number(vals[1]),
                        "female_literacy_7plus": parse_number(vals[2]),
                        "female_literacy_5plus": parse_number(vals[3]),
                        "person_literacy_7plus": parse_number(vals[4]),
                        "person_literacy_5plus": parse_number(vals[5]),
                    })

        df_lit = pd.DataFrame(lit_records)
        lit_path = os.path.join(OUT_DIR, "plfs_literacy_2025.csv")
        df_lit.to_csv(lit_path, index=False)

        # 2. Extract Tables 22 (LFPR, p.202-210), 23 (WPR, p.211-219), 24 (UR, p.220-228)
        edu_records = {}
        for metric_name, start_page in [("lfpr", 202), ("wpr", 211), ("ur", 220)]:
            for idx, (sector, gender) in enumerate(SUB_GROUPS):
                pno = start_page + idx
                for st, vals in parse_plfs_table_page(pdf.pages[pno - 1]):
                    if len(vals) < len(EDU_COLS):
                        continue
                    for col_idx, edu_lvl in enumerate(EDU_COLS):
                        key = (st, sector, gender, edu_lvl)
                        if key not in edu_records:
                            edu_records[key] = {
                                "state_name": st,
                                "survey_period": "Jan-Dec 2025",
                                "sector": sector,
                                "gender": gender,
                                "education_level": edu_lvl,
                            }
                        edu_records[key][metric_name] = parse_number(vals[col_idx])

        df_edu = pd.DataFrame(list(edu_records.values()))
        edu_path = os.path.join(OUT_DIR, "plfs_education_employment_2025.csv")
        df_edu.to_csv(edu_path, index=False)

    # Validation prints
    ind_lit = df_lit[(df_lit["state_name"] == "All India") & (df_lit["sector"] == "rural+urban")].iloc[0]
    ind_all = df_edu[
        (df_edu["state_name"] == "All India")
        & (df_edu["sector"] == "rural+urban")
        & (df_edu["gender"] == "person")
        & (df_edu["education_level"] == "all_levels")
    ].iloc[0]
    ind_grad = df_edu[
        (df_edu["state_name"] == "All India")
        & (df_edu["sector"] == "rural+urban")
        & (df_edu["gender"] == "person")
        & (df_edu["education_level"] == "graduate")
    ].iloc[0]
    print(f"Saved {len(df_lit)} PLFS 2025 literacy rows -> {lit_path}")
    print(f"Verify All-India Literacy 7+: Person={ind_lit['person_literacy_7plus']}%, Male={ind_lit['male_literacy_7plus']}%, Female={ind_lit['female_literacy_7plus']}%")
    print(f"Saved {len(df_edu)} PLFS 2025 education-employment rows -> {edu_path}")
    print(f"Verify All-India (15+ all): LFPR={ind_all['lfpr']}%, WPR={ind_all['wpr']}%, UR={ind_all['ur']}%")
    print(f"Verify All-India Graduate: LFPR={ind_grad['lfpr']}%, WPR={ind_grad['wpr']}%, UR={ind_grad['ur']}%")


if __name__ == "__main__":
    main()

