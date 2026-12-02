import pytest
import numpy as np
import pandas as pd
from backend.app.core.database import SessionLocal
from backend.app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from backend.app.models.db_models import (
    User, State, District, ScholarshipScheme, DatasetRegistry,
    UdiseStateStat, UdiseDistrict2025, AisheStateStat,
    PlfsLiteracy2025, PlfsEducationEmployment2025, PopulationProjection2026
)
from backend.app.services.stats_engine import (
    get_districts_dataframe, get_analysis_dataframe, calculate_descriptive_stats,
    get_histogram_with_kde, get_box_plot_stats,
    get_correlation_matrix, get_scatter_analysis, run_hypothesis_test
)
from backend.app.services.etl_pipeline import ETLPipeline
from backend.app.services.ml_engine import MLEngine
from backend.app.services.geo_service import GeoService
from backend.app.services.funding_simulator import FundingSimulator
from backend.app.services.report_generator import ReportGenerator
from backend.app.api.dashboard import get_dashboard_kpis, get_state_comparisons
from backend.app.api.anomalies import get_anomalies
from backend.app.api.modern_analytics import (
    get_modern_overview, get_modern_school_education,
    get_modern_higher_education, get_modern_education_employment,
    get_historical_comparison, get_data_sources
)

@pytest.fixture(scope="module")
def db():
    session = SessionLocal()
    yield session
    session.close()

def test_database_seeds(db):
    user_count = db.query(User).count()
    state_count = db.query(State).count()
    dist_count = db.query(District).count()
    scheme_count = db.query(ScholarshipScheme).count()
    dataset_count = db.query(DatasetRegistry).count()

    assert user_count == 2, "Exactly two users (Admin, Analyst) should be seeded"
    assert state_count >= 30, "States and UTs should be seeded"
    assert dist_count >= 500, "Districts should be seeded from 2015_16_Districtwise"
    assert scheme_count >= 6, "Scholarship schemes should be seeded"
    assert dataset_count >= 3, "Dataset registry entries should be seeded"

def test_security_hashing():
    pwd = "GovSecPass@2026"
    hashed = hash_password(pwd)
    assert verify_password(pwd, hashed) is True
    assert verify_password("WrongPass", hashed) is False

def test_jwt_token():
    token = create_access_token(subject="analyst@scholarinsight.gov.in", role="Analyst")
    payload = decode_access_token(token)
    assert payload["sub"] == "analyst@scholarinsight.gov.in"
    assert payload["role"] == "Analyst"

def test_descriptive_stats(db):
    df = get_districts_dataframe(db)
    stats_income = calculate_descriptive_stats(df, "estimated_household_income_annual")
    assert stats_income["count"] > 500
    assert stats_income["mean"] > 50000
    assert stats_income["iqr"] > 0
    assert stats_income["std_dev"] > 0

def test_histogram_and_kde(db):
    df = get_districts_dataframe(db)
    hist = get_histogram_with_kde(df, "overall_literacy", n_bins=20)
    assert len(hist["bins"]) == 21
    assert len(hist["counts"]) == 20
    assert len(hist["density_curve"]) > 0

def test_box_plot(db):
    df = get_districts_dataframe(db)
    bp = get_box_plot_stats(df, "overall_literacy")
    assert len(bp["series"]) == 1
    assert bp["series"][0]["median"] > 50.0

def test_correlation_matrix(db):
    df = get_districts_dataframe(db)
    corr = get_correlation_matrix(df)
    assert len(corr["features"]) >= 5
    assert len(corr["matrix"]) == len(corr["features"])
    # Diagonal must be 1.0
    for i in range(len(corr["features"])):
        assert abs(corr["matrix"][i][i] - 1.0) < 0.01

def test_hypothesis_testing(db):
    df = get_districts_dataframe(db)
    req = {
        "test_type": "two_sample_t_test",
        "feature_x": "overall_literacy",
        "group_column": "state_name",
        "alpha": 0.05
    }
    res = run_hypothesis_test(df, req)
    assert "test_statistic" in res
    assert "p_value" in res
    assert "conclusion" in res

def test_etl_pipeline(db):
    df = get_districts_dataframe(db).head(50)
    pipeline = ETLPipeline(df)
    config = {
        "dataset_name": "Test Districts",
        "imputation": [{"columns": ["overall_literacy"], "strategy": "median"}],
        "outliers": [{"columns": ["estimated_household_income_annual"], "method": "iqr_clip", "threshold": 1.5}],
        "scaling": {"columns": ["overall_literacy"], "type": "standard"}
    }
    result = pipeline.run_pipeline(config)
    assert result["profile_after"]["total_rows"] == 50
    assert len(result["transformations_log"]) >= 1

def test_ml_classification_training(db):
    res = MLEngine.train_model(
        db=db,
        task_type="classification",
        algorithm="RandomForest",
        target_variable="is_high_need",
        features=["overall_literacy", "urban_pop_pct", "schools_with_electricity_pct", "schools_with_computer_pct"],
        test_size=0.2,
        random_state=42
    )
    assert res["train_score"] > 0.70
    assert res["test_score"] > 0.70
    assert "accuracy" in res["metrics"]
    assert res["confusion_matrix"] is not None

def test_ml_regression_training(db):
    res = MLEngine.train_model(
        db=db,
        task_type="regression",
        algorithm="LinearRegression",
        target_variable="composite_educational_index",
        features=["overall_literacy", "schools_with_electricity_pct", "schools_with_water_pct"],
        test_size=0.2,
        random_state=42
    )
    assert res["test_score"] > 0.50
    assert "r2_score" in res["metrics"]
    assert "mae" in res["metrics"]

def test_funding_simulation(db):
    res = FundingSimulator.simulate_scenario(
        db=db,
        scenario_name="Test Scenario 2026",
        income_ceiling_inr=250000.0,
        merit_cutoff_pct=60.0,
        coverage_rate_pct=80.0,
        total_budget_allocated_inr=50000000000.0
    )
    assert res["estimated_beneficiaries"] > 10000
    assert res["estimated_disbursement_inr"] > 100000000
    assert len(res["state_breakdown"]) > 0

