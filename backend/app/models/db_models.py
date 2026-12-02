import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="Analyst", nullable=False)  # Exactly two roles: "Admin" or "Analyst"
    department = Column(String(255), default="Ministry of Education")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

class State(Base):
    __tablename__ = "states"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, index=True, nullable=False)
    name = Column(String(100), unique=True, index=True, nullable=False)
    category = Column(String(50), default="State")  # State, Union Territory
    zone = Column(String(50), nullable=True)  # North, South, East, West, Central, North East
    total_districts = Column(Integer, default=0)
    total_population = Column(Float, default=0.0)
    avg_literacy_rate = Column(Float, default=0.0)

    districts = relationship("District", back_populates="state_rel")

class District(Base):
    __tablename__ = "districts"

    id = Column(Integer, primary_key=True, index=True)
    state_id = Column(Integer, ForeignKey("states.id"), nullable=False)
    state_name = Column(String(100), index=True, nullable=False)
    district_code = Column(String(20), index=True, nullable=True)
    name = Column(String(150), index=True, nullable=False)
    
    # Demographics (Census & DISE)
    population = Column(Float, default=0.0)
    population_0_6 = Column(Float, default=0.0)
    urban_pop_pct = Column(Float, default=0.0)
    sc_pop_pct = Column(Float, default=0.0)
    st_pop_pct = Column(Float, default=0.0)
    sex_ratio = Column(Float, default=0.0)
    area_sqkm = Column(Float, default=0.0)
    
    # Literacy & Education Indicators
    overall_literacy = Column(Float, default=0.0)
    female_literacy = Column(Float, default=0.0)
    male_literacy = Column(Float, default=0.0)
    gender_parity_index = Column(Float, default=1.0)
    
    # School Infrastructure
    total_schools = Column(Float, default=0.0)
    govt_schools = Column(Float, default=0.0)
    private_schools = Column(Float, default=0.0)
    schools_with_water_pct = Column(Float, default=0.0)
    schools_with_electricity_pct = Column(Float, default=0.0)
    schools_with_girls_toilet_pct = Column(Float, default=0.0)
    schools_with_computer_pct = Column(Float, default=0.0)
    pupil_teacher_ratio = Column(Float, default=0.0)
    
    # Derived Indices & Socioeconomic Estimates (in INR)
    estimated_household_income_annual = Column(Float, default=0.0)  # Calibrated ₹ INR
    composite_educational_index = Column(Float, default=0.0)
    dropout_risk_index = Column(Float, default=0.0)
    scholarship_demand_potential_inr = Column(Float, default=0.0)
    
    # Cluster & Anomaly attributes
    cluster_id = Column(Integer, default=0)
    cluster_label = Column(String(100), default="Unassigned")
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, default=0.0)
    anomaly_reason = Column(String(255), nullable=True)
    anomaly_severity = Column(String(50), default="Normal")  # Normal, Low, Medium, High

    state_rel = relationship("State", back_populates="districts")
    anomalies = relationship("AnomalyRecord", back_populates="district_rel")

class ScholarshipScheme(Base):
    __tablename__ = "scholarship_schemes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    ministry = Column(String(255), nullable=False)
    level = Column(String(100), default="Higher Education")  # Pre-Matric, Post-Matric, Higher Education, Technical/Professional
    beneficiary_category = Column(String(100), default="All")  # SC, ST, OBC, Minority, General, PwD, Girls
    gender_criteria = Column(String(50), default="All")  # All, Female Only
    annual_income_ceiling_inr = Column(Float, nullable=False)  # in ₹ (e.g. 250000.0)
    min_academic_percentage = Column(Float, default=50.0)  # e.g. 50.0% or 60.0%
    grant_amount_annual_inr = Column(Float, nullable=False)  # in ₹
    budget_allocated_inr = Column(Float, default=0.0)  # Annual budget
    disbursed_amount_inr = Column(Float, default=0.0)
    total_beneficiaries_target = Column(Integer, default=0)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    website_url = Column(String(255), default="https://scholarships.gov.in")
    source_url = Column(String(255), default="https://scholarships.gov.in/All-Scholarships")
    source_type = Column(String(150), default="National Scholarship Portal (NSP) Official Guidelines")
    verification_date = Column(String(50), default="Academic Year 2024-25")
    verification_status = Column(String(50), default="Verified")
    academic_year = Column(String(50), default="2024-25")
    application_deadline = Column(String(120), default="Annual NSP Cycle (Verify live date on portal)")
    course_focus = Column(String(150), default="Regular / Recognized Courses")
    scheme_scope = Column(String(50), default="Central")  # Central or State
    eligible_states = Column(String(255), default="All India")  # All India, North Eastern Region (NER), or State/UT name
    has_income_cap = Column(Boolean, default=True)
    benefit_summary = Column(Text, nullable=True)
    eligibility_summary = Column(Text, nullable=True)
    documents_required_text = Column(Text, nullable=True)
    is_budget_baseline = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    rules = relationship("EligibilityRule", back_populates="scheme_rel")

