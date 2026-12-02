from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from datetime import datetime

# --- Auth Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    full_name: str
    email: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

class UserLogin(BaseModel):
    email: str
    password: str

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str
    role: str = "Analyst"  # Exactly two roles: "Admin" or "Analyst"
    department: Optional[str] = "Ministry of Education"

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    department: Optional[str]
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime]

    class Config:
        from_attributes = True

# --- Dataset Schemas ---
class DatasetRegistryResponse(BaseModel):
    id: int
    dataset_key: str
    title: str
    source_name: str
    kaggle_url: Optional[str]
    author: Optional[str]
    license: str
    version: str
    file_path: str
    row_count: int
    column_count: int
    file_size_bytes: int
    collection_date: str
    category: Optional[str] = "Official Statistics"
    provenance_notes: Optional[str]
    quality_summary: Optional[Dict[str, Any]] = None
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# --- District & State Schemas ---
class DistrictResponse(BaseModel):
    id: int
    state_id: int
    state_name: str
    district_code: Optional[str] = None
    name: str
    population: Optional[float] = None
    urban_pop_pct: Optional[float] = None
    sc_pop_pct: Optional[float] = None
    st_pop_pct: Optional[float] = None
    sex_ratio: Optional[float] = None
    overall_literacy: Optional[float] = None
    female_literacy: Optional[float] = None
    male_literacy: Optional[float] = None
    gender_parity_index: Optional[float] = None
    total_schools: Optional[float] = None
    govt_schools: Optional[float] = None
    private_schools: Optional[float] = None
    schools_with_water_pct: Optional[float] = None
    schools_with_electricity_pct: Optional[float] = None
    schools_with_girls_toilet_pct: Optional[float] = None
    schools_with_computer_pct: Optional[float] = None
    pupil_teacher_ratio: Optional[float] = None
    estimated_household_income_annual: Optional[float] = None
    composite_educational_index: Optional[float] = None
    dropout_risk_index: Optional[float] = None
    scholarship_demand_potential_inr: Optional[float] = None
    cluster_id: int
    cluster_label: str
    is_anomaly: bool
    anomaly_severity: str

    class Config:
        from_attributes = True

class StateResponse(BaseModel):
    id: int
    code: str
    name: str
    category: str
    zone: Optional[str]
    total_districts: int
    total_population: float
    avg_literacy_rate: float

    class Config:
        from_attributes = True

# --- Scholarship Schemas ---
class ScholarshipSchemeCreate(BaseModel):
    code: str
    name: str
    ministry: str
    level: str
    beneficiary_category: str
    gender_criteria: str = "All"
    annual_income_ceiling_inr: float
    min_academic_percentage: float
    grant_amount_annual_inr: float
    budget_allocated_inr: float
    description: Optional[str]
    website_url: Optional[str] = "https://scholarships.gov.in"

class ScholarshipSchemeResponse(BaseModel):
    id: int
    code: str
    name: str
    ministry: str
    level: str
    beneficiary_category: str
    gender_criteria: str
    annual_income_ceiling_inr: float
    min_academic_percentage: float
    grant_amount_annual_inr: float
    budget_allocated_inr: float
    disbursed_amount_inr: float
    total_beneficiaries_target: int
    description: Optional[str]
    is_active: bool
    website_url: Optional[str]
    source_url: Optional[str] = "https://scholarships.gov.in/All-Scholarships"
    source_type: Optional[str] = "National Scholarship Portal (NSP) Official Guidelines"
    verification_date: Optional[str] = "Academic Year 2024-25"
    verification_status: Optional[str] = "Verified"
    academic_year: Optional[str] = "2024-25"
    application_deadline: Optional[str] = "Annual NSP Cycle (Verify live date on portal)"
    course_focus: Optional[str] = "Regular / Recognized Courses"
    scheme_scope: Optional[str] = "Central"
    eligible_states: Optional[str] = "All India"
    has_income_cap: Optional[bool] = True
    benefit_summary: Optional[str] = None
    eligibility_summary: Optional[str] = None
    documents_required_text: Optional[str] = None
    is_budget_baseline: Optional[bool] = True

    class Config:
        from_attributes = True

# --- Eligibility Check Schemas ---
class EligibilityCheckRequest(BaseModel):
    annual_family_income_inr: float
    academic_percentage: float
    category: str  # General, SC, ST, OBC, Minority, EWS
    gender: str    # Male, Female, Other
    education_level: str  # Pre-Matric, Post-Matric, Undergraduate, Postgraduate, Professional/Technical
    domicile_state: Optional[str] = None
    course_type: Optional[str] = "Any / Regular"
    institution_type: Optional[str] = "Government / Recognized"
    is_differently_abled: Optional[bool] = False

class EligibilityResult(BaseModel):
    scheme_id: int
    scheme_name: str
    scheme_code: str
    ministry: str
    scheme_scope: Optional[str] = "Central"
    eligible_states: Optional[str] = "All India"
    has_income_cap: Optional[bool] = True
    education_level: Optional[str] = None
    course_focus: Optional[str] = None
    application_deadline: Optional[str] = None
    academic_year: Optional[str] = "2024-25"
    source_type: Optional[str] = None
    source_url: Optional[str] = None
    website_url: Optional[str] = None
    authority_disclaimer: Optional[str] = None
    grant_amount_annual_inr: float
    benefit_summary: Optional[str] = None
    status: str  # Fully Eligible, Missing Profile Info, Partially Eligible, Disqualified
    match_score: int
    reasons: List[str]
    blocks: List[str]
    missing_criteria: List[str] = []
    required_documents: List[str] = []