def test_funding_scenario_comparison(db):
    comparison = FundingSimulator.compare_scenarios(db)
    assert isinstance(comparison, list)
    if len(comparison) > 0:
        assert "scenario_name" in comparison[0]
        assert "budget_allocated_crores" in comparison[0]
        assert "projected_disbursement_crores" in comparison[0]

def test_ml_data_leakage_safeguard(db):
    # Testing that composite_educational_index is stripped if is_high_need is the target
    res = MLEngine.train_model(
        db=db,
        task_type="classification",
        algorithm="LogisticRegression",
        target_variable="is_high_need",
        features=["composite_educational_index", "overall_literacy", "urban_pop_pct"],
        test_size=0.2,
        random_state=42
    )
    # composite_educational_index must have been removed from features to prevent target leakage
    saved_feats = res["feature_importances"].keys()
    assert "composite_educational_index" not in saved_feats
    assert "overall_literacy" in saved_feats

def test_reports_generation(db):
    excel_buf = ReportGenerator.generate_excel_summary(db)
    assert excel_buf.getvalue() is not None
    assert len(excel_buf.getvalue()) > 5000

    pdf_buf = ReportGenerator.generate_pdf_report(db)
    assert pdf_buf.getvalue() is not None
    assert len(pdf_buf.getvalue()) > 5000

def test_scheme_provenance_and_integrity(db):
    schemes = db.query(ScholarshipScheme).all()
    assert len(schemes) >= 500
    baseline = [s for s in schemes if s.is_budget_baseline]
    assert len(baseline) == 8
    for s in schemes:
        assert s.source_url is not None and s.source_url.startswith("http")
        assert s.verification_status == "Verified"
        assert s.scheme_scope in ("Central", "State")
    for s in baseline:
        assert "National Scholarship Portal (NSP)" in s.source_type
        assert s.annual_income_ceiling_inr > 0

def test_two_roles_enforcement(db):
    users = db.query(User).all()
    roles = {u.role for u in users}
    assert roles == {"Admin", "Analyst"}, f"Expected exactly two roles, got {roles}"

def test_geojson_full_mapping_and_unique_ids(db):
    gj = GeoService.get_geojson(db, metric="overall_literacy", state_filter="All")
    assert len(gj["features"]) == 594
    unmapped = [f for f in gj["features"] if not f["properties"].get("is_mapped")]
    assert len(unmapped) == 0, f"Unmapped GeoJSON features found: {len(unmapped)}"
    geo_ids = [f["properties"]["geo_id"] for f in gj["features"]]
    assert len(geo_ids) == len(set(geo_ids)), "GeoJSON geo_id must be unique across states"
    for st in ["Odisha", "Uttarakhand", "Telangana"]:
        st_gj = GeoService.get_geojson(db, metric="overall_literacy", state_filter=st)
        assert len(st_gj["features"]) > 0, f"Expected mapped features for {st}"

def test_dashboard_kpi_and_state_comparisons(db):
    kpi = get_dashboard_kpis(state="All", db=db)
    assert kpi["total_districts"] == 680
    assert 72.0 <= kpi["national_avg_literacy"] <= 75.0
    assert kpi["highest_literacy_state"]["name"] == "Kerala"
    assert kpi["lowest_literacy_state"]["avg_literacy"] > 60.0

    states = get_state_comparisons(db=db)
    chhattisgarh = next(s for s in states if s["name"] == "Chhattisgarh")
    assert chhattisgarh["avg_literacy"] > 60.0

def test_scatter_analysis(db):
    df = get_districts_dataframe(db)
    res = get_scatter_analysis(df, "schools_with_electricity_pct", "overall_literacy")
    assert res["count"] > 500
    assert -1.0 <= res["pearson_r"] <= 1.0
    assert len(res["points"]) == res["count"]

def test_funding_schemes_summary_and_anomaly_dedup(db):
    summary = FundingSimulator.get_schemes_summary(db)
    assert len(summary) == 8
    assert all("target_category" in s for s in summary)
    anoms = get_anomalies(severity="All", status="All", state="All", db=db)
    dist_ids = [a["district_id"] for a in anoms]
    assert len(dist_ids) == len(set(dist_ids)), "Anomalies should be deduplicated per district"


def test_modern_datasets_seeded_and_authentic(db):
    assert db.query(UdiseStateStat).count() == 111
    assert db.query(UdiseDistrict2025).count() == 784
    assert db.query(AisheStateStat).count() == 37
    assert db.query(PlfsLiteracy2025).count() == 111
    assert db.query(PlfsEducationEmployment2025).count() == 3330
    assert db.query(PopulationProjection2026).count() == 37
    assert db.query(DatasetRegistry).count() >= 7


def test_modern_api_endpoints(db):
    ov = get_modern_overview(db=db)
    assert ov["school_education_2025_26"]["total_districts"] == 784
    assert ov["school_education_2025_26"]["total_schools"] == 1466682
    assert ov["school_education_2025_26"]["total_students"] == 247219766
    assert ov["higher_education_2023_24"]["enrolment_total"] == 45001123
    assert ov["higher_education_2023_24"]["ger_total"] == 30.0
    assert ov["literacy_and_employment_2025"]["literacy_person_7plus"] == 81.1
    assert ov["literacy_and_employment_2025"]["ur_graduate"] == 11.2
    assert ov["demographics"]["pop_2026_projected"] == 1423435000

    school = get_modern_school_education(state="All", year="2025-26", search=None, limit=800, db=db)
    assert school["districts_count"] == 784
    assert len(school["all_india_time_series"]) == 3

    he = get_modern_higher_education(state="All", db=db)
    assert len(he["states"]) == 36
    assert he["all_india"]["gpi_all"] == 1.08

    emp = get_modern_education_employment(state="All India", sector="rural+urban", gender="person", db=db)
    assert len(emp["education_employment_curve"]) == 10

    hc = get_historical_comparison(db=db)
    assert len(hc["rows"]) == 36

    ds = get_data_sources(db=db)
    assert len(ds["datasets"]) >= 8


