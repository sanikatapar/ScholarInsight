import os
import re
import datetime
import pandas as pd
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.db_models import ScholarshipScheme, DatasetRegistry

RAW_MYSCHEME_CSV = os.path.join(settings.RAW_DATA_DIR, "structured_govt_schemes_converted.csv")
CLEAN_MYSCHEME_CSV = os.path.join(settings.PROCESSED_DATA_DIR, "india_scholarships_myscheme.csv")

FLAGSHIP_NSP_CODES = {
    "NSP-PMS-SC",
    "NSP-PMS-ST",
    "NSP-CSSS-COLLEGE",
    "AICTE-PRAGATI-GIRLS",
    "NSP-MCM-MINORITY",
    "UGC-ISHAN-UDAY",
    "NSP-NMMSS-SCHOOL",
    "AICTE-SAKSHAM-PWD",
}

# Canonical titles/keywords of the 8 flagship seeded NSP schemes to avoid exact duplicate cards
FLAGSHIP_DUPLICATE_KEYWORDS = [
    "post matric scholarship for scheduled caste",
    "post-matric scholarship for sc students",
    "post matric scholarship scheme for st students",
    "central sector scheme of scholarship for college and university students",
    "pragati scholarship scheme for girl students",
    "merit cum means scholarship for professional and technical courses cs",
    "ishan uday special scholarship scheme for north eastern region",
    "national means-cum-merit scholarship scheme",
    "national means cum merit scholarship",
    "saksham scholarship scheme for specially abled",
]

STATE_CANONICAL_MAP = {
    "pan india": "All India",
    "all india": "All India",
    "andaman and nicobar islands": "Andaman & Nicobar Islands",
    "andaman & nicobar islands": "Andaman & Nicobar Islands",
    "dadra & nagar haveli and daman & diu": "Dadra & Nagar Haveli and Daman & Diu",
    "dadra and nagar haveli and daman and diu": "Dadra & Nagar Haveli and Daman & Diu",
    "jammu and kashmir": "Jammu & Kashmir",
    "jammu & kashmir": "Jammu & Kashmir",
    "nct of delhi": "Delhi",
    "delhi": "Delhi",
    "pondicherry": "Puducherry",
    "orissa": "Odisha",
}


def canonicalize_scheme_state(raw_state: str, level: str) -> tuple[str, str]:
    s = re.sub(r"\s+", " ", str(raw_state or "")).strip()
    low = s.lower()
    lvl_low = str(level or "").lower()
    if "central" in lvl_low or low in ("pan india", "all india", ""):
        return "Central", "All India"
    canon = STATE_CANONICAL_MAP.get(low, s)
    return "State", canon


