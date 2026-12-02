import numpy as np
import pandas as pd
from scipy import stats
from sqlalchemy.orm import Session
from backend.app.models.db_models import District, State, UdiseDistrict2025

NUMERICAL_FEATURES = [
    "overall_literacy", "female_literacy", "male_literacy", "gender_parity_index",
    "population", "urban_pop_pct", "sc_pop_pct", "st_pop_pct", "sex_ratio",
    "total_schools", "schools_with_water_pct", "schools_with_electricity_pct",
    "schools_with_girls_toilet_pct", "schools_with_computer_pct", "pupil_teacher_ratio",
    "estimated_household_income_annual", "composite_educational_index",
    "dropout_risk_index", "scholarship_demand_potential_inr"
]

MODERN_NUMERICAL_FEATURES = [
    "total_schools", "total_students", "total_teachers",
    "govt_school_pct", "govt_enrolment_pct", "pvt_enrolment_pct",
    "sc_enrolment_pct", "st_enrolment_pct",
    "overall_ptr", "ptr_foundational", "ptr_preparatory", "ptr_middle", "ptr_secondary",
    "electricity_pct", "drinking_water_pct", "girls_toilet_pct", "computer_pct",
    "internet_pct", "smart_classroom_func_pct", "library_pct", "playground_pct",
    "infrastructure_composite_pct", "digital_readiness_pct",
    "dropout_preparatory_pct", "dropout_middle_pct", "dropout_secondary_pct",
    "transition_prep_to_middle_pct", "transition_middle_to_sec_pct", "pgi_score"
]


def get_udise_2025_dataframe(db: Session, state_name: str = None) -> pd.DataFrame:
    query = db.query(UdiseDistrict2025)
    if state_name and state_name != "All":
        query = query.filter(UdiseDistrict2025.state_name == state_name)
    districts = query.all()
    if not districts:
        return pd.DataFrame()

    records = []
    for d in districts:
        rec = {col: getattr(d, col) for col in MODERN_NUMERICAL_FEATURES}
        rec.update({
            "id": d.id,
            "udise_district_code": d.udise_district_code,
            "name": d.district_name,
            "state_name": d.state_name,
            "cluster_id": d.cluster_id,
            "cluster_label": d.cluster_label,
            "is_anomaly": d.is_anomaly,
            "pgi_grade": d.pgi_grade,
        })
        records.append(rec)
    return pd.DataFrame(records)


def get_analysis_dataframe(db: Session, state_name: str = "All", dataset: str = "historical_2015_16") -> pd.DataFrame:
    if dataset == "udise_2025_26":
        return get_udise_2025_dataframe(db, state_name=state_name)
    return get_districts_dataframe(db, state_name=state_name)

def get_districts_dataframe(db: Session, state_name: str = None) -> pd.DataFrame:
    query = db.query(District)
    if state_name and state_name != "All":
        query = query.filter(District.state_name == state_name)
    districts = query.all()
    if not districts:
        return pd.DataFrame()
    
    records = []
    for d in districts:
        records.append({
            "id": d.id,
            "district_code": d.district_code,
            "name": d.name,
            "state_name": d.state_name,
            "population": d.population,
            "population_0_6": d.population_0_6,
            "urban_pop_pct": d.urban_pop_pct,
            "sc_pop_pct": d.sc_pop_pct,
            "st_pop_pct": d.st_pop_pct,
            "sex_ratio": d.sex_ratio,
            "area_sqkm": d.area_sqkm,
            "overall_literacy": d.overall_literacy,
            "female_literacy": d.female_literacy,
            "male_literacy": d.male_literacy,
            "gender_parity_index": d.gender_parity_index,
            "total_schools": d.total_schools,
            "govt_schools": d.govt_schools,
            "private_schools": d.private_schools,
            "schools_with_water_pct": d.schools_with_water_pct,
            "schools_with_electricity_pct": d.schools_with_electricity_pct,
            "schools_with_girls_toilet_pct": d.schools_with_girls_toilet_pct,
            "schools_with_computer_pct": d.schools_with_computer_pct,
            "pupil_teacher_ratio": d.pupil_teacher_ratio,
            "estimated_household_income_annual": d.estimated_household_income_annual,
            "composite_educational_index": d.composite_educational_index,
            "dropout_risk_index": d.dropout_risk_index,
            "scholarship_demand_potential_inr": d.scholarship_demand_potential_inr,
            "cluster_id": d.cluster_id,
            "cluster_label": d.cluster_label,
            "is_anomaly": d.is_anomaly,
            "anomaly_severity": d.anomaly_severity
        })
    return pd.DataFrame(records)