def test_modern_geojson_and_ml_leakage(db):
    gj = GeoService.get_geojson(db, metric="infrastructure_composite_pct", state_filter="All", dataset="udise_2025_26")
    assert len(gj["features"]) == 594
    unmapped = [f for f in gj["features"] if not f["properties"].get("is_mapped")]
    assert len(unmapped) == 0

    df_mod = get_analysis_dataframe(db, dataset="udise_2025_26")
    assert len(df_mod) == 784
    corr = get_correlation_matrix(df_mod)
    assert "pgi_score" in corr["features"]

    # Attempting to include infrastructure_composite_pct when predicting is_digital_priority must strip leaking columns
    res = MLEngine.train_model(
        db=db,
        task_type="classification",
        algorithm="RandomForest",
        target_variable="is_digital_priority",
        features=["infrastructure_composite_pct", "computer_pct", "overall_ptr", "govt_enrolment_pct", "dropout_secondary_pct", "library_pct"],
        dataset="udise_2025_26",
        test_size=0.25,
        random_state=42,
    )
    assert 0.0 <= res["test_score"] <= 1.0
    assert "infrastructure_composite_pct" not in res["feature_importances"]
    assert "computer_pct" not in res["feature_importances"]
    assert "overall_ptr" in res["feature_importances"]


def test_rbac_analyst_vs_admin_permissions(db):
    from fastapi.testclient import TestClient
    from backend.app.main import app

    client = TestClient(app)

    # 1. Login Analyst & Admin
    r_analyst = client.post("/api/auth/login", json={"email": "analyst@scholarinsight.gov.in", "password": "Analyst@2026"})
    assert r_analyst.status_code == 200
    analyst_token = r_analyst.json()["access_token"]
    assert r_analyst.json()["role"] == "Analyst"
    analyst_hdr = {"Authorization": f"Bearer {analyst_token}"}

    r_admin = client.post("/api/auth/login", json={"email": "admin@scholarinsight.gov.in", "password": "Admin@2026"})
    assert r_admin.status_code == 200
    admin_token = r_admin.json()["access_token"]
    assert r_admin.json()["role"] == "Admin"
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # 2. Analyst CAN access analytical, ML, eligibility evaluation, funding simulation, reports & data sources
    for ok_url in [
        "/api/auth/me",
        "/api/modern/overview",
        "/api/districts?limit=5",
        "/api/statistics/scatter?dataset=udise_2025_26&x_feature=digital_readiness_pct&y_feature=pgi_score",
        "/api/ml/tasks",
        "/api/scholarships",
        "/api/datasets",
        "/api/reports/csv",
    ]:
        resp = client.get(ok_url, headers=analyst_hdr)
        assert resp.status_code == 200, f"Analyst expected 200 for {ok_url}, got {resp.status_code}"

    assert client.post(
        "/api/eligibility/evaluate",
        json={"annual_family_income_inr": 200000, "academic_percentage": 75.0, "category": "SC", "gender": "Female", "education_level": "Undergraduate", "is_differently_abled": False},
        headers=analyst_hdr,
    ).status_code == 200

    assert client.post(
        "/api/funding/simulate",
        json={"scenario_name": "Test Analyst Sim", "income_ceiling_inr": 250000, "merit_cutoff_pct": 60.0, "coverage_rate_pct": 75.0, "total_budget_allocated_inr": 65000000000},
        headers=analyst_hdr,
    ).status_code == 200

    # 3. Analyst MUST be blocked (403 Forbidden) from ALL Admin endpoints; Unauthenticated gets 401
    sample_csv = b"state_name,district_name,score\nKerala,Ernakulam,95.5\nKerala,Ernakulam,95.5\nBihar,Patna,bad_num\n"
    assert client.get("/api/users").status_code == 401
    assert client.get("/api/users", headers=analyst_hdr).status_code == 403
    assert client.post("/api/users", json={"email": "x@y.com", "password": "p", "full_name": "X", "role": "Analyst"}, headers=analyst_hdr).status_code == 403
    assert client.get("/api/audit/logs", headers=analyst_hdr).status_code == 403
    assert client.get("/api/admin/system-info", headers=analyst_hdr).status_code == 403
    assert client.get("/api/admin/settings", headers=analyst_hdr).status_code == 403
    assert client.put("/api/admin/settings", json={"platform_title": "Hacked"}, headers=analyst_hdr).status_code == 403
    assert client.get("/api/etl/jobs", headers=analyst_hdr).status_code == 403
    assert client.post("/api/etl/run", json={}, headers=analyst_hdr).status_code == 403
    assert client.post("/api/eligibility/rules", json={"scheme_id": 1}, headers=analyst_hdr).status_code == 403
    assert client.post("/api/datasets/preview", files={"file": ("test.csv", sample_csv, "text/csv")}, headers=analyst_hdr).status_code == 403
    assert client.post("/api/datasets/upload", files={"file": ("test.csv", sample_csv, "text/csv")}, data={"title": "Blocked"}, headers=analyst_hdr).status_code == 403
    assert client.delete("/api/datasets/1", headers=analyst_hdr).status_code == 403

    # 4. Admin CAN preview (with quality checks), upload, update, and delete datasets
    prev = client.post(
        "/api/datasets/preview",
        files={"file": ("test.csv", sample_csv, "text/csv")},
        data={"required_columns": "state_name,district_name,score"},
        headers=admin_hdr,
    )
    assert prev.status_code == 200
    pj = prev.json()
    assert pj["validation_passed"] is True
    assert pj["duplicate_rows"] == 1
    assert pj["invalid_entries"] == 1

    # Missing required column fails validation cleanly
    bad_prev = client.post(
        "/api/datasets/preview",
        files={"file": ("test.csv", sample_csv, "text/csv")},
        data={"required_columns": "state_name,missing_col"},
        headers=admin_hdr,
    )
    assert bad_prev.status_code == 200 and bad_prev.json()["validation_passed"] is False

    up = client.post(
        "/api/datasets/upload",
        files={"file": ("rbac_test.csv", sample_csv, "text/csv")},
        data={"title": "RBAC Test Dataset", "description": "Temp test", "source_name": "QA", "reference_year": "2025-26", "category": "School Education"},
        headers=admin_hdr,
    )
    assert up.status_code == 200
    ds_id = up.json()["id"]
    assert up.json()["version"] == "1.0"

    upd = client.put(
        f"/api/datasets/{ds_id}",
        data={"title": "RBAC Test Dataset Updated", "description": "Replaced file"},
        files={"file": ("rbac_v2.csv", b"state_name,district_name,score\nKerala,Kochi,98\n", "text/csv")},
        headers=admin_hdr,
    )
    assert upd.status_code == 200
    assert upd.json()["version"] == "2.0"
    assert upd.json()["row_count"] == 1

    dele = client.delete(f"/api/datasets/{ds_id}", headers=admin_hdr)
    assert dele.status_code == 200

    # 5. Admin CAN inspect system info, update settings, and manage user roles/status without exposing passwords
    sys_info = client.get("/api/admin/system-info", headers=admin_hdr)
    assert sys_info.status_code == 200
    assert sys_info.json()["counts"]["udise_2025_26_districts"] == 784

    users_list = client.get("/api/users", headers=admin_hdr)
    assert users_list.status_code == 200
    for u in users_list.json():
        assert "password" not in u and "hashed_password" not in u

    new_u = client.post(
        "/api/users",
        json={"email": "temp_rbac@scholarinsight.gov.in", "password": "TempUser@2026", "full_name": "Temp RBAC User", "role": "Analyst", "department": "QA"},
        headers=admin_hdr,
    )
    assert new_u.status_code == 200
    temp_uid = new_u.json()["id"]
    try:
        promoted = client.patch(f"/api/users/{temp_uid}", json={"role": "Admin", "is_active": False}, headers=admin_hdr)
        assert promoted.status_code == 200
        assert promoted.json()["role"] == "Admin" and promoted.json()["is_active"] is False

        # Deactivated user cannot log in
        disabled_login = client.post("/api/auth/login", json={"email": "temp_rbac@scholarinsight.gov.in", "password": "TempUser@2026"})
        assert disabled_login.status_code == 400
    finally:
        temp_obj = db.query(User).filter(User.id == temp_uid).first()
        if temp_obj:
            db.delete(temp_obj)
            db.commit()