class EligibilityRule(Base):
    __tablename__ = "eligibility_rules"

    id = Column(Integer, primary_key=True, index=True)
    scheme_id = Column(Integer, ForeignKey("scholarship_schemes.id"), nullable=False)
    rule_name = Column(String(100), nullable=False)
    parameter_name = Column(String(100), nullable=False)  # family_income, academic_percentage, category, gender, domicile_state
    operator = Column(String(20), nullable=False)  # <=, >=, ==, in
    target_value = Column(String(255), nullable=False)
    is_mandatory = Column(Boolean, default=True)
    description = Column(String(255), nullable=True)

    scheme_rel = relationship("ScholarshipScheme", back_populates="rules")

class DatasetRegistry(Base):
    __tablename__ = "dataset_registry"

    id = Column(Integer, primary_key=True, index=True)
    dataset_key = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    source_name = Column(String(255), nullable=False)
    kaggle_url = Column(String(255), nullable=True)
    author = Column(String(150), nullable=True)
    license = Column(String(100), default="Open Data / CC0 / OGL")
    version = Column(String(50), default="1.0")
    file_path = Column(String(255), nullable=False)
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    file_size_bytes = Column(Integer, default=0)
    collection_date = Column(String(50), default="2016-2024")
    category = Column(String(100), default="Official Statistics")
    provenance_notes = Column(Text, nullable=True)
    quality_summary = Column(JSON, nullable=True)
    status = Column(String(50), default="Active")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class ETLJob(Base):
    __tablename__ = "etl_jobs"

    id = Column(Integer, primary_key=True, index=True)
    dataset_name = Column(String(100), nullable=False)
    step_name = Column(String(100), nullable=False)
    transformations_applied = Column(JSON, nullable=True)
    rows_before = Column(Integer, default=0)
    rows_after = Column(Integer, default=0)
    missing_imputed_count = Column(Integer, default=0)
    outliers_handled_count = Column(Integer, default=0)
    execution_time_ms = Column(Float, default=0.0)
    status = Column(String(50), default="SUCCESS")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class StatisticalAnalysisJob(Base):
    __tablename__ = "statistical_jobs"

    id = Column(Integer, primary_key=True, index=True)
    test_type = Column(String(100), nullable=False)  # t-test, chi-square, anova, z-test, correlation
    feature_x = Column(String(100), nullable=False)
    feature_y = Column(String(100), nullable=True)
    test_statistic = Column(Float, default=0.0)
    p_value = Column(Float, default=0.0)
    degrees_of_freedom = Column(Float, nullable=True)
    null_hypothesis = Column(Text, nullable=False)
    alternative_hypothesis = Column(Text, nullable=False)
    is_significant = Column(Boolean, default=False)
    alpha = Column(Float, default=0.05)
    conclusion = Column(Text, nullable=False)
    metrics_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(150), unique=True, index=True, nullable=False)
    task_type = Column(String(50), nullable=False)  # classification, regression, clustering
    algorithm = Column(String(100), nullable=False)  # LogisticRegression, RandomForest, LinearRegression, KMeans, IsolationForest
    target_variable = Column(String(100), nullable=False)
    features_used = Column(JSON, nullable=False)
    hyperparams = Column(JSON, nullable=True)
    train_score = Column(Float, default=0.0)
    test_score = Column(Float, default=0.0)
    metrics = Column(JSON, nullable=False)  # Accuracy, Precision, Recall, F1, ROC-AUC, MAE, RMSE, R2
    file_path = Column(String(255), nullable=True)
    status = Column(String(50), default="Trained")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"

    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    district_name = Column(String(150), nullable=False)
    state_name = Column(String(100), nullable=False)
    feature_name = Column(String(100), nullable=False)
    observed_value = Column(Float, nullable=False)
    expected_range = Column(String(100), nullable=False)
    method = Column(String(50), default="IsolationForest")  # IQR, Z-Score, IsolationForest
    severity = Column(String(50), default="Medium")  # Low, Medium, High
    review_status = Column(String(50), default="Pending Review")  # Pending Review, Verified Normal, Under Investigation, Flagged
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    district_rel = relationship("District", back_populates="anomalies")