def calculate_descriptive_stats(df: pd.DataFrame, feature: str) -> dict:
    if feature not in df.columns or df[feature].dropna().empty:
        raise ValueError(f"Feature '{feature}' not found or empty.")
    
    series = df[feature].dropna()
    values = series.values
    
    q1 = float(np.percentile(values, 25))
    median = float(np.percentile(values, 50))
    q3 = float(np.percentile(values, 75))
    iqr = q3 - q1
    
    mode_res = stats.mode(values, keepdims=True)
    mode_val = float(mode_res.mode[0]) if len(mode_res.mode) > 0 else median
    n = int(len(values))
    mean_val = float(np.mean(values))
    std_val = float(np.std(values, ddof=1)) if n > 1 else 0.0
    var_val = float(np.var(values, ddof=1)) if n > 1 else 0.0
    se_val = float(std_val / np.sqrt(n)) if n > 1 else 0.0
    if n > 1 and se_val > 0:
        ci_low, ci_high = stats.t.interval(0.95, df=n - 1, loc=mean_val, scale=se_val)
    else:
        ci_low, ci_high = mean_val, mean_val

    return {
        "feature": feature,
        "count": n,
        "mean": round(mean_val, 2),
        "median": round(median, 2),
        "mode": round(mode_val, 2),
        "min": round(float(np.min(values)), 2),
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "max": round(float(np.max(values)), 2),
        "iqr": round(iqr, 2),
        "variance": round(var_val, 2),
        "std_dev": round(std_val, 2),
        "standard_error": round(se_val, 3),
        "ci_95_low": round(float(ci_low), 2),
        "ci_95_high": round(float(ci_high), 2),
        "skewness": round(float(stats.skew(values)), 3) if n > 2 else 0.0,
        "kurtosis": round(float(stats.kurtosis(values)), 3) if n > 3 else 0.0
    }

def get_histogram_with_kde(df: pd.DataFrame, feature: str, n_bins: int = 25) -> dict:
    if feature not in df.columns or df[feature].dropna().empty:
        raise ValueError(f"Feature '{feature}' not found or empty.")
    
    series = df[feature].dropna()
    values = series.values
    
    counts, bin_edges = np.histogram(values, bins=n_bins)
    
    # Kernel Density Estimation (Gaussian KDE)
    kde_curve = []
    try:
        kde = stats.gaussian_kde(values)
        x_grid = np.linspace(values.min(), values.max(), 100)
        y_kde = kde(x_grid)
        # Scale KDE density to match histogram area
        bin_width = bin_edges[1] - bin_edges[0]
        total_count = len(values)
        y_scaled = y_kde * total_count * bin_width
        
        for x, y in zip(x_grid, y_scaled):
            kde_curve.append({"x": round(float(x), 2), "y": round(float(y), 2)})
    except Exception:
        kde_curve = []

    return {
        "feature": feature,
        "bins": [round(float(b), 2) for b in bin_edges],
        "counts": [int(c) for c in counts],
        "density_curve": kde_curve,
        "stats": calculate_descriptive_stats(df, feature)
    }