def test_primary_dropout_rf_pipeline_residuals_and_oor_warnings(db):
    from backend.app.models.db_models import MLModel
    from backend.app.services.ml_engine import PRIMARY_DROPOUT_FEATURES

    res = MLEngine.train_model(
        db=db,
        task_type="regression",
        algorithm="RandomForest",
        target_variable="dropout_secondary_pct",
        features=PRIMARY_DROPOUT_FEATURES,
        dataset="udise_2025_26",
        test_size=0.2,
        random_state=42,
        hyperparams={"n_estimators": 100},
    )
    assert res["target_variable"] == "dropout_secondary_pct"
    assert res["is_proxy_task"] is False
    assert "mse" in res["metrics"]
    assert "rmse" in res["metrics"]
    assert "mae" in res["metrics"]
    assert "r2_score" in res["metrics"]
    assert "cv_mean_r2" in res["metrics"]
    assert res["n_train"] > 500 and res["n_test"] > 100
    assert len(res["regression_plot"]["samples"]) > 20
    assert "residual" in res["regression_plot"]["samples"][0]

    # Verify stored DB model path is portable relative path
    saved = db.query(MLModel).filter(MLModel.model_name == res["model_name"]).first()
    assert saved is not None
    assert not saved.file_path.startswith("/")

    # Test inference inside range vs out of range
    valid_input = {f: 80.0 for f in PRIMARY_DROPOUT_FEATURES}
    valid_input["overall_ptr"] = 22.0
    valid_input["pvt_enrolment_pct"] = 25.0
    valid_input["govt_enrolment_pct"] = 65.0
    pred_ok = MLEngine.predict(res["model_name"], valid_input)
    assert isinstance(pred_ok["prediction"], float)

    oor_input = dict(valid_input)
    oor_input["overall_ptr"] = 999.0
    pred_oor = MLEngine.predict(res["model_name"], oor_input)
    assert pred_oor["in_distribution"] is False
    assert len(pred_oor["warnings"]) >= 1


def test_stats_ci_covariance_and_eda_missing_profile(db):
    df = get_analysis_dataframe(db, dataset="udise_2025_26")
    st = calculate_descriptive_stats(df, "dropout_secondary_pct")
    assert st["ci_95_low"] < st["mean"] < st["ci_95_high"]
    assert st["standard_error"] > 0

    sc = get_scatter_analysis(df, "transition_middle_to_sec_pct", "dropout_secondary_pct")
    assert "covariance" in sc and isinstance(sc["covariance"], float)

    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)
    r_eda = client.get("/api/eda/profile?dataset=udise_2025_26")
    assert r_eda.status_code == 200
    body = r_eda.json()
    assert body["total_districts"] == 784
    assert len(body["missing_by_column"]) >= 5


def test_etl_encoding_validation_and_cleaned_export(db):
    df = get_analysis_dataframe(db, dataset="udise_2025_26").head(40).copy()
    df.loc[df.index[0], "electricity_pct"] = 125.0  # invalid %
    pipeline = ETLPipeline(df)
    res = pipeline.run_pipeline({
        "dataset_name": "qa_test_udise",
        "remove_duplicates": True,
        "imputation": [{"columns": ["dropout_secondary_pct"], "strategy": "median"}],
        "outliers": [{"columns": ["overall_ptr"], "method": "iqr_clip", "threshold": 1.5}],
        "encoding": {"columns": ["state_name"], "method": "frequency"},
        "scaling": {"columns": ["overall_ptr"], "type": "standard"},
        "save_cleaned": True,
    })
    assert res["rows_before"] == 40 and res["rows_after"] == 40
    assert res["invalid_values_fixed"] >= 1
    assert "state_name_freq" in res["columns"]
    assert "overall_ptr_scaled" in res["columns"]
    assert res["cleaned_file_path"].replace("\\", "/") == "data/processed/cleaned_qa_test_udise.csv"
    import os
    from backend.app.core.config import settings
    cleaned_abs = os.path.join(settings.BASE_DIR, res["cleaned_file_path"])
    assert os.path.exists(cleaned_abs)
    os.remove(cleaned_abs)