class FundingScenario(Base):
    __tablename__ = "funding_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    scenario_name = Column(String(150), nullable=False)
    academic_year = Column(String(50), default="2024-25")
    total_budget_allocated_inr = Column(Float, default=0.0)
    income_ceiling_inr = Column(Float, default=250000.0)
    merit_cutoff_pct = Column(Float, default=60.0)
    target_coverage_rate_pct = Column(Float, default=100.0)
    estimated_beneficiaries_count = Column(Integer, default=0)
    estimated_disbursement_inr = Column(Float, default=0.0)
    variance_inr = Column(Float, default=0.0)  # Surplus or Deficit
    district_allocation_summary = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String(255), nullable=False)
    action = Column(String(100), nullable=False)  # LOGIN, ETL_RUN, STATS_TEST, MODEL_TRAIN, REPORT_EXPORT, ELIGIBILITY_UPDATE
    entity = Column(String(100), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), default="127.0.0.1")
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)


class UdiseStateStat(Base):
    """Official UDISE+ State & National School Education Time Series (2023-24 to 2025-26)."""
    __tablename__ = "udise_state_stats"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(String(20), index=True, nullable=False)
    udise_state_code = Column(String(10), index=True, nullable=True)
    state_name = Column(String(100), index=True, nullable=False)
    is_all_india = Column(Boolean, default=False)
    total_schools = Column(Integer, nullable=True)
    schools_govt = Column(Integer, nullable=True)
    schools_govt_aided = Column(Integer, nullable=True)
    schools_pvt_unaided = Column(Integer, nullable=True)
    schools_rural = Column(Integer, nullable=True)
    schools_urban = Column(Integer, nullable=True)
    total_students = Column(Integer, nullable=True)
    students_boys = Column(Integer, nullable=True)
    students_girls = Column(Integer, nullable=True)
    girls_enrolment_pct = Column(Float, nullable=True)
    enrolment_foundational = Column(Integer, nullable=True)
    enrolment_preparatory = Column(Integer, nullable=True)
    enrolment_middle = Column(Integer, nullable=True)
    enrolment_secondary = Column(Integer, nullable=True)
    enrolment_sc = Column(Integer, nullable=True)
    enrolment_st = Column(Integer, nullable=True)
    enrolment_obc = Column(Integer, nullable=True)
    enrolment_minority = Column(Integer, nullable=True)
    enrolment_govt = Column(Integer, nullable=True)
    enrolment_govt_aided = Column(Integer, nullable=True)
    enrolment_pvt_unaided = Column(Integer, nullable=True)
    total_teachers = Column(Integer, nullable=True)
    teachers_male = Column(Integer, nullable=True)
    teachers_female = Column(Integer, nullable=True)
    female_teacher_pct = Column(Float, nullable=True)
    overall_ptr = Column(Float, nullable=True)
    ptr_foundational = Column(Float, nullable=True)
    ptr_preparatory = Column(Float, nullable=True)
    ptr_middle = Column(Float, nullable=True)
    ptr_secondary = Column(Float, nullable=True)
    ger_foundational = Column(Float, nullable=True)
    ger_preparatory = Column(Float, nullable=True)
    ger_middle = Column(Float, nullable=True)
    ger_higher_secondary = Column(Float, nullable=True)
    gpi_primary = Column(Float, nullable=True)
    gpi_upper_primary = Column(Float, nullable=True)
    gpi_secondary = Column(Float, nullable=True)
    electricity_pct = Column(Float, nullable=True)
    electricity_func_pct = Column(Float, nullable=True)
    drinking_water_pct = Column(Float, nullable=True)
    girls_toilet_pct = Column(Float, nullable=True)
    boys_toilet_pct = Column(Float, nullable=True)
    handwash_pct = Column(Float, nullable=True)
    computer_pct = Column(Float, nullable=True)
    internet_pct = Column(Float, nullable=True)
    smart_classroom_func_pct = Column(Float, nullable=True)
    library_pct = Column(Float, nullable=True)
    ramp_handrail_pct = Column(Float, nullable=True)
    infrastructure_composite_pct = Column(Float, nullable=True)
    digital_readiness_pct = Column(Float, nullable=True)
    dropout_preparatory_pct = Column(Float, nullable=True)
    dropout_middle_pct = Column(Float, nullable=True)
    dropout_secondary_pct = Column(Float, nullable=True)
    transition_foundational_to_prep_pct = Column(Float, nullable=True)
    transition_prep_to_middle_pct = Column(Float, nullable=True)
    transition_middle_to_sec_pct = Column(Float, nullable=True)
    pgi_score = Column(Float, nullable=True)
    pgi_grade = Column(String(50), nullable=True)