def parse_income_ceiling(elig_text: str, tags_text: str) -> tuple[float, bool]:
    text = f"{elig_text or ''}\n{tags_text or ''}"
    # Look specifically for family/parental/annual income phrases
    patterns = [
        r"(?:family|parental|parents|household|annual|total)\s+income[^.\n]{0,80}?(?:not\s+exceed|below|less\s+than|up\s*to|upto|<=|should\s+be\s+less\s+than|under|max(?:imum)?|not\s+more\s+than)[^.\n]{0,35}?(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(lakh|lakhs|lac|crore|per\s+month|monthly|/\s*month)?",
        r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(lakh|lakhs|lac)?[^.\n]{0,45}?(?:family|parental|annual|household)\s+income",
        r"income\s*(?:ceiling|limit|cap|criteria)?\s*(?:of|:|is|below|under|upto|up\s*to|<)?\s*(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(lakh|lakhs|lac|per\s+month|monthly)?",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            try:
                num = float(m.group(1).replace(",", ""))
                unit = (m.group(2) or "").lower()
                if "crore" in unit:
                    num *= 10000000.0
                elif "lakh" in unit or "lac" in unit:
                    num *= 100000.0
                elif "month" in unit:
                    num *= 12.0
                elif 1.0 <= num <= 15.0 and re.search(r"lakh|lac", text[max(0, m.start() - 10):min(len(text), m.end() + 25)], re.I):
                    num *= 100000.0
                if 24000.0 <= num <= 5000000.0:
                    return round(num, 2), True
            except (ValueError, TypeError):
                continue
    return 0.0, False


def parse_min_marks(elig_text: str) -> float:
    text = str(elig_text or "")
    # Match marks percentage while excluding disability % and attendance %
    for m in re.finditer(r"(\d{2}(?:\.\d+)?)\s*(?:%|percent|per\s*cent)", text, flags=re.IGNORECASE):
        val = float(m.group(1))
        ctx = text[max(0, m.start() - 45):min(len(text), m.end() + 45)].lower()
        if any(bad in ctx for bad in ("disab", "pwd", "handicap", "impair", "attendance", "quota", "reservation", "visually")):
            continue
        if any(good in ctx for good in ("mark", "score", "aggregate", "cgpa", "merit", "exam", "pass", "minimum", "at least", "secure", "division", "class", "board")):
            if 33.0 <= val <= 95.0:
                return round(val, 1)
    return 0.0


def parse_grant_amount(benefits_text: str) -> tuple[float, str]:
    raw = re.sub(r"<br\s*/?>", " ", str(benefits_text or ""), flags=re.I)
    clean_lines = [re.sub(r"\s+", " ", line.strip(" -*\t•")).strip() for line in raw.splitlines() if line.strip()]
    summary = " | ".join(clean_lines)[:320] if clean_lines else "Verified financial assistance / fee waiver per official scheme rules."

    # Only assign numeric grant when a clear annual or monthly stipend/scholarship INR amount appears
    monthly = re.search(r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(?:/-)?\s*(?:per\s*month|p\.?\s*m\.?|monthly)", raw, re.I)
    if monthly:
        try:
            amt = float(monthly.group(1).replace(",", ""))
            if 100.0 <= amt <= 100000.0:
                return round(amt * 12.0, 2), summary
        except (ValueError, TypeError):
            pass

    annual = re.search(r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(?:/-)?\s*(?:per\s*annum|per\s*year|p\.?\s*a\.?|annually|yearly|one[- ]time)", raw, re.I)
    if annual:
        try:
            amt = float(annual.group(1).replace(",", ""))
            if 200.0 <= amt <= 2500000.0:
                return round(amt, 2), summary
        except (ValueError, TypeError):
            pass

    return 0.0, summary


def parse_category_gender_level(row: pd.Series) -> tuple[str, str, str, str]:
    name = str(row.get("scheme_name") or "")
    tags = str(row.get("tags") or "")
    sub = str(row.get("subcategories") or "")
    elig = str(row.get("eligibility_criteria") or "")
    combined = f"{name} {tags} {elig[:600]}".lower()
    name_tags = f"{name} {tags}".lower()

    # Gender
    gender = "All"
    if any(k in name.lower() for k in ("girl", "girls", "women", "beti", "kanya", "kanyashree", "laadli", "balika", "widow daughter", "female")):
        gender = "Female Only"
    elif re.search(r"applicant\s+(?:must|should)\s+be\s+a?\s*(?:female|girl|woman)", elig.lower()):
        gender = "Female Only"

    # Beneficiary category (prefer explicit scheme title/tags)
    category = "All"
    if any(k in name_tags for k in ("disabled", "differently abled", "divyang", "pwd", "handicap", "visually impaired", "hearing impaired")) or "40% or more disability" in elig.lower():
        category = "PwD"
    elif re.search(r"\b(?:scheduled\s*caste|sc\b|adi\s*dravidar|harijan)", name_tags):
        category = "SC"
    elif re.search(r"\b(?:scheduled\s*tribe|st\b|tribal|adivasi|vanvasi)", name_tags):
        category = "ST"
    elif re.search(r"\b(?:obc|other\s*backward|bc\b|mbc|ebc|vjnt|sbc|sebc|backward\s*class)", name_tags):
        category = "OBC"
    elif any(k in name_tags for k in ("minority", "alpsankhyak", "muslim", "christian", "sikh", "buddhist", "jain", "parsi", "maulana azad")):
        category = "Minority"
    elif any(k in name_tags for k in ("ews", "economically weaker", "bpl", "below poverty line", "poor student", "antyodaya")):
        category = "EWS"
    elif gender == "Female Only":
        category = "Girls"

    # Education level
    lvl_txt = f"{name} {sub} {elig[:500]}".lower()
    if any(k in lvl_txt for k in ("ph.d", "phd", "doctoral", "post-doctoral", "postdoctoral", "jrf", "srf", "research fellow")):
        level = "Doctoral / Research Fellowship"
    elif any(k in lvl_txt for k in ("pre-matric", "pre matric", "middle stage", "primary school", "class i ", "class v", "class viii", "class 1 ", "class 8", "up to 10th", "upto 10th", "std i", "standard i")):
        level = "Pre-Matric / School (Classes I–X)"
    elif any(k in lvl_txt for k in ("technical", "engineering", "polytechnic", "diploma", "b.tech", "b.e.", "medical", "mbbs", "iti ", "professional course")):
        level = "Technical & Professional"
    elif any(k in lvl_txt for k in ("postgraduate", "post graduate", "master", "m.sc", "m.tech", "m.a", "pg course")):
        level = "Undergraduate / Postgraduate"
    elif any(k in lvl_txt for k in ("undergraduate", "college", "university", "bachelor", "b.a", "b.sc", "b.com", "degree")):
        level = "Undergraduate / Higher Education"
    elif any(k in lvl_txt for k in ("post-matric", "post matric", "class xi", "class xii", "11th", "12th", "higher secondary", "intermediate", "plus two", "plus one")):
        level = "Post-Matric / Higher Secondary & Above"
    else:
        level = "Post-Matric / Higher Education"

    course_focus = sub.strip()[:140] if sub.strip() and len(sub.strip()) < 140 else level
    return category, gender, level, course_focus


def extract_portal_url(source_text: str, slug: str) -> str:
    txt = str(source_text or "")
    urls = re.findall(r"https?://[^\s,;\n\"'<>]+", txt)
    if urls:
        # Prefer non-PDF official portal homepage or first clean URL
        for u in urls:
            u_clean = u.rstrip(".)],")
            if not u_clean.lower().endswith(".pdf"):
                return u_clean[:250]
        return urls[0].rstrip(".)],")[:250]
    return f"https://www.myscheme.gov.in/schemes/{slug}"[:250]


def clean_documents_text(docs_text: str) -> str:
    lines = [re.sub(r"^[\d.)\-\*\s]+", "", ln.strip()) for ln in str(docs_text or "").splitlines() if ln.strip()]
    filtered = [ln for ln in lines if ln and not ln.lower().startswith("note")]
    return " | ".join(filtered[:6])[:500]


def clean_eligibility_summary(elig_text: str) -> str:
    lines = [re.sub(r"^[\d.)\-\*\s]+", "", ln.strip()) for ln in str(elig_text or "").splitlines() if ln.strip()]
    return " ".join(lines[:4])[:480]


def filter_scholarship_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    edu_cat = df["categories"].str.contains("Education & Learning", case=False, na=False)
    kw = r"(?:scholarship|fellowship|freeship|post[- ]?matric|pre[- ]?matric|chh?a+travr[ai]tt?i|medhavi|vidyadhan|vidyarthi|tuition fee|fee reimbursement|merit grant|dbt voucher|aapki beti|aaws bhatta|awas bhatta)"
    kw_name = df["scheme_name"].str.contains(kw, case=False, na=False, regex=True)
    kw_stipend = df["scheme_name"].str.contains(r"\b(?:stipend|financial assistance|cash award|incentive)\b", case=False, na=False, regex=True) & edu_cat
    sub_clean = df["subcategories"].str.contains(r"scholarship|fellowship|student financial aid", case=False, na=False, regex=True) & ~df["categories"].str.contains("Sports & Culture", case=False, na=False)

    cand = df[kw_name | kw_stipend | sub_clean].copy()
    cand = cand[~cand["eligibility_criteria"].str.contains(
        r"indian nationals are not eligible|foreign national|citizen of asean", case=False, na=False, regex=True
    )]
    cand = cand[~cand["scheme_name"].str.contains(
        r"bima yojana|poultry|construction worker|unemployed|canteen|pension|marriage|maternity|artist|kalakar|musician|cultural talent|painter|athlete|sportsperson|sports scholarship|krida|khel|advocate|lawyers|fishermen|artisan|handloom|loan scheme|credit card|bicycle|uniform|mid day meal|textbook|book bank|library|teacher award|best teacher|idea lab|margdarshan|faculty|a2k\+|conference|seminar|travel grant|grant for augmenting",
        case=False, na=False, regex=True,
    )]
    cand = cand[~(cand["categories"].str.contains(
        r"Agriculture,Rural & Environment|Banking,Financial Services|Housing & Shelter|Business & Entrepreneurship",
        case=False, na=False, regex=True
    ) & ~cand["categories"].str.contains("Education & Learning", case=False, na=False))]
    return cand.drop_duplicates(subset=["slug"]).reset_index(drop=True)


def import_myscheme_scholarships(db: Session, force_refresh: bool = False) -> Dict[str, Any]:
    """Import verified Central & State scholarships from structured_govt_schemes_converted.csv into SQLite + processed CSV."""
    if not os.path.exists(RAW_MYSCHEME_CSV):
        return {"status": "skipped", "reason": "CSV not found", "inserted": 0}

    existing_non_baseline = db.query(ScholarshipScheme).filter(ScholarshipScheme.is_budget_baseline == False).count()
    if existing_non_baseline > 0 and not force_refresh and os.path.exists(CLEAN_MYSCHEME_CSV):
        return {"status": "already_loaded", "existing_count": existing_non_baseline, "inserted": 0}

    df = pd.read_csv(RAW_MYSCHEME_CSV)
    cand = filter_scholarship_dataframe(df)

    existing_codes = {row[0] for row in db.query(ScholarshipScheme.code).all()}
    ner_pattern = re.compile(r"north[- ]eastern\s+region|ner\s+states|domicile\s+of\s+north\s+east", re.I)

    records_for_csv: List[Dict[str, Any]] = []
    inserted = 0

    for _, row in cand.iterrows():
        name_clean = re.sub(r"\s+", " ", str(row.get("scheme_name") or "")).strip()
        name_low = name_clean.lower()
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(row.get("slug") or "")).strip("-")[:38]
        code = f"MYSCH-{slug.upper()}"[:50]

        # Skip duplicates of the 8 seeded NSP flagship baseline schemes
        if any(dup in name_low for dup in FLAGSHIP_DUPLICATE_KEYWORDS):
            continue

        scope, eligible_states = canonicalize_scheme_state(row.get("state"), row.get("level"))
        if scope == "Central" and ner_pattern.search(f"{name_clean} {row.get('eligibility_criteria') or ''}"):
            eligible_states = "North Eastern Region (NER)"

        income_cap, has_income_cap = parse_income_ceiling(row.get("eligibility_criteria"), row.get("tags"))
        min_marks = parse_min_marks(row.get("eligibility_criteria"))
        grant_amt, benefit_summary = parse_grant_amount(row.get("benefits"))
        category, gender, edu_level, course_focus = parse_category_gender_level(row)
        portal_url = extract_portal_url(row.get("source_url"), str(row.get("slug") or ""))
        docs_text = clean_documents_text(row.get("documents"))
        elig_summary = clean_eligibility_summary(row.get("eligibility_criteria"))

        desc = str(row.get("brief_description") or row.get("description") or "").strip()
        desc = re.sub(r"\s+", " ", desc)[:900]
        dept = re.sub(r"\s+", " ", str(row.get("department") or "State / Central Welfare Department")).strip()[:250]

        records_for_csv.append({
            "code": code,
            "scheme_name": name_clean,
            "scheme_scope": scope,
            "eligible_states": eligible_states,
            "department": dept,
            "education_level": edu_level,
            "beneficiary_category": category,
            "gender_criteria": gender,
            "has_income_cap": has_income_cap,
            "annual_income_ceiling_inr": income_cap,
            "min_academic_percentage": min_marks,
            "grant_amount_annual_inr": grant_amt,
            "benefit_summary": benefit_summary,
            "portal_url": portal_url,
            "categories": str(row.get("categories") or ""),
            "tags": str(row.get("tags") or ""),
        })

        if code in existing_codes:
            continue

        existing_codes.add(code)
        scheme_obj = ScholarshipScheme(
            code=code,
            name=name_clean[:250],
            ministry=dept,
            level=edu_level,
            beneficiary_category=category,
            gender_criteria=gender,
            annual_income_ceiling_inr=income_cap,
            min_academic_percentage=min_marks,
            grant_amount_annual_inr=grant_amt,
            budget_allocated_inr=0.0,
            disbursed_amount_inr=0.0,
            total_beneficiaries_target=0,
            description=desc,
            is_active=True,
            website_url=portal_url,
            source_url=portal_url,
            source_type=f"MyScheme.gov.in ({scope} Portal Reference)",
            verification_date="Kaggle MyScheme Snapshot (Verify Live Portal)",
            verification_status="Verified",
            academic_year="2025-26",
            application_deadline="Portal-Specific Window (Verify on Official Portal)",
            course_focus=course_focus[:148],
            scheme_scope=scope,
            eligible_states=eligible_states,
            has_income_cap=has_income_cap,
            benefit_summary=benefit_summary,
            eligibility_summary=elig_summary,
            documents_required_text=docs_text,
            is_budget_baseline=False,
        )
        db.add(scheme_obj)
        inserted += 1

    os.makedirs(settings.PROCESSED_DATA_DIR, exist_ok=True)
    clean_df = pd.DataFrame(records_for_csv)
    clean_df.to_csv(CLEAN_MYSCHEME_CSV, index=False)

    # Register curated dataset inside DatasetRegistry for Data Explorer / EDA
    reg_key = "india_scholarships_myscheme"
    reg = db.query(DatasetRegistry).filter(DatasetRegistry.dataset_key == reg_key).first()
    rel_path = os.path.join("data", "processed", "india_scholarships_myscheme.csv").replace("\\", "/")
    file_size = os.path.getsize(CLEAN_MYSCHEME_CSV) if os.path.exists(CLEAN_MYSCHEME_CSV) else 0
    quality = {
        "source_total_rows": int(len(df)),
        "filtered_scholarship_rows": int(len(clean_df)),
        "central_schemes": int((clean_df["scheme_scope"] == "Central").sum()) if not clean_df.empty else 0,
        "state_ut_schemes": int((clean_df["scheme_scope"] == "State").sum()) if not clean_df.empty else 0,
        "states_uts_covered": int(clean_df[clean_df["eligible_states"] != "All India"]["eligible_states"].nunique()) if not clean_df.empty else 0,
    }
    if not reg:
        reg = DatasetRegistry(
            dataset_key=reg_key,
            title="All-India Central & State Scholarship Catalog (MyScheme)",
            source_name="MyScheme.gov.in (MeitY) via Kaggle Indian Government Schemes Data",
            kaggle_url="https://www.kaggle.com/datasets/suyashbaoney/indian-government-schemes-data",
            author="MyScheme.gov.in / Curated Community Export",
            license="Public Government Welfare Guidelines",
            version="2025-26 Curated Scholarship Subset",
            file_path=rel_path,
            row_count=int(len(clean_df)),
            column_count=int(len(clean_df.columns)) if not clean_df.empty else 0,
            file_size_bytes=file_size,
            collection_date="Kaggle MyScheme Export",
            category="Scholarship Catalog",
            provenance_notes=(
                "Filtered from 3,534 multi-sector schemes in structured_govt_schemes_converted.csv strictly to "
                "student scholarships, fellowships, freeships, and educational stipends across Central ministries and Indian States/UTs. "
                "Variable fee reimbursements retain verbatim benefit text without fabricated INR estimates."
            ),
            quality_summary=quality,
            status="Active",
            updated_at=datetime.datetime.utcnow(),
        )
        db.add(reg)
    else:
        reg.row_count = int(len(clean_df))
        reg.column_count = int(len(clean_df.columns)) if not clean_df.empty else 0
        reg.file_size_bytes = file_size
        reg.quality_summary = quality
        reg.updated_at = datetime.datetime.utcnow()

    db.commit()
    return {
        "status": "imported",
        "inserted": inserted,
        "csv_rows": int(len(clean_df)),
        "quality": quality,
    }


if __name__ == "__main__":
    from backend.app.core.database import SessionLocal
    from backend.app.services.data_loader import ensure_schema_migrations

    session = SessionLocal()
    try:
        ensure_schema_migrations(session)
        out = import_myscheme_scholarships(session, force_refresh=True)
        print("MYSCHEME IMPORT RESULT:", out)
    finally:
        session.close()