def test_eligibility_levels_domicile_and_funding_capacity(db):
    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)

    # Verify Missing Profile Info when UG applicant omits domicile_state (UGC-ISHAN-UDAY)
    r_missing = client.post("/api/eligibility/evaluate", json={
        "annual_family_income_inr": 200000,
        "academic_percentage": 80.0,
        "category": "General",
        "gender": "Female",
        "education_level": "Undergraduate / Postgraduate",
        "domicile_state": None,
        "is_differently_abled": False,
    })
    assert r_missing.status_code == 200
    rows_m = {r["scheme_code"]: r for r in r_missing.json()}
    assert rows_m["UGC-ISHAN-UDAY"]["status"] == "Missing Profile Info"
    assert len(rows_m["UGC-ISHAN-UDAY"]["missing_criteria"]) >= 1
    assert len(rows_m["UGC-ISHAN-UDAY"]["required_documents"]) >= 3
    assert rows_m["UGC-ISHAN-UDAY"]["website_url"].startswith("https://")

    # Pre-Matric applicant should NOT be marked Fully Eligible for Technical Degree scheme (AICTE-PRAGATI-GIRLS)
    r_el = client.post("/api/eligibility/evaluate", json={
        "annual_family_income_inr": 150000,
        "academic_percentage": 80.0,
        "category": "General",
        "gender": "Female",
        "education_level": "Pre-Matric / Secondary (IX-X)",
        "domicile_state": "Maharashtra",
        "is_differently_abled": False,
    })
    assert r_el.status_code == 200
    rows = {r["scheme_code"]: r for r in r_el.json()}
    assert rows["NSP-NMMSS-SCHOOL"]["status"] == "Fully Eligible"
    assert rows["AICTE-PRAGATI-GIRLS"]["status"] != "Fully Eligible"
    assert rows["UGC-ISHAN-UDAY"]["status"] == "Disqualified"

    # Unauthenticated funding simulation must be rejected (401), authenticated Analyst succeeds (200)
    assert client.post("/api/funding/simulate", json={
        "scenario_name": "Blocked Unauth",
        "income_ceiling_inr": 300000,
        "merit_cutoff_pct": 55.0,
        "coverage_rate_pct": 80.0,
        "total_budget_allocated_inr": 1000000000,
        "avg_grant_inr": 20000,
    }).status_code == 401

    tok = client.post("/api/auth/login", json={"email": "analyst@scholarinsight.gov.in", "password": "Analyst@2026"}).json()["access_token"]
    r_fund = client.post(
        "/api/funding/simulate",
        json={
            "scenario_name": "QA Budget Cap Check",
            "income_ceiling_inr": 300000,
            "merit_cutoff_pct": 55.0,
            "coverage_rate_pct": 80.0,
            "total_budget_allocated_inr": 1000000000,  # 100 Cr -> guaranteed deficit
            "avg_grant_inr": 20000,
        },
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r_fund.status_code == 200
    fj = r_fund.json()
    assert fj["is_simulation"] is True
    assert fj["avg_grant_inr"] == 20000.0
    assert fj["is_deficit"] is True
    assert fj["estimated_uncovered_demand_inr"] > 0
    assert fj["estimated_remaining_budget_inr"] == 0.0
    assert fj["funded_beneficiaries_capacity"] == 50000


def test_spa_fallback_routing_and_api_404():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)
    r_spa = client.get("/ml")
    assert r_spa.status_code == 200
    assert "text/html" in r_spa.headers.get("content-type", "")
    r_api_404 = client.get("/api/nonexistent-endpoint")
    assert r_api_404.status_code == 404