class UdiseDistrict2025(Base):
    """Official UDISE+ 2025-26 District-Level School Education & Infrastructure Indicators (784 Districts)."""
    __tablename__ = "udise_district_2025_26"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(String(20), default="2025-26")
    udise_state_code = Column(String(10), nullable=True)
    state_name = Column(String(100), index=True, nullable=False)
    udise_district_code = Column(String(15), unique=True, index=True, nullable=False)
    district_name = Column(String(150), index=True, nullable=False)
    total_schools = Column(Integer, nullable=True)
    schools_govt = Column(Integer, nullable=True)
    schools_pvt_unaided = Column(Integer, nullable=True)
    govt_school_pct = Column(Float, nullable=True)
    total_students = Column(Integer, nullable=True)
    enrolment_foundational = Column(Integer, nullable=True)
    enrolment_preparatory = Column(Integer, nullable=True)
    enrolment_middle = Column(Integer, nullable=True)
    enrolment_secondary = Column(Integer, nullable=True)
    enrolment_sc = Column(Integer, nullable=True)
    enrolment_st = Column(Integer, nullable=True)
    enrolment_obc = Column(Integer, nullable=True)
    enrolment_minority = Column(Integer, nullable=True)
    sc_enrolment_pct = Column(Float, nullable=True)
    st_enrolment_pct = Column(Float, nullable=True)
    govt_enrolment_pct = Column(Float, nullable=True)
    pvt_enrolment_pct = Column(Float, nullable=True)
    total_teachers = Column(Integer, nullable=True)
    overall_ptr = Column(Float, nullable=True)
    ptr_foundational = Column(Float, nullable=True)
    ptr_preparatory = Column(Float, nullable=True)
    ptr_middle = Column(Float, nullable=True)
    ptr_secondary = Column(Float, nullable=True)
    electricity_pct = Column(Float, nullable=True)
    electricity_func_pct = Column(Float, nullable=True)
    drinking_water_pct = Column(Float, nullable=True)
    girls_toilet_pct = Column(Float, nullable=True)
    girls_toilet_func_pct = Column(Float, nullable=True)
    boys_toilet_pct = Column(Float, nullable=True)
    handwash_pct = Column(Float, nullable=True)
    computer_pct = Column(Float, nullable=True)
    computer_func_pct = Column(Float, nullable=True)
    internet_pct = Column(Float, nullable=True)
    smart_classroom_func_pct = Column(Float, nullable=True)
    library_pct = Column(Float, nullable=True)
    playground_pct = Column(Float, nullable=True)
    ramp_handrail_pct = Column(Float, nullable=True)
    infrastructure_composite_pct = Column(Float, nullable=True)
    digital_readiness_pct = Column(Float, nullable=True)
    dropout_preparatory_pct = Column(Float, nullable=True)
    dropout_middle_pct = Column(Float, nullable=True)
    dropout_secondary_pct = Column(Float, nullable=True)
    transition_foundational_to_prep_pct = Column(Float, nullable=True)
    transition_prep_to_middle_pct = Column(Float, nullable=True)
    transition_middle_to_sec_pct = Column(Float, nullable=True)
    pgi_score = Column(Float, nullable=True)
    pgi_grade = Column(String(50), nullable=True)
    # Modern ML Analytics fields
    cluster_id = Column(Integer, nullable=True)
    cluster_label = Column(String(120), nullable=True)
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, nullable=True)


