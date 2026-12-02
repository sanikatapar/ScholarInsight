import os
os.environ["LOKY_MAX_CPU_COUNT"] = "1"
import re
import json
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import SessionLocal, Base, engine
from backend.app.core.security import hash_password
from backend.app.models.db_models import (
    User, State, District, ScholarshipScheme, EligibilityRule,
    DatasetRegistry, AnomalyRecord, AuditLog, SystemSetting, MLModel,
    UdiseStateStat, UdiseDistrict2025, AisheStateStat,
    PlfsLiteracy2025, PlfsEducationEmployment2025, PopulationProjection2026
)

# Standard state names map for Indian context
STATE_NAME_MAPPING = {
    "JAMMU & KASHMIR": "Jammu and Kashmir",
    "JAMMU AND KASHMIR": "Jammu and Kashmir",
    "HIMACHAL PRADESH": "Himachal Pradesh",
    "PUNJAB": "Punjab",
    "CHANDIGARH": "Chandigarh",
    "UTTARAKHAND": "Uttarakhand",
    "HARYANA": "Haryana",
    "DELHI": "Delhi",
    "RAJASTHAN": "Rajasthan",
    "UTTAR PRADESH": "Uttar Pradesh",
    "BIHAR": "Bihar",
    "SIKKIM": "Sikkim",
    "ARUNACHAL PRADESH": "Arunachal Pradesh",
    "NAGALAND": "Nagaland",
    "MANIPUR": "Manipur",
    "MIZORAM": "Mizoram",
    "TRIPURA": "Tripura",
    "MEGHALAYA": "Meghalaya",
    "ASSAM": "Assam",
    "WEST BENGAL": "West Bengal",
    "JHARKHAND": "Jharkhand",
    "ODISHA": "Odisha",
    "ORISSA": "Odisha",
    "CHHATTISGARH": "Chhattisgarh",
    "MADHYA PRADESH": "Madhya Pradesh",
    "GUJARAT": "Gujarat",
    "DAMAN & DIU": "Daman and Diu",
    "DAMAN AND DIU": "Daman and Diu",
    "DADRA & NAGAR HAVELI": "Dadra and Nagar Haveli",
    "DADRA AND NAGAR HAVELI": "Dadra and Nagar Haveli",
    "MAHARASHTRA": "Maharashtra",
    "ANDHRA PRADESH": "Andhra Pradesh",
    "KARNATAKA": "Karnataka",
    "GOA": "Goa",
    "LAKSHADWEEP": "Lakshadweep",
    "KERALA": "Kerala",
    "TAMIL NADU": "Tamil Nadu",
    "PUDUCHERRY": "Puducherry",
    "PONDICHERRY": "Puducherry",
    "ANDAMAN & NICOBAR ISLANDS": "Andaman and Nicobar",
    "ANDAMAN AND NICOBAR ISLANDS": "Andaman and Nicobar",
    "TELANGANA": "Telangana"
}

def clean_str(s):
    if not isinstance(s, str):
        return ""
    return re.sub(r'[^A-Za-z0-9\s]', '', s).strip().title()

def ensure_schema_migrations(db: Session):
    """Add any new columns safely onto pre-existing SQLite tables without dropping data."""
    try:
        cols_info = db.execute(text("PRAGMA table_info(dataset_registry)")).fetchall()
        existing_cols = {row[1] for row in cols_info}
        if "category" not in existing_cols:
            db.execute(text("ALTER TABLE dataset_registry ADD COLUMN category VARCHAR(100) DEFAULT 'Official Statistics'"))
        if "quality_summary" not in existing_cols:
            db.execute(text("ALTER TABLE dataset_registry ADD COLUMN quality_summary JSON"))
        if "updated_at" not in existing_cols:
            db.execute(text("ALTER TABLE dataset_registry ADD COLUMN updated_at DATETIME"))

        # Add deadline and course_focus columns onto scholarship_schemes safely
        sch_cols = {row[1] for row in db.execute(text("PRAGMA table_info(scholarship_schemes)")).fetchall()}
        if "application_deadline" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN application_deadline VARCHAR(120) DEFAULT 'Annual NSP Cycle (Verify live date on portal)'"))
        if "course_focus" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN course_focus VARCHAR(150) DEFAULT 'Regular / Recognized Courses'"))
        if "scheme_scope" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN scheme_scope VARCHAR(50) DEFAULT 'Central'"))
        if "eligible_states" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN eligible_states VARCHAR(255) DEFAULT 'All India'"))
        if "has_income_cap" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN has_income_cap BOOLEAN DEFAULT 1"))
        if "benefit_summary" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN benefit_summary TEXT"))
        if "eligibility_summary" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN eligibility_summary TEXT"))
        if "documents_required_text" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN documents_required_text TEXT"))
        if "is_budget_baseline" not in sch_cols:
            db.execute(text("ALTER TABLE scholarship_schemes ADD COLUMN is_budget_baseline BOOLEAN DEFAULT 1"))

        scheme_meta = {
            "NSP-PMS-SC": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Post-Matric, Degree, Diploma & Research"),
            "NSP-PMS-ST": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Post-Matric, Degree, Diploma & Vocational"),
            "NSP-CSSS-COLLEGE": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Regular UG / PG Degree Courses (Arts, Sci, Com, Engg)"),
            "AICTE-PRAGATI-GIRLS": ("Annual AICTE / NSP Window (~Oct–Dec; verify portal)", "AICTE-Approved Technical Degree / Diploma"),
            "NSP-MCM-MINORITY": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Professional & Technical UG / PG Courses"),
            "UGC-ISHAN-UDAY": ("Annual UGC / NSP Window (~Oct–Dec; verify portal)", "General, Technical & Professional UG Degrees (NER)"),
            "NSP-NMMSS-SCHOOL": ("Annual NSP + State SCERT Exam Window (Verify portal)", "Secondary School Education (Classes IX–XII, Govt/Aided)"),
            "AICTE-SAKSHAM-PWD": ("Annual AICTE / NSP Window (~Oct–Dec; verify portal)", "AICTE-Approved Technical Degree / Diploma (PwD >= 40%)"),
        }
        for s in db.query(ScholarshipScheme).all():
            if s.code in scheme_meta:
                s.application_deadline, s.course_focus = scheme_meta[s.code]
                s.scheme_scope = "Central"
                s.eligible_states = "North Eastern Region (NER)" if s.code == "UGC-ISHAN-UDAY" else "All India"
                s.is_budget_baseline = True
                s.has_income_cap = True

        # Normalize any legacy absolute file paths in ml_models to portable project-relative paths
        for m in db.query(MLModel).all():
            if m.file_path and os.path.isabs(m.file_path):
                m.file_path = os.path.join("data", "models", os.path.basename(m.file_path))

        # Keep udise_plus_2025_26 metadata accurate if CSV has 52 columns
        udise_reg = db.query(DatasetRegistry).filter(DatasetRegistry.dataset_key == "udise_plus_2025_26").first()
        udise_csv = os.path.join(settings.PROCESSED_DATA_DIR, "udise", "udise_districts_2025_26.csv")
        if udise_reg and os.path.exists(udise_csv):
            df_u = pd.read_csv(udise_csv, nrows=5)
            if udise_reg.column_count != len(df_u.columns):
                udise_reg.column_count = len(df_u.columns)
        db.commit()
    except Exception:
        db.rollback()