def test_gradient_boosting_schema_guard_last_admin_and_upload_etl_explore_flow(db):
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from backend.app.services.ml_engine import PRIMARY_DROPOUT_FEATURES

    client = TestClient(app)
    a_tok = client.post("/api/auth/login", json={"email": "analyst@scholarinsight.gov.in", "password": "Analyst@2026"}).json()["access_token"]
    ad_tok = client.post("/api/auth/login", json={"email": "admin@scholarinsight.gov.in", "password": "Admin@2026"}).json()["access_token"]
    a_hdr = {"Authorization": f"Bearer {a_tok}"}
    ad_hdr = {"Authorization": f"Bearer {ad_tok}"}

    # 1. ML endpoints require auth (401 without token) and enforce dataset schema compatibility
    assert client.post("/api/ml/train", json={"task_type": "regression", "algorithm": "GradientBoosting", "target_variable": "dropout_secondary_pct", "feature_variables": PRIMARY_DROPOUT_FEATURES, "dataset": "udise_2025_26"}).status_code == 401
    r_gb = client.post(
        "/api/ml/train",
        json={
            "task_type": "regression",
            "algorithm": "GradientBoosting",
            "target_variable": "dropout_secondary_pct",
            "feature_variables": PRIMARY_DROPOUT_FEATURES,
            "dataset": "udise_2025_26",
            "hyperparameters": {"n_estimators": 100, "max_depth": 3, "learning_rate": 0.05},
        },
        headers=a_hdr,
    )
    assert r_gb.status_code == 200
    gb_json = r_gb.json()
    assert gb_json["algorithm"] == "GradientBoosting"
    assert "fit_diagnosis" in gb_json and gb_json["fit_diagnosis"]

    # Incompatible dataset prediction rejected cleanly (400)
    r_bad_pred = client.post(
        "/api/ml/predict",
        json={
            "model_name": gb_json["model_name"],
            "input_data": {f: 75.0 for f in PRIMARY_DROPOUT_FEATURES},
            "expected_dataset": "historical_2015_16",
        },
        headers=a_hdr,
    )
    assert r_bad_pred.status_code == 400

    # Valid prediction includes explanation
    r_good_pred = client.post(
        "/api/ml/predict",
        json={
            "model_name": gb_json["model_name"],
            "input_data": {f: 75.0 for f in PRIMARY_DROPOUT_FEATURES},
            "expected_dataset": "udise_2025_26",
        },
        headers=a_hdr,
    )
    assert r_good_pred.status_code == 200
    assert "explanation" in r_good_pred.json()

    # 2. Student's t-test with Levene variance diagnostic & small-n handling
    df_u = get_analysis_dataframe(db, dataset="udise_2025_26")
    st_res = run_hypothesis_test(df_u, {
        "test_type": "student_t_test",
        "feature_x": "dropout_secondary_pct",
        "group_column": "state_name",
        "group1_value": "Kerala",
        "group2_value": "Assam",
        "alpha": 0.05,
    })
    assert "levene_p_value" in st_res["details"]
    assert "Caution: Small sample size" in st_res["interpretation"]

    # 3. Last active Admin protection & export settings enforcement
    users = client.get("/api/users", headers=ad_hdr).json()
    admin_row = next(u for u in users if u["email"] == "admin@scholarinsight.gov.in")
    assert client.patch(f"/api/users/{admin_row['id']}", json={"is_active": False}, headers=ad_hdr).status_code == 400

    # Temporarily disable Analyst exports and verify 403 -> restore
    try:
        assert client.put("/api/admin/settings", json={"allow_analyst_exports": "false"}, headers=ad_hdr).status_code == 200
        assert client.get("/api/reports/csv", headers=a_hdr).status_code == 403
        assert client.get("/api/reports/ml-csv", headers=ad_hdr).status_code == 200
    finally:
        client.put("/api/admin/settings", json={"allow_analyst_exports": "true"}, headers=ad_hdr)

    assert client.get("/api/reports/ml-csv", headers=a_hdr).status_code == 200
    assert client.get("/api/reports/funding-csv", headers=a_hdr).status_code == 200
    assert client.get("/api/reports/etl-csv", headers=a_hdr).status_code == 200

    # 4. Admin Upload -> ETL Preprocess -> Auto-registered Cleaned Dataset -> Explore Data Pagination
    raw_csv = b"state_name,district_name,score\nKerala,Ernakulam,95.0\nKerala,Ernakulam,95.0\nBihar,Patna,\n"
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("e2e_flow.csv", raw_csv, "text/csv")},
        data={"title": "E2E Flow Test", "description": "QA", "source_name": "QA", "reference_year": "2025-26", "category": "QA"},
        headers=ad_hdr,
    )
    assert up.status_code == 200
    up_id = up.json()["id"]
    cleaned_id = None
    try:
        etl = client.post(
            "/api/etl/run",
            json={
                "dataset_id": up_id,
                "remove_duplicates": True,
                "imputation": [{"columns": ["score"], "strategy": "median"}],
                "encoding": {"columns": ["state_name"], "method": "frequency"},
                "scaling": {"columns": ["score"], "type": "standard"},
                "save_cleaned": True,
            },
            headers=ad_hdr,
        )
        assert etl.status_code == 200
        ej = etl.json()
        assert ej["rows_before"] == 3 and ej["rows_after"] == 2
        cleaned_id = ej.get("cleaned_dataset_id")
        assert cleaned_id is not None

        exp = client.get(f"/api/datasets/{cleaned_id}/explore?search=Ernakulam&page=1&page_size=10", headers=a_hdr)
        assert exp.status_code == 200
        assert exp.json()["total_filtered"] == 1
        assert "state_name_freq" in exp.json()["columns"]
    finally:
        if cleaned_id:
            client.delete(f"/api/datasets/{cleaned_id}", headers=ad_hdr)
        client.delete(f"/api/datasets/{up_id}", headers=ad_hdr)


def test_roc_auc_etl_type_conversion_and_scoped_reports():
    import io
    import pandas as pd
    from openpyxl import load_workbook
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from backend.app.services.etl_pipeline import ETLPipeline

    # 1. ETL type_conversions on dirty numeric strings
    dirty_df = pd.DataFrame({
        "state_name": ["Kerala", "Bihar"],
        "score_str": ["95.2%", "1,250 "],
    })
    etl = ETLPipeline(dirty_df)
    res = etl.run_pipeline({
        "dataset_name": "unit_type_check",
        "remove_duplicates": True,
        "type_conversions": {"score_str": "numeric"},
    })
    assert abs(float(etl.df_transformed["score_str"].iloc[0]) - 95.2) < 1e-6
    assert abs(float(etl.df_transformed["score_str"].iloc[1]) - 1250.0) < 1e-6
    assert res["profile_after"]["total_nulls"] == 0

    client = TestClient(app)
    a_tok = client.post("/api/auth/login", json={"email": "analyst@scholarinsight.gov.in", "password": "Analyst@2026"}).json()["access_token"]
    a_hdr = {"Authorization": f"Bearer {a_tok}"}

    # 2. Binary classification returns ROC-AUC
    r_cls = client.post(
        "/api/ml/train",
        json={
            "task_type": "classification",
            "algorithm": "LogisticRegression",
            "target_variable": "is_digital_priority",
            "feature_variables": ["overall_ptr", "govt_school_pct", "dropout_secondary_pct", "library_pct", "playground_pct"],
            "dataset": "udise_2025_26",
        },
        headers=a_hdr,
    )
    assert r_cls.status_code == 200
    cls_metrics = r_cls.json()["metrics"]
    assert cls_metrics.get("roc_auc") is not None
    assert 0.0 <= float(cls_metrics["roc_auc"]) <= 1.0

    # 3. State-scoped CSV, Excel & PDF exports
    r_csv = client.get("/api/reports/csv?dataset=udise_2025_26&state=Maharashtra", headers=a_hdr)
    assert r_csv.status_code == 200
    assert "Maharashtra" in r_csv.text
    assert "Kerala" not in r_csv.text

    r_xlsx = client.get("/api/reports/excel?state=Maharashtra", headers=a_hdr)
    assert r_xlsx.status_code == 200
    wb = load_workbook(io.BytesIO(r_xlsx.content))
    exec_cell = str(wb["Executive Summary"]["A2"].value or "")
    assert "Applied Scope: Maharashtra" in exec_cell
    u_rows = list(wb["UDISE+ 2025-26 Districts"].iter_rows(min_row=2, values_only=True))
    assert len(u_rows) > 0 and all(row[0] == "Maharashtra" for row in u_rows)

    r_pdf = client.get("/api/reports/pdf?state=Maharashtra", headers=a_hdr)
    assert r_pdf.status_code == 200
    assert r_pdf.content.startswith(b"%PDF-")


