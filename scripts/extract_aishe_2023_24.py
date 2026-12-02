"""
Extract structured state-wise and level-wise higher education tables from
official AISHE Final Report 2023-24 PDF (Ministry of Education, Govt of India).
"""
import os
import sys
import pdfplumber
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scripts.common_normalizer import normalize_state_name, parse_number

PDF_PATH = os.path.join("data", "raw", "aishe", "AISHE_Final_Report_2023_24.pdf")
OUT_DIR = os.path.join("data", "processed", "aishe")
os.makedirs(OUT_DIR, exist_ok=True)


def extract_rows_by_state(page, state_col=1):
    tables = page.extract_tables()
    if not tables:
        return {}
    rows = {}
    for r in tables[0]:
        if not r or len(r) <= state_col:
            continue
        raw_st = r[state_col]
        first_cell = (r[0] or "").strip()
        if not raw_st and "india" in first_cell.lower():
            raw_st = first_cell
        if not raw_st:
            continue
        st = normalize_state_name(raw_st)
        if st in ("States/UTs", "Sl. No.", "Sl No", "2", ""):
            continue
        if st and not st.isdigit():
            rows[st] = r
    return rows


def main():
    with pdfplumber.open(PDF_PATH) as pdf:
        t1a = extract_rows_by_state(pdf.pages[84 - 1])     # Institutions Registered & Responded
        t4 = extract_rows_by_state(pdf.pages[88 - 1])      # Colleges per lakh 18-23 pop & avg enrolment
        t6_1 = extract_rows_by_state(pdf.pages[92 - 1])    # Ph.D., M.Phil., PG
        t6_2 = extract_rows_by_state(pdf.pages[93 - 1])    # UG, PG Diploma, Diploma
        t6_3 = extract_rows_by_state(pdf.pages[94 - 1])    # Certificate, Integrated, Grand Total
        t14 = extract_rows_by_state(pdf.pages[142 - 1])    # Social Group enrolment
        t19 = extract_rows_by_state(pdf.pages[160 - 1])    # GER (All, SC, ST)
        t20 = extract_rows_by_state(pdf.pages[161 - 1])    # GPI (All, SC, ST)
        t22 = extract_rows_by_state(pdf.pages[166 - 1])    # Faculty Grand Total
        t25 = extract_rows_by_state(pdf.pages[176 - 1])    # PTR Higher Ed

    all_states = sorted(set(t4.keys()) | set(t19.keys()))
    records = []
    for st in all_states:
        r1a = t1a.get(st, [])
        r4 = t4.get(st, [])
        r6_1 = t6_1.get(st, [])
        r6_2 = t6_2.get(st, [])
        r6_3 = t6_3.get(st, [])
        r14 = t14.get(st, [])
        r19 = t19.get(st, [])
        r20 = t20.get(st, [])
        r22 = t22.get(st, [])
        r25 = t25.get(st, [])

        records.append({
            "state_name": st,
            "reference_year": "2023-24",
            "universities_registered": parse_number(r1a[2] if len(r1a) > 2 else None, 0),
            "universities_responded": parse_number(r1a[3] if len(r1a) > 3 else None, 0),
            "colleges_registered": parse_number(r4[2] if len(r4) > 2 else (r1a[5] if len(r1a) > 5 else None), 0),
            "colleges_responded": parse_number(r4[4] if len(r4) > 4 else (r1a[6] if len(r1a) > 6 else None), 0),
            "colleges_per_lakh_pop_18_23": parse_number(r4[3] if len(r4) > 3 else None),
            "avg_enrolment_per_college": parse_number(r4[5] if len(r4) > 5 else None),
            "standalone_registered": parse_number(r1a[8] if len(r1a) > 8 else None, 0),
            "standalone_responded": parse_number(r1a[9] if len(r1a) > 9 else None, 0),
            "total_institutions_registered": parse_number(r1a[11] if len(r1a) > 11 else None, 0),
            "enrolment_male": parse_number(r6_3[8] if len(r6_3) > 8 else None, 0),
            "enrolment_female": parse_number(r6_3[9] if len(r6_3) > 9 else None, 0),
            "enrolment_total": parse_number(r6_3[10] if len(r6_3) > 10 else None, 0),
            "enrolment_phd": parse_number(r6_1[4] if len(r6_1) > 4 else None, 0),
            "enrolment_pg": parse_number(r6_1[10] if len(r6_1) > 10 else None, 0),
            "enrolment_ug": parse_number(r6_2[4] if len(r6_2) > 4 else None, 0),
            "enrolment_diploma": parse_number(r6_2[10] if len(r6_2) > 10 else None, 0),
            "enrolment_sc": parse_number(r14[7] if len(r14) > 7 else None, 0),
            "enrolment_st": parse_number(r14[10] if len(r14) > 10 else None, 0),
            "enrolment_obc": parse_number(r14[13] if len(r14) > 13 else None, 0),
            "ger_male": parse_number(r19[2] if len(r19) > 2 else None),
            "ger_female": parse_number(r19[3] if len(r19) > 3 else None),
            "ger_total": parse_number(r19[4] if len(r19) > 4 else None),
            "ger_sc": parse_number(r19[7] if len(r19) > 7 else None),
            "ger_st": parse_number(r19[10] if len(r19) > 10 else None),
            "gpi_all": parse_number(r20[2] if len(r20) > 2 else None),
            "gpi_sc": parse_number(r20[3] if len(r20) > 3 else None),
            "gpi_st": parse_number(r20[4] if len(r20) > 4 else None),
            "teachers_male": parse_number(r22[5] if len(r22) > 5 else None, 0),
            "teachers_female": parse_number(r22[6] if len(r22) > 6 else None, 0),
            "teachers_total": parse_number(r22[7] if len(r22) > 7 else None, 0),
            "ptr_all_institutions": parse_number(r25[2] if len(r25) > 2 else None),
            "ptr_regular_mode": parse_number(r25[3] if len(r25) > 3 else None),
        })

    df = pd.DataFrame(records)
    # Sort states alphabetically with All India at the end
    df["_is_india"] = df["state_name"] == "All India"
    df = df.sort_values(["_is_india", "state_name"]).drop(columns=["_is_india"]).reset_index(drop=True)
    out_csv = os.path.join(OUT_DIR, "aishe_states_2023_24.csv")
    df.to_csv(out_csv, index=False)

    all_ind = df[df["state_name"] == "All India"].iloc[0]
    print(f"Saved {len(df)} AISHE 2023-24 rows to {out_csv}")
    print(
        f"Verify All India -> Universities: {all_ind['universities_registered']}, "
        f"Colleges: {all_ind['colleges_registered']}, Enrolment: {all_ind['enrolment_total']:,}, "
        f"GER: {all_ind['ger_total']}%, GPI: {all_ind['gpi_all']}, Teachers: {all_ind['teachers_total']:,}"
    )


if __name__ == "__main__":
    main()