# --- Statistical Engine Schemas ---
class DescriptiveStatsResponse(BaseModel):
    feature: str
    count: int
    mean: float
    median: float
    mode: float
    min: float
    q1: float
    q3: float
    max: float
    iqr: float
    variance: float
    std_dev: float
    standard_error: Optional[float] = None
    ci_95_low: Optional[float] = None
    ci_95_high: Optional[float] = None
    skewness: float
    kurtosis: float

class HistogramDataResponse(BaseModel):
    feature: str
    bins: List[float]
    counts: List[int]
    density_curve: List[Dict[str, float]]
    stats: Dict[str, Any]

class BoxPlotDataResponse(BaseModel):
    feature: str
    group_by: Optional[str]
    series: List[Dict[str, Any]]

class CorrelationHeatmapResponse(BaseModel):
    features: List[str]
    matrix: List[List[float]]

class HypothesisTestRequest(BaseModel):
    test_type: str  # two_sample_t_test, chi_square, anova, two_proportion_z_test
    feature_x: str
    feature_y: Optional[str] = None
    group_column: Optional[str] = None
    group1_value: Optional[str] = None
    group2_value: Optional[str] = None
    alpha: float = 0.05

class HypothesisTestResponse(BaseModel):
    test_type: str
    null_hypothesis: str
    alternative_hypothesis: str
    test_statistic: float
    p_value: float
    degrees_of_freedom: Optional[float]
    alpha: float
    is_significant: bool
    conclusion: str
    interpretation: str
    details: Dict[str, Any]

# --- ML Studio Schemas ---
class MLTrainRequest(BaseModel):
    task_type: str  # classification, regression
    algorithm: str  # LogisticRegression, DecisionTree, RandomForest, KNN, LinearRegression, Ridge
    target_variable: str
    feature_variables: List[str]
    dataset: str = "historical_2015_16"
    test_size: float = 0.2
    random_state: int = 42
    hyperparameters: Optional[Dict[str, Any]] = None

class MLTrainResponse(BaseModel):
    model_name: str
    task_type: str
    algorithm: str
    target_variable: str
    dataset: Optional[str] = "historical_2015_16"
    is_proxy_task: Optional[bool] = False
    task_note: Optional[str] = None
    fit_diagnosis: Optional[str] = None
    trained_at: Optional[str] = None
    features_used: Optional[List[str]] = None
    n_train: Optional[int] = None
    n_test: Optional[int] = None
    n_total: Optional[int] = None
    train_score: float
    test_score: float
    metrics: Dict[str, Any]
    feature_importances: Optional[Dict[str, float]]
    confusion_matrix: Optional[List[List[int]]]
    labels: Optional[List[str]]
    regression_plot: Optional[Dict[str, Any]]

class MLPredictRequest(BaseModel):
    model_name: str
    input_data: Dict[str, float]
    expected_dataset: Optional[str] = None

class MLPredictResponse(BaseModel):
    model_name: str
    target_variable: Optional[str] = None
    dataset: Optional[str] = None
    prediction: Any
    probabilities: Optional[Dict[str, float]]
    in_distribution: Optional[bool] = True
    warnings: Optional[List[str]] = []
    explanation: Optional[str] = None

# --- PCA & Clustering Schemas ---
class PCARequest(BaseModel):
    n_components: int = 3
    features: Optional[List[str]] = None

class PCAResponse(BaseModel):
    explained_variance_ratio: List[float]
    cumulative_variance: List[float]
    loadings: Dict[str, List[float]]
    projections: List[Dict[str, Any]]

class ClusteringRequest(BaseModel):
    n_clusters: int = 4
    features: Optional[List[str]] = None

class ClusteringResponse(BaseModel):
    n_clusters: int
    silhouette_score: float
    inertia: float
    elbow_curve: List[Dict[str, Any]]
    cluster_centers: List[Dict[str, float]]
    cluster_summaries: List[Dict[str, Any]]

# --- Funding Simulation Schemas ---
class FundingSimulationRequest(BaseModel):
    scenario_name: str
    income_ceiling_inr: float
    merit_cutoff_pct: float
    coverage_rate_pct: float
    total_budget_allocated_inr: float
    avg_grant_inr: float = 22500.0
    target_state: Optional[str] = "All"
    target_district: Optional[str] = "All"
    infra_share_pct: float = 25.0
    digital_share_pct: float = 20.0
    teacher_share_pct: float = 15.0
    scholarship_share_pct: float = 40.0

class FundingSimulationResponse(BaseModel):
    scenario_name: str
    target_state: Optional[str] = "All"
    target_district: Optional[str] = "All"
    total_budget_allocated_inr: float
    estimated_beneficiaries: int
    estimated_disbursement_inr: float
    variance_inr: float
    is_deficit: bool
    state_breakdown: List[Dict[str, Any]]
    demographic_breakdown: Dict[str, float]
    sector_allocation: Optional[Dict[str, Any]] = None
    baseline_comparison: Optional[Dict[str, Any]] = None

# --- Audit & System Schemas ---
class AuditLogResponse(BaseModel):
    id: int
    user_email: str
    action: str
    entity: str
    details: Optional[str]
    ip_address: str
    timestamp: datetime

    class Config:
        from_attributes = True

class DashboardExecutiveKPI(BaseModel):
    total_districts: int
    total_states_ut: int
    total_population_analyzed: float
    national_avg_literacy: float
    national_avg_female_literacy: float
    schools_with_electricity_pct: float
    schools_with_water_pct: float
    total_schools_monitored: float
    data_completeness_pct: float
    total_scholarship_schemes: int
    anomalies_detected_count: int
    top_performing_districts: List[Dict[str, Any]]
    high_priority_districts: List[Dict[str, Any]]
    cluster_distribution: Dict[str, int]