# ==============================================================================
# NEW FEATURE VERIFICATION TESTS (MODULES 2, 4, 9, 10, 11, 12, 13, 16)
# ==============================================================================


def test_modern_overview_year_and_gov_pvt_breakdown(db):
    res_2425 = get_modern_overview(year="2024-25", db=db)
    school = res_2425["school_education_2025_26"]
    assert school["reference_year"] == "2024-25"
    for key in [
        "schools_govt",
        "schools_govt_aided",
        "schools_pvt_unaided",
        "schools_rural",
        "schools_urban",
        "enrolment_govt",
        "enrolment_govt_aided",
        "enrolment_pvt_unaided",
    ]:
        assert key in school and school[key] is not None
    assert school["schools_govt"] > 0
    assert school["schools_pvt_unaided"] > 0
    assert len(res_2425["state_summary"]) >= 30
    assert "dropout_preparatory_pct" in res_2425["state_summary"][0]
    assert "dropout_middle_pct" in res_2425["state_summary"][0]


def test_etl_standardize_geo_and_combine_datasets(db):
    import os
    from backend.app.api.etl import combine_datasets
    from backend.app.models.db_models import ETLJob, AuditLog

    df = pd.DataFrame({
        "state_name": ["Orissa", "Pondicherry", "Nct Of Delhi", "Maharashtra"],
        "district_name": ["  pune   district ", "kolkata", "patna", "thane"],
        "metric": [10.0, 20.0, 30.0, 40.0],
    })
    etl = ETLPipeline(df)
    etl.standardize_geo_names()
    cleaned = etl.df_transformed
    assert list(cleaned["state_name"]) == ["Odisha", "Puducherry", "Delhi", "Maharashtra"]
    assert cleaned["district_name"].iloc[0] == "Pune District"

    admin = db.query(User).filter(User.role == "Admin").first()
    ds_left = db.query(DatasetRegistry).filter(DatasetRegistry.dataset_key == "aishe_2023_24").first()
    ds_right = db.query(DatasetRegistry).filter(DatasetRegistry.dataset_key == "population_projections_2011_2036").first()
    assert admin is not None and ds_left is not None and ds_right is not None

    combined_id = None
    out_file = None
    out_name = "__pytest_combined_test__"
    try:
        res = combine_datasets(
            {
                "left_dataset_id": ds_left.id,
                "right_dataset_id": ds_right.id,
                "join_key": "state_name",
                "how": "inner",
                "output_name": out_name,
            },
            db=db,
            current_user=admin,
        )
        combined_id = res["combined_dataset_id"]
        out_file = res["file_path"]
        assert res["rows_after"] >= 28
        assert os.path.exists(out_file)
        assert "pop_2026_proj" in res["columns"]
    finally:
        if out_file and os.path.exists(out_file):
            os.remove(out_file)
        if combined_id:
            db.query(DatasetRegistry).filter(DatasetRegistry.id == combined_id).delete()
        db.query(ETLJob).filter(ETLJob.dataset_name == out_name).delete()
        db.query(AuditLog).filter(AuditLog.entity == out_name).delete()
        db.commit()


def test_eligibility_course_and_institution_filtering(db):
    from backend.app.schemas.api_schemas import EligibilityCheckRequest
    from backend.app.api.eligibility import evaluate_eligibility

    restricted_req = EligibilityCheckRequest(
        annual_family_income_inr=200000,
        academic_percentage=75.0,
        category="General",
        gender="Female",
        education_level="Technical / Engineering",
        course_type="General Degree / UG-PG",
        institution_type="Private Unaided School",
    )
    res_restricted = evaluate_eligibility(restricted_req, db=db)
    by_code_r = {r["scheme_code"]: r for r in res_restricted}
    assert "course_focus" in res_restricted[0] and res_restricted[0]["course_focus"]
    assert "application_deadline" in res_restricted[0] and res_restricted[0]["application_deadline"]
    assert len(by_code_r["NSP-NMMSS-SCHOOL"]["blocks"]) > 0
    assert len(by_code_r["AICTE-PRAGATI-GIRLS"]["blocks"]) > 0

    tech_req = EligibilityCheckRequest(
        annual_family_income_inr=200000,
        academic_percentage=75.0,
        category="General",
        gender="Female",
        education_level="Technical / Engineering",
        course_type="Technical / Engineering",
        institution_type="Government / AICTE College",
    )
    res_tech = evaluate_eligibility(tech_req, db=db)
    by_code_t = {r["scheme_code"]: r for r in res_tech}
    assert by_code_t["AICTE-PRAGATI-GIRLS"]["status"] == "Fully Eligible"


def test_scholarship_monitoring_analytics(db):
    from backend.app.api.scholarships import get_scholarship_monitoring_analytics

    res = get_scholarship_monitoring_analytics(db=db)
    assert res["total_schemes"] >= 500
    assert res["central_schemes_count"] >= 100
    assert res["state_schemes_count"] >= 400
    assert len(res["state_coverage"]) >= 36
    assert len(res["historical_policy_comparison"]) >= 4
    assert "PFMS" in res["official_tracking_disclosure"]

    cov_map = {s["state_name"]: s for s in res["state_coverage"]}
    assert cov_map["Assam"]["applicable_central_schemes"] > cov_map["Maharashtra"]["applicable_central_schemes"]
    assert cov_map["Maharashtra"]["state_specific_schemes"] > 0


