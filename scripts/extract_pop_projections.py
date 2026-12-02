"""
Extract official State/UT-wise Population Projections (2011-2036) from
Report of the Technical Group on Population Projections (NCP / MoHFW).
"""
import os
import sys
import re
import pdfplumber
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scripts.common_normalizer import normalize_state_name, parse_number

PDF_PATH = os.path.join("data", "raw", "census", "Population_Projection_2011_2036.pdf")
OUT_DIR = os.path.join("data", "processed", "integrated")
os.makedirs(OUT_DIR, exist_ok=True)


def parse_pop_page(page):
    txt = page.extract_text() or ""
    rows = {}
    for line in txt.splitlines():
        line_clean = line.strip()
        # Match either INDIA or numbered state line with alphabetic state name
        m = re.match(r"^(?:INDIA|0?\s*\d{1,2})\s+([A-Za-z].+?)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)$", line_clean)
        if line_clean.startswith("INDIA "):
            parts = line_clean.split()
            rows["All India"] = [parse_number(x) * 1000 for x in parts[1:10]]
        elif m:
            st = normalize_state_name(m.group(1))
            vals = [parse_number(m.group(i)) * 1000 for i in range(2, 11)]
            rows[st] = vals
    return rows


def main():
    with pdfplumber.open(PDF_PATH) as pdf:
        p1 = parse_pop_page(pdf.pages[263 - 1])  # 2011, 2016, 2021
        p2 = parse_pop_page(pdf.pages[264 - 1])  # 2026, 2031, 2036

    records = []
    for st in sorted(set(p1.keys()) | set(p2.keys())):
        v1 = p1.get(st, [None] * 9)
        v2 = p2.get(st, [None] * 9)
        records.append({
            "state_name": st,
            "pop_2011_census": v1[0],
            "pop_2016_proj": v1[3],
            "pop_2021_proj": v1[6],
            "pop_2026_proj": v2[0],
            "pop_2026_male_proj": v2[1],
            "pop_2026_female_proj": v2[2],
            "pop_2031_proj": v2[3],
            "pop_2036_proj": v2[6],
        })

    df = pd.DataFrame(records)
    df["_is_india"] = df["state_name"] == "All India"
    df = df.sort_values(["_is_india", "state_name"]).drop(columns=["_is_india"]).reset_index(drop=True)
    out_csv = os.path.join(OUT_DIR, "population_projections_2011_2036.csv")
    df.to_csv(out_csv, index=False)
    print(f"Saved {len(df)} state population projection rows -> {out_csv}")
    ind = df[df["state_name"] == "All India"].iloc[0]
    print(f"Verify All India Pop -> 2011 Census: {ind['pop_2011_census']:,}, 2026 Projected: {ind['pop_2026_proj']:,}")


if __name__ == "__main__":
    main()