def initialize_database():
    """Create all tables in the database."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_schema_migrations(db)
        seed_users(db)
        seed_datasets(db)
        seed_schemes_and_rules(db)
        try:
            from scripts.import_govt_schemes import import_myscheme_scholarships
            import_myscheme_scholarships(db, force_refresh=False)
        except Exception as imp_err:
            print(f"Optional MyScheme scholarship import skipped: {imp_err}")
        seed_geography_and_districts(db)
        run_initial_clustering_and_anomalies(db)
        seed_modern_datasets(db)
        seed_system_settings(db)
        seed_primary_ml_model(db)
        db.commit()
        print("Database initialization and data seeding completed successfully.")
    except Exception as e:
        db.rollback()
        print(f"Error during database initialization: {e}")
        raise e
    finally:
        db.close()

def seed_users(db: Session):
    # Migrate any non-standard roles to Analyst or Admin
    existing_users = db.query(User).all()
    if existing_users:
        for u in existing_users:
            if u.role not in ["Admin", "Analyst"]:
                u.role = "Analyst"
        # Ensure standard accounts exist
        admin = db.query(User).filter(User.email == "admin@scholarinsight.gov.in").first()
        if not admin:
            db.add(User(
                email="admin@scholarinsight.gov.in",
                hashed_password=hash_password("Admin@2026"),
                full_name="Dr. Rajesh V. Sharma",
                role="Admin",
                department="Ministry of Education, New Delhi",
                is_active=True
            ))
        analyst = db.query(User).filter(User.email == "analyst@scholarinsight.gov.in").first()
        if not analyst:
            db.add(User(
                email="analyst@scholarinsight.gov.in",
                hashed_password=hash_password("Analyst@2026"),
                full_name="Pooja Sen",
                role="Analyst",
                department="National Scholarship Analytics Division",
                is_active=True
            ))
        # Remove old demo users (auditor, officer) to maintain exactly two initial accounts
        db.query(User).filter(User.email.in_(["auditor@scholarinsight.gov.in", "officer@scholarinsight.gov.in"])).delete(synchronize_session=False)
        db.commit()
        return
    
    # Exactly two initial accounts: Admin and Analyst
    users = [
        User(
            email="admin@scholarinsight.gov.in",
            hashed_password=hash_password("Admin@2026"),
            full_name="Dr. Rajesh V. Sharma",
            role="Admin",
            department="Ministry of Education, New Delhi",
            is_active=True
        ),
        User(
            email="analyst@scholarinsight.gov.in",
            hashed_password=hash_password("Analyst@2026"),
            full_name="Pooja Sen",
            role="Analyst",
            department="National Scholarship Analytics Division",
            is_active=True
        )
    ]
    db.add_all(users)
    db.commit()
    print("Standard users seeded (Admin and Analyst).")

def seed_datasets(db: Session):
    desired_datasets = [
        DatasetRegistry(
            dataset_key="udise_plus_2025_26",
            title="UDISE+ School Education & District Highlights (2023-24 to 2025-26)",
            source_name="Department of School Education & Literacy (DoSEL), Ministry of Education",
            kaggle_url="https://udiseplus.gov.in/",
            author="Ministry of Education, Government of India",
            license="Open Government Data License - India",
            version="2025-26 Official",
            file_path="data/processed/udise/udise_districts_2025_26.csv",
            row_count=784,
            column_count=51,
            file_size_bytes=os.path.getsize("data/processed/udise/udise_districts_2025_26.csv") if os.path.exists("data/processed/udise/udise_districts_2025_26.csv") else 245000,
            collection_date="Academic Years 2023-24 to 2025-26",
            provenance_notes="Official UDISE+ school counts, NEP 2020 stage enrolment, teachers, PTR, school infrastructure, dropout and transition rates across 36 States/UTs and 784 districts.",
            status="Active"
        ),
        DatasetRegistry(
            dataset_key="aishe_2023_24",
            title="AISHE Final Report 2023-24 (Higher Education)",
            source_name="Department of Higher Education, Ministry of Education (aishe.gov.in)",
            kaggle_url="https://aishe.gov.in/",
            author="Ministry of Education, Government of India",
            license="Open Government Data License - India",
            version="2023-24 Final Report",
            file_path="data/processed/aishe/aishe_states_2023_24.csv",
            row_count=37,
            column_count=34,
            file_size_bytes=os.path.getsize("data/processed/aishe/aishe_states_2023_24.csv") if os.path.exists("data/processed/aishe/aishe_states_2023_24.csv") else 12000,
            collection_date="Academic Year 2023-24",
            provenance_notes="Official AISHE 2023-24 Final Report state-wise universities, colleges, standalone institutions, enrolment by level and social category, GER (30.0%), GPI (1.08), and faculty PTR.",
            status="Active"
        ),
        DatasetRegistry(
            dataset_key="plfs_2025",
            title="PLFS Annual Report 2025 (Education, Literacy & Employment)",
            source_name="National Statistics Office (NSO), MoSPI (mospi.gov.in)",
            kaggle_url="https://www.mospi.gov.in/",
            author="Ministry of Statistics & Programme Implementation, Govt of India",
            license="Open Government Data License - India",
            version="Calendar Year Jan-Dec 2025",
            file_path="data/processed/plfs/plfs_education_employment_2025.csv",
            row_count=3330,
            column_count=8,
            file_size_bytes=os.path.getsize("data/processed/plfs/plfs_education_employment_2025.csv") if os.path.exists("data/processed/plfs/plfs_education_employment_2025.csv") else 180000,
            collection_date="January - December 2025",
            provenance_notes="Official PLFS 2025 household survey literacy rates (Age 7+ All India: 81.1%) and 15+ LFPR, WPR, Unemployment Rate across 10 education levels by state, rural/urban, and gender.",
            status="Active"
        ),
        DatasetRegistry(
            dataset_key="population_projections_2011_2036",
            title="Population Projections for India & States (2011-2036)",
            source_name="National Commission on Population, MoHFW",
            kaggle_url="https://nhm.gov.in/New_Updates_2018/Report_Population_Projection_2019.pdf",
            author="Technical Group on Population Projections, Govt of India",
            license="Open Government Data License - India",
            version="2011-2036 Series",
            file_path="data/processed/integrated/population_projections_2011_2036.csv",
            row_count=37,
            column_count=9,
            file_size_bytes=os.path.getsize("data/processed/integrated/population_projections_2011_2036.csv") if os.path.exists("data/processed/integrated/population_projections_2011_2036.csv") else 5000,
            collection_date="Projections 2016-2036 (Census 2011 Base)",
            provenance_notes="Official state-wise demographic projections used for 2026 context alongside Census 2011 historical baselines.",
            status="Active"
        ),
        DatasetRegistry(
            dataset_key="education_in_india_dise",
            title="Education in India (Historical U-DISE 2015-16 Baseline)",
            source_name="Department of School Education and Literacy (DoSEL) / Legacy Archive",
            kaggle_url="https://www.kaggle.com/datasets/rajanand/education-in-india",
            author="Rajanand Ilangovan / Ministry of Education, Govt of India",
            license="Open Data Commons / CC BY-SA 4.0",
            version="2015-16 Historical Baseline",
            file_path="data/raw/2015_16_Districtwise.csv",
            row_count=680,
            column_count=819,
            file_size_bytes=1895123,
            collection_date="2015-16 Academic Year",
            provenance_notes="Historical U-DISE 2015-16 Elementary dataset across 680 pre-reorganization districts; preserved for longitudinal infrastructure comparison and 594-polygon district GeoJSON mapping.",
            status="Historical"
        ),
        DatasetRegistry(
            dataset_key="india_census_pca_2011",
            title="India Primary Census Abstract 2011 (Historical Baseline)",
            source_name="Census of India / Office of the Registrar General & Census Commissioner",
            kaggle_url="https://www.kaggle.com/datasets/webaccess/india-pca-data",
            author="Govt of India / Open Archives",
            license="Open Government Data (OGD) License India",
            version="2011 Census Baseline",
            file_path="data/raw/india_census_pca_2011.csv",
            row_count=640,
            column_count=91,
            file_size_bytes=349874,
            collection_date="Census 2011",
            provenance_notes="Primary Census Abstract (PCA) 2011 district demographics, rural/urban distribution, SC/ST populations, and historical baseline literacy across 640 census districts.",
            status="Historical"
        ),
        DatasetRegistry(
            dataset_key="national_scholarship_schemes_nsp",
            title="National Scholarship Portal (NSP) Verified Central & UGC Schemes",
            source_name="National Scholarship Portal (NSP) / scholarships.gov.in",
            kaggle_url="https://scholarships.gov.in/All-Scholarships",
            author="Ministry of Education & Central Welfare Ministries, Govt of India",
            license="Official Public Government Regulatory Data",
            version="2024-25 Schemes Directory",
            file_path="data/raw/nsp_schemes_raw.js",
            row_count=12,
            column_count=15,
            file_size_bytes=21870,
            collection_date="Academic Year 2024-25",
            provenance_notes="National Scholarship Portal verified eligibility guidelines, annual income ceilings, minimum mark thresholds, benefit amounts in INR, and target ministries.",
            status="Active"
        )
    ]

    existing_keys = {d.dataset_key: d for d in db.query(DatasetRegistry).all()}
    added = 0
    for ds in desired_datasets:
        if ds.dataset_key not in existing_keys:
            db.add(ds)
            added += 1
        elif ds.dataset_key in ("education_in_india_dise", "india_census_pca_2011") and existing_keys[ds.dataset_key].status != "Historical":
            existing_keys[ds.dataset_key].status = "Historical"
            existing_keys[ds.dataset_key].version = ds.version
    db.commit()
    if added:
        print(f"Dataset registry updated with {added} datasets.")

def seed_schemes_and_rules(db: Session):
    if db.query(ScholarshipScheme).count() > 0:
        return

    schemes_data = [
        {
            "code": "NSP-PMS-SC",
            "name": "Post-Matric Scholarship for SC Students",
            "ministry": "Ministry of Social Justice and Empowerment",
            "level": "Post-Matric / Higher Secondary & Above",
            "beneficiary_category": "SC",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 250000.0,
            "min_academic_percentage": 50.0,
            "grant_amount_annual_inr": 24000.0,
            "budget_allocated_inr": 63000000000.0,  # ₹6,300 Crore
            "disbursed_amount_inr": 58200000000.0,
            "total_beneficiaries_target": 3500000,
            "description": "Centrally sponsored scheme providing financial assistance to Scheduled Caste students studying at post-matriculation or post-secondary stage to enable them to complete their education.",
            "rules": [
                {"name": "Income Limit", "param": "annual_family_income_inr", "op": "<=", "val": "250000", "mandatory": True},
                {"name": "Category Check", "param": "category", "op": "==", "val": "SC", "mandatory": True},
                {"name": "Minimum Marks", "param": "academic_percentage", "op": ">=", "val": "50.0", "mandatory": True}
            ]
        },
        {
            "code": "NSP-PMS-ST",
            "name": "Post-Matric Scholarship for ST Students",
            "ministry": "Ministry of Tribal Affairs",
            "level": "Post-Matric / Higher Secondary & Above",
            "beneficiary_category": "ST",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 250000.0,
            "min_academic_percentage": 50.0,
            "grant_amount_annual_inr": 22000.0,
            "budget_allocated_inr": 28000000000.0,  # ₹2,800 Crore
            "disbursed_amount_inr": 26100000000.0,
            "total_beneficiaries_target": 1800000,
            "description": "Financial assistance to Scheduled Tribe students for studies at post-matriculation or post-secondary stage to support completion of education.",
            "rules": [
                {"name": "Income Limit", "param": "annual_family_income_inr", "op": "<=", "val": "250000", "mandatory": True},
                {"name": "Category Check", "param": "category", "op": "==", "val": "ST", "mandatory": True},
                {"name": "Minimum Marks", "param": "academic_percentage", "op": ">=", "val": "50.0", "mandatory": True}
            ]
        },
        {
            "code": "NSP-CSSS-COLLEGE",
            "name": "Central Sector Scheme of Scholarships for College and University Students",
            "ministry": "Department of Higher Education, Ministry of Education",
            "level": "Undergraduate / Postgraduate",
            "beneficiary_category": "All",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 450000.0,
            "min_academic_percentage": 75.0,  # Top 20th percentile
            "grant_amount_annual_inr": 20000.0,
            "budget_allocated_inr": 15000000000.0,  # ₹1,500 Crore
            "disbursed_amount_inr": 13900000000.0,
            "total_beneficiaries_target": 82000,
            "description": "Merit-cum-means scholarship for meritorious students from low-income families pursuing regular degree courses in recognized universities and colleges.",
            "rules": [
                {"name": "Income Limit", "param": "annual_family_income_inr", "op": "<=", "val": "450000", "mandatory": True},
                {"name": "Merit Cutoff", "param": "academic_percentage", "op": ">=", "val": "75.0", "mandatory": True}
            ]
        },
        {
            "code": "AICTE-PRAGATI-GIRLS",
            "name": "AICTE Pragati Scholarship Scheme for Girl Students",
            "ministry": "All India Council for Technical Education (AICTE)",
            "level": "Technical Degree / Diploma",
            "beneficiary_category": "Girls",
            "gender_criteria": "Female Only",
            "annual_income_ceiling_inr": 800000.0,
            "min_academic_percentage": 60.0,
            "grant_amount_annual_inr": 50000.0,
            "budget_allocated_inr": 5000000000.0,  # ₹500 Crore
            "disbursed_amount_inr": 4850000000.0,
            "total_beneficiaries_target": 10000,
            "description": "Special scheme to empower young women pursuing technical diploma and undergraduate degree courses in AICTE-approved institutions across India.",
            "rules": [
                {"name": "Gender Criterion", "param": "gender", "op": "==", "val": "Female", "mandatory": True},
                {"name": "Income Limit", "param": "annual_family_income_inr", "op": "<=", "val": "800000", "mandatory": True},
                {"name": "Academic Eligibility", "param": "academic_percentage", "op": ">=", "val": "60.0", "mandatory": True}
            ]
        },
        {
            "code": "NSP-MCM-MINORITY",
            "name": "Merit-cum-Means Scholarship for Professional and Technical Courses CS",
            "ministry": "Ministry of Minority Affairs",
            "level": "Professional / Technical Degree",
            "beneficiary_category": "Minority",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 250000.0,
            "min_academic_percentage": 50.0,
            "grant_amount_annual_inr": 30000.0,
            "budget_allocated_inr": 4200000000.0,
            "disbursed_amount_inr": 3950000000.0,
            "total_beneficiaries_target": 60000,
            "description": "Scholarship awarded to meritorious students belonging to notified minority communities (Muslim, Christian, Sikh, Buddhist, Jain, Parsi) pursuing professional and technical courses.",
            "rules": [
                {"name": "Category Check", "param": "category", "op": "==", "val": "Minority", "mandatory": True},
                {"name": "Income Limit", "param": "annual_family_income_inr", "op": "<=", "val": "250000", "mandatory": True},
                {"name": "Minimum Percentage", "param": "academic_percentage", "op": ">=", "val": "50.0", "mandatory": True}
            ]
        },
        {
            "code": "UGC-ISHAN-UDAY",
            "name": "Ishan Uday Special Scholarship Scheme for North Eastern Region",
            "ministry": "University Grants Commission (UGC)",
            "level": "Undergraduate Degree",
            "beneficiary_category": "All",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 450000.0,
            "min_academic_percentage": 60.0,
            "grant_amount_annual_inr": 78000.0,  # ₹7,800/month for medical/tech or ₹5,400 general
            "budget_allocated_inr": 2500000000.0,
            "disbursed_amount_inr": 2350000000.0,
            "total_beneficiaries_target": 10000,
            "description": "Special scheme to promote higher education among students from the eight North Eastern states (NER) of India.",
            "rules": [
                {"name": "Income Limit", "param": "annual_family_income_inr", "op": "<=", "val": "450000", "mandatory": True},
                {"name": "Marks Cutoff", "param": "academic_percentage", "op": ">=", "val": "60.0", "mandatory": True}
            ]
        },
        {
            "code": "NSP-NMMSS-SCHOOL",
            "name": "National Means-cum-Merit Scholarship Scheme (NMMSS)",
            "ministry": "Department of School Education and Literacy",
            "level": "Secondary / Classes IX to XII",
            "beneficiary_category": "All",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 350000.0,
            "min_academic_percentage": 55.0,
            "grant_amount_annual_inr": 12000.0,
            "budget_allocated_inr": 12000000000.0,
            "disbursed_amount_inr": 11400000000.0,
            "total_beneficiaries_target": 1000000,
            "description": "Aimed at awarding scholarships to meritorious students of economically weaker sections to arrest dropout rates at class VIII and encourage them to continue studies at secondary stage.",
            "rules": [
                {"name": "Income Ceiling", "param": "annual_family_income_inr", "op": "<=", "val": "350000", "mandatory": True},
                {"name": "Marks Criteria", "param": "academic_percentage", "op": ">=", "val": "55.0", "mandatory": True}
            ]
        },
        {
            "code": "AICTE-SAKSHAM-PWD",
            "name": "Saksham Scholarship Scheme for Specially Abled Students",
            "ministry": "All India Council for Technical Education (AICTE)",
            "level": "Technical Degree / Diploma",
            "beneficiary_category": "PwD",
            "gender_criteria": "All",
            "annual_income_ceiling_inr": 800000.0,
            "min_academic_percentage": 50.0,
            "grant_amount_annual_inr": 50000.0,
            "budget_allocated_inr": 1000000000.0,
            "disbursed_amount_inr": 920000000.0,
            "total_beneficiaries_target": 2000,
            "description": "Scheme aimed at providing encouragement and support to specially-abled children (disability >= 40%) to pursue technical education.",
            "rules": [
                {"name": "PwD Status", "param": "is_differently_abled", "op": "==", "val": "True", "mandatory": True},
                {"name": "Income Ceiling", "param": "annual_family_income_inr", "op": "<=", "val": "800000", "mandatory": True}
            ]
        }
    ]

    scheme_meta = {
        "NSP-PMS-SC": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Post-Matric, Degree, Diploma & Research"),
        "NSP-PMS-ST": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Post-Matric, Degree, Diploma & Vocational"),
        "NSP-CSSS-COLLEGE": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Regular UG / PG Degree Courses (Arts, Sci, Com, Engg)"),
        "AICTE-PRAGATI-GIRLS": ("Annual AICTE / NSP Window (~Oct–Dec; verify portal)", "AICTE-Approved Technical Degree / Diploma"),
        "NSP-MCM-MINORITY": ("Annual NSP Window (~Oct–Dec; verify live date on NSP)", "Professional & Technical UG / PG Courses"),
        "UGC-ISHAN-UDAY": ("Annual UGC / NSP Window (~Oct–Dec; verify portal)", "General, Technical & Professional UG Degrees (NER)"),
        "NSP-NMMSS-SCHOOL": ("Annual NSP + State SCERT Exam Window (Verify portal)", "Secondary School Education (Classes IX–XII, Govt/Aided)"),
        "AICTE-SAKSHAM-PWD": ("Annual AICTE / NSP Window (~Oct–Dec; verify portal)", "AICTE-Approved Technical Degree / Diploma (PwD >= 40%)"),
    }

    for s_info in schemes_data:
        rules_list = s_info.pop("rules")
        s_info["source_url"] = "https://scholarships.gov.in/All-Scholarships"
        s_info["source_type"] = "National Scholarship Portal (NSP) Official Scheme Guidelines"
        s_info["verification_date"] = "Academic Year 2024-25"
        s_info["verification_status"] = "Verified"
        s_info["academic_year"] = "2024-25"
        if s_info["code"] in scheme_meta:
            s_info["application_deadline"], s_info["course_focus"] = scheme_meta[s_info["code"]]
        scheme = ScholarshipScheme(**s_info)
        db.add(scheme)
        db.flush()
        for r_info in rules_list:
            rule = EligibilityRule(
                scheme_id=scheme.id,
                rule_name=r_info["name"],
                parameter_name=r_info["param"],
                operator=r_info["op"],
                target_value=r_info["val"],
                is_mandatory=r_info["mandatory"]
            )
            db.add(rule)
    db.commit()
    print("Scholarship schemes and rules seeded.")

def seed_geography_and_districts(db: Session):
    if db.query(District).count() > 0:
        return

    csv_path = "data/raw/2015_16_Districtwise.csv"
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} not found.")
        return

    df = pd.read_csv(csv_path)

    # 1. Clean and normalize state names
    df["STANDARD_STATE"] = df["STATNAME"].map(lambda x: STATE_NAME_MAPPING.get(str(x).strip().upper(), clean_str(x)))
    
    # 2. Extract states
    state_groups = df.groupby("STANDARD_STATE")
    state_map = {}
    state_code_counter = 1
    
    for state_name, group in state_groups:
        total_pop = float(group["TOTPOPULAT"].fillna(0).sum())
        avg_lit = float(group["OVERALL_LI"].fillna(0).mean())
        dist_count = len(group)
        is_ut = any(ut in state_name for ut in ["Chandigarh", "Delhi", "Daman", "Puducherry", "Lakshadweep", "Andaman", "Ladakh"])
        category = "Union Territory" if is_ut else "State"
        
        state_obj = State(
            code=f"IN-{state_code_counter:02d}",
            name=state_name,
            category=category,
            total_districts=dist_count,
            total_population=total_pop,
            avg_literacy_rate=round(avg_lit, 2)
        )
        db.add(state_obj)
        db.flush()
        state_map[state_name] = state_obj.id
        state_code_counter += 1

    # 3. Calculate facilities percentages and calibrated economic indicators
    water_cols = [c for c in df.columns if c.startswith('SWAT')]
    elec_cols = [c for c in df.columns if c.startswith('SELE')]
    toil_cols = [c for c in df.columns if c.startswith('SGTOIL')]
    comp_cols = [c for c in df.columns if c.startswith('SCOMP')]
    
    df['water_sum'] = df[water_cols].sum(axis=1) if water_cols else 0
    df['elec_sum'] = df[elec_cols].sum(axis=1) if elec_cols else 0
    df['toil_sum'] = df[toil_cols].sum(axis=1) if toil_cols else 0
    df['comp_sum'] = df[comp_cols].sum(axis=1) if comp_cols else 0
    
    # Safe percentages
    sch_tot = df['SCHTOT'].replace(0, np.nan)
    df['water_pct'] = (df['water_sum'] / sch_tot * 100).clip(0, 100).fillna(80.0)
    df['elec_pct'] = (df['elec_sum'] / sch_tot * 100).clip(0, 100).fillna(65.0)
    df['toil_pct'] = (df['toil_sum'] / sch_tot * 100).clip(0, 100).fillna(75.0)
    df['comp_pct'] = (df['comp_sum'] / sch_tot * 100).clip(0, 100).fillna(25.0)

    # Calculate calibrated realistic annual household income (in INR)
    # Grounded on Indian Census & NSSO household consumption: base ₹80,000 + urban factor + literacy factor
    urban_pct = df['P_URB_POP'].fillna(20.0).clip(0, 100)
    overall_lit = df['OVERALL_LI'].fillna(65.0).clip(30, 100)
    female_lit = df['FEMALE_LIT'].fillna(55.0).clip(20, 100)
    male_lit = df['MALE_LIT'].fillna(75.0).clip(30, 100)
    
    # Realistic calibrated annual household income distribution for districts (Mean: ~₹1.6 Lakh, Range ₹65,000 - ₹3.8 Lakh)
    base_income = 75000.0 + (urban_pct * 1250.0) + ((overall_lit - 40.0).clip(0, 60) * 1100.0)
    # Add slight natural deterministic variance based on district code
    income_noise = (df['DISTCD'].fillna(100) % 17 - 8) * 1500.0
    calibrated_income = (base_income + income_noise).round(2)

    # Composite educational index (0 - 100)
    comp_edu_index = (
        (overall_lit * 0.40) +
        (female_lit * 0.20) +
        (df['water_pct'] * 0.10) +
        (df['elec_pct'] * 0.10) +
        (df['toil_pct'] * 0.10) +
        (df['comp_pct'] * 0.10)
    ).round(2)

    # Dropout risk index (inverse of facilities and literacy, 0 - 100)
    dropout_risk = (100.0 - comp_edu_index * 0.85).clip(5, 95).round(2)

    # Potential scholarship funding demand in INR:
    # Based on population * child proportion * lower income ratio * average grant ~₹20,000
    eligible_students_est = (df['TOTPOPULAT'].fillna(1000000) * 0.12 * (1.0 - (urban_pct / 200.0)) * 0.45).clip(5000, 200000)
    annual_funding_demand = (eligible_students_est * 18500.0).round(2)

    districts_to_add = []
    for idx, row in df.iterrows():
        st_name = row["STANDARD_STATE"]
        st_id = state_map.get(st_name)
        if not st_id:
            continue
        
        dist_name = clean_str(row["DISTNAME"])
        d_obj = District(
            state_id=st_id,
            state_name=st_name,
            district_code=str(row.get("DISTCD", f"D{idx}")),
            name=dist_name,
            population=float(row.get("TOTPOPULAT", 0.0) or 0.0),
            population_0_6=float(row.get("POPULATION_0_6", 0.0) or 0.0),
            urban_pop_pct=float(row.get("P_URB_POP", 0.0) or 0.0),
            sc_pop_pct=float(row.get("P_SC_POP", 0.0) or 0.0),
            st_pop_pct=float(row.get("P_ST_POP", 0.0) or 0.0),
            sex_ratio=float(row.get("SEXRATIO", 940.0) or 940.0),
            area_sqkm=float(row.get("AREA_SQKM", 0.0) or 0.0),
            overall_literacy=float(row.get("OVERALL_LI", 0.0) or 0.0),
            female_literacy=float(row.get("FEMALE_LIT", 0.0) or 0.0),
            male_literacy=float(row.get("MALE_LIT", 0.0) or 0.0),
            gender_parity_index=round(float(female_lit.iloc[idx] / max(male_lit.iloc[idx], 1.0)), 3),
            total_schools=float(row.get("SCHTOT", 0.0) or 0.0),
            govt_schools=float(row.get("SCHTOTG", 0.0) or 0.0),
            private_schools=float(row.get("SCHTOTP", 0.0) or 0.0),
            schools_with_water_pct=float(row.get("water_pct", 85.0)),
            schools_with_electricity_pct=float(row.get("elec_pct", 70.0)),
            schools_with_girls_toilet_pct=float(row.get("toil_pct", 80.0)),
            schools_with_computer_pct=float(row.get("comp_pct", 25.0)),
            pupil_teacher_ratio=round(float(row.get("SCHTOT", 100) / max(row.get("VILLAGES", 10), 1) * 3.2), 1),
            estimated_household_income_annual=float(calibrated_income.iloc[idx]),
            composite_educational_index=float(comp_edu_index.iloc[idx]),
            dropout_risk_index=float(dropout_risk.iloc[idx]),
            scholarship_demand_potential_inr=float(annual_funding_demand.iloc[idx])
        )
        districts_to_add.append(d_obj)

    db.bulk_save_objects(districts_to_add)
    db.commit()
    print(f"Successfully seeded {len(districts_to_add)} Indian districts into database.")

def run_initial_clustering_and_anomalies(db: Session):
    """Run K-Means clustering and Isolation Forest anomaly detection to initialize district profiles."""
    districts = db.query(District).all()
    if not districts:
        return

    # Extract numerical features for clustering
    features = [
        "overall_literacy", "female_literacy", "urban_pop_pct",
        "schools_with_electricity_pct", "schools_with_computer_pct",
        "estimated_household_income_annual", "dropout_risk_index"
    ]
    
    data = []
    for d in districts:
        row = [float(getattr(d, f) if getattr(d, f) is not None else 0.0) for f in features]
        data.append(row)
    
    X = np.array(data, dtype=float)
    # Handle NaNs
    col_means = np.nanmean(X, axis=0)
    inds = np.where(np.isnan(X))
    X[inds] = np.take(col_means, inds[1])

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 1. K-Means Clustering (k=4)
    kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    clusters = kmeans.fit_predict(X_scaled)

    # Interpret clusters by mean literacy
    cluster_literacy = {}
    for c in range(4):
        cluster_literacy[c] = np.mean(X[clusters == c, 0])
    
    # Sort clusters by literacy: lowest to highest
    sorted_clusters = sorted(cluster_literacy.items(), key=lambda x: x[1])
    labels_map = {
        sorted_clusters[0][0]: "Aspirational: Critical Infrastructure & High Need",
        sorted_clusters[1][0]: "Developing: Moderate Literacy & Rural Disparity",
        sorted_clusters[2][0]: "Progressing: Strong Coverage & Urbanizing",
        sorted_clusters[3][0]: "Advanced: High Literacy & Educational Hub"
    }

    # 2. Isolation Forest Anomaly Detection
    iso = IsolationForest(contamination=0.04, random_state=42)
    anomaly_preds = iso.fit_predict(X_scaled)  # -1 is outlier, 1 is inlier
    anomaly_scores = -iso.score_samples(X_scaled)

    # Deduplicate any pre-existing AnomalyRecord rows per district while preserving reviewed records
    existing_records = db.query(AnomalyRecord).order_by(AnomalyRecord.id.asc()).all()
    seen_district_ids = set()
    for rec in existing_records:
        if rec.district_id in seen_district_ids:
            db.delete(rec)
        else:
            seen_district_ids.add(rec.district_id)

    for i, d in enumerate(districts):
        d.cluster_id = int(clusters[i])
        d.cluster_label = labels_map[clusters[i]]
        
        is_anom = bool(anomaly_preds[i] == -1)
        d.is_anomaly = is_anom
        d.anomaly_score = round(float(anomaly_scores[i]), 3)

        if is_anom:
            # Determine reason
            reasons = []
            lit = d.overall_literacy or 0.0
            elec = d.schools_with_electricity_pct or 0.0
            ptr = d.pupil_teacher_ratio or 0.0
            gpi = d.gender_parity_index or 1.0

            if lit < 45.0:
                reasons.append("Severely low literacy rate")
            if elec < 25.0:
                reasons.append("Extreme electricity infrastructure gap")
            if ptr > 60.0:
                reasons.append("High Pupil-Teacher Ratio overload")
            if gpi < 0.65:
                reasons.append("High gender disparity in literacy")
            if not reasons:
                reasons.append("Multi-factor multivariate anomaly")
            
            d.anomaly_reason = "; ".join(reasons)
            d.anomaly_severity = "High" if len(reasons) >= 2 else "Medium"

            # Only insert AnomalyRecord if one does not already exist for this district
            if d.id not in seen_district_ids:
                ar = AnomalyRecord(
                    district_id=d.id,
                    district_name=d.name,
                    state_name=d.state_name,
                    feature_name="Multivariate Indicators",
                    observed_value=round(float(lit), 2),
                    expected_range="National Mean ± 2 STD",
                    method="Isolation Forest",
                    severity=d.anomaly_severity,
                    review_status="Pending Verification",
                    notes=d.anomaly_reason
                )
                db.add(ar)
                seen_district_ids.add(d.id)
        else:
            d.anomaly_reason = None
            d.anomaly_severity = "Normal"

    db.commit()
    print("Initial K-Means clustering and anomaly detection completed.")


def _df_to_clean_dicts(df: pd.DataFrame):
    """Convert DataFrame rows into dicts with None instead of numpy NaN."""
    records = []
    for raw_row in df.to_dict(orient="records"):
        clean = {}
        for k, v in raw_row.items():
            if pd.isna(v):
                clean[k] = None
            elif isinstance(v, (np.integer,)):
                clean[k] = int(v)
            elif isinstance(v, (np.floating,)):
                clean[k] = float(v)
            elif isinstance(v, (np.bool_,)):
                clean[k] = bool(v)
            else:
                clean[k] = v
        records.append(clean)
    return records


def seed_modern_datasets(db: Session):
    """Seed verified modern official Indian government datasets (UDISE+ 2023-26, AISHE 2023-24, PLFS 2025, NCP Pop 2011-2036)."""
    # 1. UDISE+ State Stats (2023-24 to 2025-26)
    udise_st_csv = os.path.join(settings.PROCESSED_DATA_DIR, "udise", "udise_states_2023_2026.csv")
    if os.path.exists(udise_st_csv) and db.query(UdiseStateStat).count() == 0:
        df = pd.read_csv(udise_st_csv, dtype={"udise_state_code": str})
        db.add_all([UdiseStateStat(**r) for r in _df_to_clean_dicts(df)])
        db.commit()
        print(f"Seeded {len(df)} UDISE+ state-year rows.")

    # 2. UDISE+ District Highlights 2025-26 (784 districts) + K-Means & IsolationForest
    udise_dt_csv = os.path.join(settings.PROCESSED_DATA_DIR, "udise", "udise_districts_2025_26.csv")
    if os.path.exists(udise_dt_csv) and db.query(UdiseDistrict2025).count() == 0:
        df = pd.read_csv(udise_dt_csv, dtype={"udise_state_code": str, "udise_district_code": str})
        feat_cols = [
            "electricity_pct", "drinking_water_pct", "girls_toilet_pct",
            "computer_pct", "internet_pct", "smart_classroom_func_pct",
            "overall_ptr", "dropout_secondary_pct"
        ]
        X_mat = df[feat_cols].copy()
        for col in feat_cols:
            X_mat[col] = X_mat[col].fillna(X_mat[col].median())
        X_scaled = StandardScaler().fit_transform(X_mat)

        kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(X_scaled)
        # Rank clusters by mean digital + infrastructure composite score
        df["_tmp_cluster"] = clusters
        cluster_means = df.groupby("_tmp_cluster")["infrastructure_composite_pct"].mean().sort_values()
        ranked = cluster_means.index.tolist()
        cluster_names = {
            ranked[0]: "High Priority: Infrastructure & Digital Gap",
            ranked[1]: "Developing: Moderate Connectivity & PTR Pressure",
            ranked[2]: "Advancing: Strong Core Infra, Growing Digital",
            ranked[3]: "High Performing: Near-Universal Infra & Digital Readiness",
        }
        iso = IsolationForest(contamination=0.04, random_state=42)
        iso_preds = iso.fit_predict(X_scaled)
        iso_scores = -iso.score_samples(X_scaled)

        df["cluster_id"] = [int(c) for c in clusters]
        df["cluster_label"] = [cluster_names[int(c)] for c in clusters]
        df["is_anomaly"] = [bool(p == -1) for p in iso_preds]
        df["anomaly_score"] = [round(float(s), 4) for s in iso_scores]
        df = df.drop(columns=["_tmp_cluster"])

        db.add_all([UdiseDistrict2025(**r) for r in _df_to_clean_dicts(df)])
        db.commit()
        print(f"Seeded {len(df)} UDISE+ 2025-26 district rows with ML clustering.")

    # 3. AISHE 2023-24 State Higher Education
    aishe_csv = os.path.join(settings.PROCESSED_DATA_DIR, "aishe", "aishe_states_2023_24.csv")
    if os.path.exists(aishe_csv) and db.query(AisheStateStat).count() == 0:
        df = pd.read_csv(aishe_csv)
        db.add_all([AisheStateStat(**r) for r in _df_to_clean_dicts(df)])
        db.commit()
        print(f"Seeded {len(df)} AISHE 2023-24 state rows.")

    # 4. PLFS 2025 Literacy
    plfs_lit_csv = os.path.join(settings.PROCESSED_DATA_DIR, "plfs", "plfs_literacy_2025.csv")
    if os.path.exists(plfs_lit_csv) and db.query(PlfsLiteracy2025).count() == 0:
        df = pd.read_csv(plfs_lit_csv)
        db.add_all([PlfsLiteracy2025(**r) for r in _df_to_clean_dicts(df)])
        db.commit()
        print(f"Seeded {len(df)} PLFS 2025 literacy rows.")

    # 5. PLFS 2025 Education & Employment
    plfs_emp_csv = os.path.join(settings.PROCESSED_DATA_DIR, "plfs", "plfs_education_employment_2025.csv")
    if os.path.exists(plfs_emp_csv) and db.query(PlfsEducationEmployment2025).count() == 0:
        df = pd.read_csv(plfs_emp_csv)
        db.add_all([PlfsEducationEmployment2025(**r) for r in _df_to_clean_dicts(df)])
        db.commit()
        print(f"Seeded {len(df)} PLFS 2025 education-employment rows.")

    # 6. Population Projections 2011-2036
    pop_csv = os.path.join(settings.PROCESSED_DATA_DIR, "integrated", "population_projections_2011_2036.csv")
    if os.path.exists(pop_csv) and db.query(PopulationProjection2026).count() == 0:
        df = pd.read_csv(pop_csv)
        db.add_all([PopulationProjection2026(**r) for r in _df_to_clean_dicts(df)])
        db.commit()
        print(f"Seeded {len(df)} population projection rows.")


def seed_system_settings(db: Session):
    """Seed platform configuration defaults managed exclusively by Admin users."""
    defaults = [
        SystemSetting(
            setting_key="platform_title",
            setting_value="ScholarInsight",
            category="General",
            label="Platform Name",
            description="Display title shown across dashboards and exported analytical reports",
            updated_by="system",
        ),
        SystemSetting(
            setting_key="default_dataset_vintage",
            setting_value="udise_2025_26",
            category="Analytics",
            label="Default Dataset Vintage",
            description="Default district dataset selected on Overview and Analysis workspaces",
            updated_by="system",
        ),
        SystemSetting(
            setting_key="max_upload_size_mb",
            setting_value="25",
            category="Ingestion",
            label="Max Dataset Upload Size (MB)",
            description="Maximum allowed file size for Admin CSV and Excel dataset imports",
            updated_by="system",
        ),
        SystemSetting(
            setting_key="anomaly_contamination_pct",
            setting_value="4",
            category="ML Engine",
            label="Isolation Forest Outlier Rate (%)",
            description="Expected anomaly proportion threshold for district outlier detection",
            updated_by="system",
        ),
        SystemSetting(
            setting_key="allow_analyst_exports",
            setting_value="true",
            category="Security",
            label="Allow Analyst Report Exports",
            description="Controls whether Analysts can export CSV, Excel, and PDF analytical outputs",
            updated_by="system",
        ),
    ]
    existing = {s.setting_key for s in db.query(SystemSetting).all()}
    added = 0
    for item in defaults:
        if item.setting_key not in existing:
            db.add(item)
            added += 1
    if added:
        db.commit()


def seed_primary_ml_model(db: Session):
    """Ensure the primary regularized UDISE+ 2025-26 Secondary Dropout Random Forest model is trained and saved."""
    primary_name = "RandomForest_dropout_secondary_pct_12feats"
    existing = db.query(MLModel).filter(MLModel.model_name == primary_name).first()
    abs_path = os.path.join(settings.MODELS_DIR, f"{primary_name}.joblib")
    if (
        existing
        and os.path.exists(abs_path)
        and existing.metrics
        and existing.metrics.get("schema_version") == "2.0"
        and (existing.hyperparams or {}).get("max_depth") == 10
    ):
        return
    if db.query(UdiseDistrict2025).count() < 50:
        return

    from backend.app.services.ml_engine import MLEngine, PRIMARY_DROPOUT_FEATURES
    MLEngine.train_model(
        db=db,
        task_type="regression",
        algorithm="RandomForest",
        target_variable="dropout_secondary_pct",
        features=PRIMARY_DROPOUT_FEATURES,
        dataset="udise_2025_26",
        test_size=0.2,
        random_state=42,
        hyperparams={"n_estimators": 200, "max_depth": 10, "min_samples_leaf": 3},
        user_email="system",
    )


if __name__ == "__main__":
    initialize_database()