def test_funding_simulator_scoped_and_pillars(db):
    from backend.app.models.db_models import FundingScenario, AuditLog

    sc_name = "__pytest_mh_scope__"
    try:
        res = FundingSimulator.simulate_scenario(
            db,
            scenario_name=sc_name,
            income_ceiling_inr=250000,
            merit_cutoff_pct=60.0,
            coverage_rate_pct=75.0,
            total_budget_allocated_inr=1000 * 1e7,
            avg_grant_inr=25000,
            target_state="Maharashtra",
            infra_share_pct=30,
            digital_share_pct=20,
            teacher_share_pct=10,
            scholarship_share_pct=40,
        )
        assert res["baseline_comparison"]["scope_label"] == "Maharashtra"
        assert res["sector_allocation"]["student_scholarships"]["share_pct"] == 40.0
        assert res["sector_allocation"]["student_scholarships"]["amount_crores"] == 400.0
        assert len(res["high_priority_districts"]) > 0
        assert all(d["state_name"] == "Maharashtra" for d in res["high_priority_districts"])
    finally:
        db.query(FundingScenario).filter(FundingScenario.scenario_name.in_([sc_name, "Check"])).delete(synchronize_session=False)
        db.query(AuditLog).filter(AuditLog.entity.like(f"%{sc_name}%")).delete(synchronize_session=False)
        db.query(AuditLog).filter(AuditLog.entity.like("%Scenario: Check%")).delete(synchronize_session=False)
        db.commit()


def test_report_pdf_includes_chart(db):
    pdf_buf = ReportGenerator.generate_pdf_report(db, state="Maharashtra")
    pdf_bytes = pdf_buf.getvalue() if hasattr(pdf_buf, "getvalue") else pdf_buf
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 4000


def test_admin_sqlite_backup_and_restore_cycle(db):
    import os
    from fastapi import HTTPException
    from backend.app.api.admin_system import (
        create_database_backup,
        list_database_backups,
        restore_database_backup,
        _safe_backup_path,
        BACKUP_DIR,
    )
    from backend.app.models.db_models import AuditLog

    with pytest.raises(HTTPException):
        _safe_backup_path("../escape.db")

    admin = db.query(User).filter(User.role == "Admin").first()
    assert admin is not None
    backup_file = None
    safety_file = None
    try:
        created = create_database_backup(db=db, current_user=admin)
        backup_file = created["filename"]
        assert backup_file.endswith(".db")
        listed = list_database_backups(current_user=admin)
        assert any(item["filename"] == backup_file for item in listed)

        restored = restore_database_backup(backup_file, db=db, current_user=admin)
        safety_file = restored.get("safety_backup")
        assert restored["restored_from"] == backup_file
        assert safety_file and safety_file.endswith(".db")
    finally:
        for fn in (backup_file, safety_file):
            if fn:
                fp = os.path.join(BACKUP_DIR, fn)
                if os.path.exists(fp):
                    os.remove(fp)
        if backup_file:
            db.query(AuditLog).filter(AuditLog.entity == backup_file).delete()
            db.commit()


def test_imported_state_and_central_schemes_eligibility(db):
    from backend.app.api.scholarships import get_schemes
    from backend.app.api.eligibility import evaluate_eligibility
    from backend.app.schemas.api_schemas import EligibilityCheckRequest

    mh_schemes = get_schemes(category="All", ministry="All", scope="State", state="Maharashtra", search=None, db=db)
    assert len(mh_schemes) >= 15
    assert all(s.scheme_scope == "State" and s.eligible_states == "Maharashtra" for s in mh_schemes)

    central_schemes = get_schemes(category="All", ministry="All", scope="Central", state="All", search=None, db=db)
    assert len(central_schemes) >= 100

    req_mh = EligibilityCheckRequest(
        annual_family_income_inr=180000,
        academic_percentage=72.0,
        category="SC",
        gender="Female",
        education_level="Post-Matric / Higher Secondary & Above",
        domicile_state="Maharashtra",
        course_type="Any",
        institution_type="All",
    )
    eval_res = evaluate_eligibility(req_mh, db=db)
    assert len(eval_res) >= 500
    eligible_mh_state = [r for r in eval_res if r["scheme_scope"] == "State" and r["eligible_states"] == "Maharashtra" and r["status"] == "Fully Eligible"]
    assert len(eligible_mh_state) >= 1
    disq_other_states = [r for r in eval_res if r["scheme_scope"] == "State" and r["eligible_states"] == "Rajasthan"]
    assert len(disq_other_states) >= 1 and all(r["status"] == "Disqualified" for r in disq_other_states)


def test_data_sources_reports_and_ml_models_integrity(db):
    import openpyxl
    from backend.app.api.ml import get_saved_models

    # 1. Verify Data Sources provenance registry includes newly added dataset
    ds_res = get_data_sources(db=db)
    keys = {d["dataset_key"] for d in ds_res["datasets"]}
    assert "india_scholarships_myscheme" in keys
    assert ds_res["database_tables"]["scholarship_schemes"] >= 500
    assert any(d["dataset_key"] == "india_scholarships_myscheme" for d in ds_res["db_registry"])

    # 2. Verify Excel & PDF reports include Central + State scope accurately
    xlsx_buf = ReportGenerator.generate_excel_summary(db, state="Maharashtra")
    wb = openpyxl.load_workbook(xlsx_buf)
    ws_sch = wb["Scholarship Directory"]
    headers = [cell.value for cell in ws_sch[1]]
    assert "Scope" in headers and "Eligible States / UT" in headers
    assert ws_sch.max_row >= 500

    # 3. Verify all saved ML models load and execute live inference cleanly
    saved = get_saved_models(db=db)
    assert len(saved) >= 8
    for m in saved:
        feats = {f: 65.0 for f in m["features_used"]}
        pred = MLEngine.predict(m["model_name"], feats, expected_dataset=m["dataset"])
        assert "prediction" in pred and pred["model_name"] == m["model_name"]