def get_box_plot_stats(df: pd.DataFrame, feature: str, group_by: str = None, single_label: str = "National") -> dict:
    if feature not in df.columns or df[feature].dropna().empty:
        raise ValueError(f"Feature '{feature}' not found or empty.")
    
    series_list = []
    
    if group_by and group_by in df.columns:
        # Top 12 groups by count
        top_groups = df[group_by].value_counts().head(12).index.tolist()
        for grp in top_groups:
            sub = df[df[group_by] == grp][feature].dropna().values
            if len(sub) < 3:
                continue
            q1 = float(np.percentile(sub, 25))
            med = float(np.percentile(sub, 50))
            q3 = float(np.percentile(sub, 75))
            iqr = q3 - q1
            low_whisker = float(max(sub.min(), q1 - 1.5 * iqr))
            high_whisker = float(min(sub.max(), q3 + 1.5 * iqr))
            outliers = [round(float(x), 2) for x in sub if x < low_whisker or x > high_whisker]
            
            series_list.append({
                "group": str(grp),
                "count": len(sub),
                "min": round(float(sub.min()), 2),
                "q1": round(q1, 2),
                "median": round(med, 2),
                "q3": round(q3, 2),
                "max": round(float(sub.max()), 2),
                "iqr": round(iqr, 2),
                "low_whisker": round(low_whisker, 2),
                "high_whisker": round(high_whisker, 2),
                "outliers": outliers
            })
    else:
        values = df[feature].dropna().values
        q1 = float(np.percentile(values, 25))
        med = float(np.percentile(values, 50))
        q3 = float(np.percentile(values, 75))
        iqr = q3 - q1
        low_whisker = float(max(values.min(), q1 - 1.5 * iqr))
        high_whisker = float(min(values.max(), q3 + 1.5 * iqr))
        outliers = [round(float(x), 2) for x in values if x < low_whisker or x > high_whisker]
        
        series_list.append({
            "group": single_label or "National",
            "count": len(values),
            "min": round(float(values.min()), 2),
            "q1": round(q1, 2),
            "median": round(med, 2),
            "q3": round(q3, 2),
            "max": round(float(values.max()), 2),
            "iqr": round(iqr, 2),
            "low_whisker": round(low_whisker, 2),
            "high_whisker": round(high_whisker, 2),
            "outliers": outliers
        })

    return {
        "feature": feature,
        "group_by": group_by,
        "series": series_list
    }


def get_scatter_analysis(df: pd.DataFrame, x_feature: str, y_feature: str) -> dict:
    if x_feature not in df.columns or y_feature not in df.columns:
        raise ValueError(f"Features '{x_feature}' or '{y_feature}' not found.")

    sub = df[["name", "state_name", "cluster_label", x_feature, y_feature]].dropna()
    if len(sub) < 3:
        raise ValueError("Insufficient non-null paired observations for scatter analysis.")

    x_vals = sub[x_feature].astype(float).values
    y_vals = sub[y_feature].astype(float).values

    r_val, p_val = stats.pearsonr(x_vals, y_vals)
    r_val = 0.0 if np.isnan(r_val) else float(r_val)
    p_val = 1.0 if np.isnan(p_val) else float(p_val)
    cov_val = float(np.cov(x_vals, y_vals, ddof=1)[0, 1]) if len(sub) > 1 else 0.0
    cov_val = 0.0 if np.isnan(cov_val) else cov_val

    # Only compute and expose OLS trendline when statistically justified (p < 0.05 and |r| >= 0.20)
    show_trendline = bool(len(sub) >= 5 and p_val < 0.05 and abs(r_val) >= 0.20 and np.std(x_vals) > 0)
    trendline = None
    if show_trendline:
        slope, intercept = np.polyfit(x_vals, y_vals, 1)
        x_min, x_max = float(np.min(x_vals)), float(np.max(x_vals))
        trendline = {
            "slope": round(float(slope), 4),
            "intercept": round(float(intercept), 4),
            "r_squared": round(float(r_val ** 2), 4),
            "x": [round(x_min, 2), round(x_max, 2)],
            "y": [round(float(slope * x_min + intercept), 2), round(float(slope * x_max + intercept), 2)],
        }

    strength = "strong" if abs(r_val) >= 0.6 else "moderate" if abs(r_val) >= 0.35 else "weak"
    direction = "positive" if r_val > 0 else "negative"
    x_lbl = x_feature.replace("_", " ")
    y_lbl = y_feature.replace("_", " ")
    if show_trendline:
        interpretation = (
            f"Observed a statistically significant {strength} {direction} linear association "
            f"(r = {r_val:.3f}, R² = {r_val**2:.3f}, covariance = {cov_val:.2f}, p = {p_val:.2e}) between {x_lbl} and {y_lbl} across {len(sub)} districts. "
            f"Correlation indicates statistical association only, not causal proof."
        )
    else:
        interpretation = (
            f"Weak or statistically non-significant linear correlation (r = {r_val:.3f}, covariance = {cov_val:.2f}, p = {p_val:.3f}) "
            f"between {x_lbl} and {y_lbl} across {len(sub)} districts; linear trendline omitted."
        )

    points = [
        {
            "name": str(row["name"]),
            "state_name": str(row["state_name"]),
            "cluster_label": str(row["cluster_label"] or "Unassigned"),
            "x": round(float(row[x_feature]), 2),
            "y": round(float(row[y_feature]), 2),
        }
        for _, row in sub.iterrows()
    ]

    return {
        "x_feature": x_feature,
        "y_feature": y_feature,
        "count": len(points),
        "pearson_r": round(r_val, 4),
        "covariance": round(cov_val, 4),
        "p_value": round(p_val, 6),
        "show_trendline": show_trendline,
        "trendline": trendline,
        "interpretation": interpretation,
        "points": points,
    }