class AisheStateStat(Base):
    """Official AISHE 2023-24 Higher Education Institutions, Enrolment, GER & GPI."""
    __tablename__ = "aishe_state_stats"

    id = Column(Integer, primary_key=True, index=True)
    state_name = Column(String(100), unique=True, index=True, nullable=False)
    reference_year = Column(String(20), default="2023-24")
    universities_registered = Column(Integer, default=0)
    universities_responded = Column(Integer, default=0)
    colleges_registered = Column(Integer, default=0)
    colleges_responded = Column(Integer, default=0)
    colleges_per_lakh_pop_18_23 = Column(Integer, nullable=True)
    avg_enrolment_per_college = Column(Integer, nullable=True)
    standalone_registered = Column(Integer, default=0)
    standalone_responded = Column(Integer, default=0)
    total_institutions_registered = Column(Integer, default=0)
    enrolment_male = Column(Integer, default=0)
    enrolment_female = Column(Integer, default=0)
    enrolment_total = Column(Integer, default=0)
    enrolment_phd = Column(Integer, default=0)
    enrolment_pg = Column(Integer, default=0)
    enrolment_ug = Column(Integer, default=0)
    enrolment_diploma = Column(Integer, default=0)
    enrolment_sc = Column(Integer, default=0)
    enrolment_st = Column(Integer, default=0)
    enrolment_obc = Column(Integer, default=0)
    ger_male = Column(Float, nullable=True)
    ger_female = Column(Float, nullable=True)
    ger_total = Column(Float, nullable=True)
    ger_sc = Column(Float, nullable=True)
    ger_st = Column(Float, nullable=True)
    gpi_all = Column(Float, nullable=True)
    gpi_sc = Column(Float, nullable=True)
    gpi_st = Column(Float, nullable=True)
    teachers_male = Column(Integer, default=0)
    teachers_female = Column(Integer, default=0)
    teachers_total = Column(Integer, default=0)
    ptr_all_institutions = Column(Integer, nullable=True)
    ptr_regular_mode = Column(Integer, nullable=True)


class PlfsLiteracy2025(Base):
    """Official PLFS Jan-Dec 2025 State/UT & Sector-wise Literacy Rates (Age 5+ and 7+)."""
    __tablename__ = "plfs_literacy_2025"

    id = Column(Integer, primary_key=True, index=True)
    state_name = Column(String(100), index=True, nullable=False)
    survey_period = Column(String(30), default="Jan-Dec 2025")
    sector = Column(String(30), index=True, nullable=False)
    male_literacy_7plus = Column(Float, nullable=True)
    male_literacy_5plus = Column(Float, nullable=True)
    female_literacy_7plus = Column(Float, nullable=True)
    female_literacy_5plus = Column(Float, nullable=True)
    person_literacy_7plus = Column(Float, nullable=True)
    person_literacy_5plus = Column(Float, nullable=True)


class PlfsEducationEmployment2025(Base):
    """Official PLFS Jan-Dec 2025 Labour Force Indicators (LFPR, WPR, UR) by Education Level."""
    __tablename__ = "plfs_education_employment_2025"

    id = Column(Integer, primary_key=True, index=True)
    state_name = Column(String(100), index=True, nullable=False)
    survey_period = Column(String(30), default="Jan-Dec 2025")
    sector = Column(String(30), index=True, nullable=False)
    gender = Column(String(20), index=True, nullable=False)
    education_level = Column(String(40), index=True, nullable=False)
    lfpr = Column(Float, nullable=True)
    wpr = Column(Float, nullable=True)
    ur = Column(Float, nullable=True)


class PopulationProjection2026(Base):
    """Official MoHFW/NCP Population Projections for India & States (2011-2036)."""
    __tablename__ = "population_projections"

    id = Column(Integer, primary_key=True, index=True)
    state_name = Column(String(100), unique=True, index=True, nullable=False)
    pop_2011_census = Column(Integer, nullable=True)
    pop_2016_proj = Column(Integer, nullable=True)
    pop_2021_proj = Column(Integer, nullable=True)
    pop_2026_proj = Column(Integer, nullable=True)
    pop_2026_male_proj = Column(Integer, nullable=True)
    pop_2026_female_proj = Column(Integer, nullable=True)
    pop_2031_proj = Column(Integer, nullable=True)
    pop_2036_proj = Column(Integer, nullable=True)


class SystemSetting(Base):
    """Configurable platform-level parameters managed exclusively by Admins."""
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, index=True, nullable=False)
    setting_value = Column(String(255), nullable=False)
    category = Column(String(60), default="General")
    label = Column(String(150), nullable=False)
    description = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