def get_correlation_matrix(df: pd.DataFrame, features: list = None) -> dict:
    if features:
        selected = [f for f in features if f in df.columns]
    elif "infrastructure_composite_pct" in df.columns and "overall_literacy" not in df.columns:
        selected = [
            f for f in [
                "infrastructure_composite_pct", "digital_readiness_pct",
                "electricity_pct", "computer_pct", "internet_pct", "smart_classroom_func_pct",
                "overall_ptr", "govt_enrolment_pct", "dropout_secondary_pct",
                "transition_middle_to_sec_pct", "pgi_score", "sc_enrolment_pct", "st_enrolment_pct"
            ] if f in df.columns
        ]
    else:
        selected = [f for f in NUMERICAL_FEATURES if f in df.columns]
    if len(selected) < 2:
        selected = [
            c for c in df.select_dtypes(include=[np.number]).columns
            if c not in ("id", "cluster_id")
        ][:10]
    
    corr_df = df[selected].corr(method="pearson").round(3).fillna(0.0)
    matrix = []
    for f1 in selected:
        row = [float(corr_df.loc[f1, f2]) for f2 in selected]
        matrix.append(row)
        
    return {
        "features": selected,
        "matrix": matrix
    }

def run_hypothesis_test(df: pd.DataFrame, req: dict) -> dict:
    test_type = req.get("test_type", "two_sample_t_test")
    feat_x = req.get("feature_x")
    feat_y = req.get("feature_y")
    group_col = req.get("group_column", "state_name")
    g1_val = req.get("group1_value")
    g2_val = req.get("group2_value")
    alpha = float(req.get("alpha", 0.05))

    if test_type in ("two_sample_t_test", "student_t_test"):
        if not g1_val or not g2_val:
            top2 = df[group_col].value_counts().head(2).index.tolist()
            g1_val, g2_val = top2[0], top2[1]

        data1 = df[df[group_col] == g1_val][feat_x].dropna().values
        data2 = df[df[group_col] == g2_val][feat_x].dropna().values

        if len(data1) < 2 or len(data2) < 2:
            raise ValueError(f"Insufficient samples for groups {g1_val} (n={len(data1)}) and {g2_val} (n={len(data2)}).")

        _, lev_p = stats.levene(data1, data2)
        equal_var = (test_type == "student_t_test")
        t_stat, p_val = stats.ttest_ind(data1, data2, equal_var=equal_var)
        is_sig = bool(p_val < alpha)

        null_hyp = f"H₀: The mean {feat_x} of {g1_val} is equal to the mean {feat_x} of {g2_val} (μ₁ = μ₂)."
        alt_hyp = f"H₁: The mean {feat_x} of {g1_val} differs significantly from {g2_val} (μ₁ ≠ μ₂)."

        m1, m2 = float(np.mean(data1)), float(np.mean(data2))
        s1, s2 = float(np.std(data1, ddof=1)), float(np.std(data2, ddof=1))

        small_n_note = (
            f" Caution: Small sample size in at least one group (n₁={len(data1)}, n₂={len(data2)} < 30); parametric normality assumption is less robust."
            if (len(data1) < 30 or len(data2) < 30)
            else ""
        )
        var_note = (
            f" Levene's test p={lev_p:.4f} indicates unequal variances; Welch's t-test is recommended over pooled Student's t-test."
            if (equal_var and lev_p < 0.05)
            else ""
        )

        if is_sig:
            conclusion = f"Reject Null Hypothesis (p = {p_val:.5f} < {alpha}). Statistically significant difference in {feat_x} between {g1_val} (mean={m1:.2f}) and {g2_val} (mean={m2:.2f}). Association does not establish causation."
        else:
            conclusion = f"Fail to Reject Null Hypothesis (p = {p_val:.5f} >= {alpha}). Insufficient statistical evidence to indicate a difference in {feat_x} between {g1_val} (mean={m1:.2f}) and {g2_val} (mean={m2:.2f})."

        return {
            "test_type": "Student's Independent t-test (Equal Variance)" if equal_var else "Two-Sample Welch's t-test",
            "null_hypothesis": null_hyp,
            "alternative_hypothesis": alt_hyp,
            "test_statistic": round(float(t_stat), 4),
            "p_value": round(float(p_val), 5),
            "degrees_of_freedom": round(float(len(data1) + len(data2) - 2), 1),
            "alpha": alpha,
            "is_significant": is_sig,
            "conclusion": conclusion,
            "interpretation": (
                f"Group 1 ({g1_val}): N={len(data1)}, Mean={m1:.2f}, SD={s1:.2f}. "
                f"Group 2 ({g2_val}): N={len(data2)}, Mean={m2:.2f}, SD={s2:.2f}.{small_n_note}{var_note}"
            ),
            "details": {
                "group1": {"name": g1_val, "n": len(data1), "mean": round(m1, 2), "std": round(s1, 2)},
                "group2": {"name": g2_val, "n": len(data2), "mean": round(m2, 2), "std": round(s2, 2)},
                "levene_p_value": round(float(lev_p), 5),
            }
        }

    elif test_type == "one_way_anova":
        # ANOVA across multiple clusters or zones
        group_col = group_col if group_col in df.columns else "cluster_label"
        groups = [sub[feat_x].dropna().values for _, sub in df.groupby(group_col) if len(sub[feat_x].dropna()) >= 5]
        
        if len(groups) < 2:
            raise ValueError(f"Need at least 2 distinct groups with sufficient sample size in '{group_col}'.")
            
        f_stat, p_val = stats.f_oneway(*groups)
        is_sig = bool(p_val < alpha)
        
        null_hyp = f"H₀: All group means of {feat_x} across {group_col} categories are equal (μ₁ = μ₂ = ... = μₖ)."
        alt_hyp = f"H₁: At least one group mean of {feat_x} is significantly different from the others."
        
        if is_sig:
            conclusion = f"Reject Null Hypothesis (F = {f_stat:.4f}, p = {p_val:.5e} < {alpha}). There is a statistically significant variance in {feat_x} across the groups."
        else:
            conclusion = f"Fail to Reject Null Hypothesis (F = {f_stat:.4f}, p = {p_val:.5f} >= {alpha}). No significant difference found across groups."

        return {
            "test_type": "One-Way Analysis of Variance (ANOVA)",
            "null_hypothesis": null_hyp,
            "alternative_hypothesis": alt_hyp,
            "test_statistic": round(float(f_stat), 4),
            "p_value": round(float(p_val), 6),
            "degrees_of_freedom": float(len(groups) - 1),
            "alpha": alpha,
            "is_significant": is_sig,
            "conclusion": conclusion,
            "interpretation": f"Evaluated variation among {len(groups)} distinct groups under '{group_col}'.",
            "details": {"num_groups": len(groups)}
        }

    elif test_type == "chi_square":
        # Chi-Square Test of Independence between two categorical attributes
        cat1 = "cluster_label"
        # Discretize feat_x into Low, Medium, High
        df_temp = df.copy()
        df_temp["binned_feature"] = pd.qcut(df_temp[feat_x], q=3, labels=["Low", "Medium", "High"])
        contingency = pd.crosstab(df_temp[cat1], df_temp["binned_feature"])
        
        chi2, p_val, dof, _ = stats.chi2_contingency(contingency)
        is_sig = bool(p_val < alpha)

        null_hyp = f"H₀: {cat1} and {feat_x} distribution are statistically independent."
        alt_hyp = f"H₁: {cat1} and {feat_x} distribution are dependent (significantly associated)."
        
        if is_sig:
            conclusion = f"Reject Null Hypothesis (χ² = {chi2:.2f}, df = {dof}, p = {p_val:.5e} < {alpha}). Significant association between {cat1} and {feat_x} levels."
        else:
            conclusion = f"Fail to Reject Null Hypothesis (p = {p_val:.5f} >= {alpha}). Variables appear independent."

        return {
            "test_type": "Pearson's Chi-Square Test of Independence",
            "null_hypothesis": null_hyp,
            "alternative_hypothesis": alt_hyp,
            "test_statistic": round(float(chi2), 4),
            "p_value": round(float(p_val), 6),
            "degrees_of_freedom": float(dof),
            "alpha": alpha,
            "is_significant": is_sig,
            "conclusion": conclusion,
            "interpretation": f"Contingency matrix size: {contingency.shape[0]}x{contingency.shape[1]}.",
            "details": {"contingency_table": contingency.to_dict()}
        }

    else:
        raise ValueError(f"Unsupported hypothesis test type: {test_type}")

