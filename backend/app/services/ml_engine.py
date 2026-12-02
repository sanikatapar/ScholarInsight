import os
import math
import datetime
import numpy as np
import pandas as pd
import joblib
from typing import Dict, Any, List, Optional
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    confusion_matrix, mean_absolute_error, mean_squared_error, r2_score
)
from sklearn.linear_model import LogisticRegression, LinearRegression, Ridge
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingRegressor
from sklearn.neighbors import KNeighborsClassifier
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.db_models import MLModel, AuditLog
from backend.app.services.stats_engine import get_analysis_dataframe


PRIMARY_DROPOUT_FEATURES = [
    "electricity_pct",
    "drinking_water_pct",
    "girls_toilet_pct",
    "computer_pct",
    "internet_pct",
    "overall_ptr",
    "transition_middle_to_sec_pct",
    "govt_enrolment_pct",
    "pvt_enrolment_pct",
    "library_pct",
    "playground_pct",
    "smart_classroom_func_pct",
]

TASK_METADATA: Dict[str, Dict[str, Any]] = {
    "dropout_secondary_pct": {
        "is_primary": True,
        "is_proxy_task": False,
        "dataset": "udise_2025_26",
        "task_note": (
            "Primary supervised task trained directly on observed UDISE+ 2025–26 district secondary "
            "dropout rates using school infrastructure, PTR, transition, and enrolment mix features."
        ),
    },
    "overall_literacy": {
        "is_primary": False,
        "is_proxy_task": False,
        "dataset": "historical_2015_16",
        "task_note": (
            "Observed Census 2011 district overall literacy rate prediction using urban share and "
            "U-DISE school facility indicators (male/female sub-literacies excluded to prevent leakage)."
        ),
    },
    "pgi_score": {
        "is_primary": False,
        "is_proxy_task": True,
        "dataset": "udise_2025_26",
        "task_note": (
            "Proxy/composite index task: PGI-D combines multiple domain indicators. Derived composite "
            "scores (infrastructure_composite_pct, digital_readiness_pct) are excluded to reduce overlap."
        ),
    },
    "is_digital_priority": {
        "is_primary": False,
        "is_proxy_task": True,
        "dataset": "udise_2025_26",
        "task_note": (
            "Formula-derived tier (bottom 30% infrastructure composite). Direct infrastructure sub-indicators "
            "are stripped from input features to prevent deterministic target leakage."
        ),
    },
    "is_high_need": {
        "is_primary": False,
        "is_proxy_task": True,
        "dataset": "historical_2015_16",
        "task_note": (
            "Formula-derived tier (bottom 30% Composite Educational Index). composite_educational_index "
            "is stripped from inputs to prevent target leakage."
        ),
    },
    "composite_educational_index": {
        "is_primary": False,
        "is_proxy_task": True,
        "dataset": "historical_2015_16",
        "task_note": (
            "Proxy composite score: reflects linear/tree weighting of underlying Census & U-DISE metrics "
            "rather than an independent real-world outcome."
        ),
    },
}


def _resolve_model_path(stored_path: str) -> str:
    if not stored_path:
        return ""
    if os.path.isabs(stored_path):
        return stored_path
    return os.path.join(settings.BASE_DIR, stored_path)


class MLEngine:
    @staticmethod
    def get_supported_tasks():
        return [
            {
                "dataset": "udise_2025_26",
                "task_type": "regression",
                "is_primary": True,
                "is_proxy_task": False,
                "name": "UDISE+ 2025–26 Secondary School Dropout Rate Estimation (Primary RF)",
                "description": (
                    "Primary ML model: estimate district-level Secondary School Dropout Rate (%) across 784 "
                    "districts using school infrastructure, utilities, digital access, PTR, transition rates, and enrolment mix."
                ),
                "task_note": TASK_METADATA["dropout_secondary_pct"]["task_note"],
                "target_variable": "dropout_secondary_pct",
                "default_features": PRIMARY_DROPOUT_FEATURES,
                "algorithms": ["RandomForest", "GradientBoosting", "Ridge", "LinearRegression", "DecisionTree"],
            },
            {
                "dataset": "udise_2025_26",
                "task_type": "classification",
                "is_primary": False,
                "is_proxy_task": True,
                "name": "UDISE+ 2025–26 Digital & Infrastructure Priority Classification (Proxy)",
                "description": (
                    "Identify districts in the bottom 30% infrastructure readiness tier using non-composite "
                    "school management, PTR, dropout, library, playground, and social enrolment features."
                ),
                "task_note": TASK_METADATA["is_digital_priority"]["task_note"],
                "target_variable": "is_digital_priority",
                "algorithms": ["RandomForest", "LogisticRegression", "DecisionTree", "KNN"],
            },
            {
                "dataset": "udise_2025_26",
                "task_type": "regression",
                "is_primary": False,
                "is_proxy_task": True,
                "name": "UDISE+ 2025–26 District PGI-D Score Modeling (Composite Proxy)",
                "description": (
                    "Model district-level Performance Grading Index (PGI-D) score across UDISE+ 2025–26 districts "
                    "while stripping derived composite columns."
                ),
                "task_note": TASK_METADATA["pgi_score"]["task_note"],
                "target_variable": "pgi_score",
                "algorithms": ["RandomForest", "GradientBoosting", "Ridge", "LinearRegression", "DecisionTree"],
            },
            {
                "dataset": "historical_2015_16",
                "task_type": "classification",
                "is_primary": False,
                "is_proxy_task": True,
                "name": "District Educational Need Classification (Historical Proxy)",
                "description": (
                    "Classify bottom 30% need tier vs. standard coverage (Census 2011 + U-DISE 2015–16 baseline)."
                ),
                "task_note": TASK_METADATA["is_high_need"]["task_note"],
                "target_variable": "is_high_need",
                "algorithms": ["RandomForest", "LogisticRegression", "DecisionTree", "KNN"],
            },
            {
                "dataset": "historical_2015_16",
                "task_type": "regression",
                "is_primary": False,
                "is_proxy_task": False,
                "name": "District Overall Literacy Rate Estimation (Census 2011 Baseline)",
                "description": (
                    "Estimate Census 2011 overall district literacy rate from urbanization and baseline U-DISE school facilities."
                ),
                "task_note": TASK_METADATA["overall_literacy"]["task_note"],
                "target_variable": "overall_literacy",
                "algorithms": ["RandomForest", "GradientBoosting", "Ridge", "LinearRegression"],
            },
            {
                "dataset": "historical_2015_16",
                "task_type": "regression",
                "is_primary": False,
                "is_proxy_task": True,
                "name": "Composite Educational Index Decomposition (Historical Proxy)",
                "description": (
                    "Decompose historical Composite Educational Index across demographic and baseline facility metrics."
                ),
                "task_note": TASK_METADATA["composite_educational_index"]["task_note"],
                "target_variable": "composite_educational_index",
                "algorithms": ["LinearRegression", "Ridge", "DecisionTree", "RandomForest", "GradientBoosting"],
            },
        ]

    @staticmethod
    def train_model(
        db: Session,
        task_type: str,
        algorithm: str,
        target_variable: str,
        features: List[str],
        dataset: str = "historical_2015_16",
        test_size: float = 0.2,
        random_state: int = 42,
        hyperparams: Optional[Dict[str, Any]] = None,
        user_email: str = "analyst@scholarinsight.gov.in"
    ) -> Dict[str, Any]:
        """Train a leak-free Pipeline (Imputer + StandardScaler + Estimator) with strict train/test separation."""
        df = get_analysis_dataframe(db, dataset=dataset)
        if df.empty:
            raise ValueError(f"Dataset '{dataset}' is empty. Cannot train model.")

        # Target resolution / validation
        if task_type == "classification":
            if target_variable == "is_high_need":
                if "composite_educational_index" not in df.columns:
                    raise ValueError("Selected dataset does not contain 'composite_educational_index' required for 'is_high_need'.")
                cutoff = df["composite_educational_index"].quantile(0.30)
                df["is_high_need"] = (df["composite_educational_index"] <= cutoff).astype(int)
            elif target_variable == "is_digital_priority":
                if "infrastructure_composite_pct" not in df.columns:
                    raise ValueError("Selected dataset does not contain 'infrastructure_composite_pct' required for 'is_digital_priority'.")
                cutoff = df["infrastructure_composite_pct"].quantile(0.30)
                df["is_digital_priority"] = (df["infrastructure_composite_pct"] <= cutoff).astype(int)
            elif target_variable not in df.columns:
                raise ValueError(f"Target variable '{target_variable}' not found in dataset '{dataset}'.")
        else:
            if target_variable not in df.columns:
                raise ValueError(f"Target variable '{target_variable}' not found in dataset '{dataset}'.")

        # Strict target-leakage removal
        valid_features = list(dict.fromkeys([f for f in features if f in df.columns and f != target_variable]))

        if target_variable == "is_high_need":
            for leak_col in ("composite_educational_index", "dropout_risk_index"):
                if leak_col in valid_features:
                    valid_features.remove(leak_col)
        elif target_variable == "composite_educational_index" and "is_high_need" in valid_features:
            valid_features.remove("is_high_need")
        elif target_variable == "is_digital_priority":
            leaking = {
                "infrastructure_composite_pct", "digital_readiness_pct",
                "electricity_pct", "drinking_water_pct", "girls_toilet_pct",
                "computer_pct", "internet_pct", "smart_classroom_func_pct",
            }
            valid_features = [f for f in valid_features if f not in leaking]
        elif target_variable == "pgi_score":
            for leak_col in ("infrastructure_composite_pct", "digital_readiness_pct"):
                if leak_col in valid_features:
                    valid_features.remove(leak_col)
        elif target_variable == "overall_literacy":
            for leak_col in ("female_literacy", "male_literacy", "gender_parity_index", "composite_educational_index"):
                if leak_col in valid_features:
                    valid_features.remove(leak_col)

        if not valid_features:
            raise ValueError("No valid feature columns provided after excluding target and leakage-prone derived columns.")

        clean_df = df.dropna(subset=[target_variable]).copy()
        if len(clean_df) < 20:
            raise ValueError(f"Insufficient valid target rows ({len(clean_df)}) to train and evaluate model reliably.")

        X_df = clean_df[valid_features].apply(pd.to_numeric, errors="coerce")
        missing_imputed_count = int(X_df.isna().sum().sum())
        y = clean_df[target_variable].values

        # Reproducible train/test split (stratify for classification when both classes exist)
        stratify_arr = y if (task_type == "classification" and len(np.unique(y)) > 1) else None
        X_train, X_test, y_train, y_test = train_test_split(
            X_df.values, y, test_size=test_size, random_state=random_state, stratify=stratify_arr
        )

        # Training-set range metadata for out-of-distribution prediction checks (computed strictly on X_train)
        feature_ranges: Dict[str, Dict[str, float]] = {}
        for idx, feat in enumerate(valid_features):
            col_tr = pd.Series(X_train[:, idx]).dropna()
            if not col_tr.empty:
                feature_ranges[feat] = {
                    "min": round(float(col_tr.min()), 4),
                    "max": round(float(col_tr.max()), 4),
                    "mean": round(float(col_tr.mean()), 4),
                    "median": round(float(col_tr.median()), 4),
                }

        # Instantiate estimator (regularized tree defaults prevent overfitting on district-level N~784)
        hyperparams = dict(hyperparams or {})
        if task_type == "classification":
            if algorithm == "LogisticRegression":
                c_val = float(hyperparams.get("C", 1.0))
                estimator = LogisticRegression(C=c_val, max_iter=1000, random_state=random_state)
            elif algorithm == "DecisionTree":
                max_depth = int(hyperparams.get("max_depth", 5))
                min_leaf = int(hyperparams.get("min_samples_leaf", 3))
                estimator = DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_leaf, random_state=random_state)
            elif algorithm == "RandomForest":
                n_estimators = int(hyperparams.get("n_estimators", 150))
                max_depth = hyperparams.get("max_depth", 10)
                max_depth = int(max_depth) if max_depth not in (None, "", 0) else None
                min_leaf = int(hyperparams.get("min_samples_leaf", 3))
                estimator = RandomForestClassifier(
                    n_estimators=n_estimators, max_depth=max_depth, min_samples_leaf=min_leaf, random_state=random_state
                )
            elif algorithm == "KNN":
                n_neighbors = int(hyperparams.get("n_neighbors", 5))
                estimator = KNeighborsClassifier(n_neighbors=n_neighbors)
            else:
                raise ValueError(f"Unknown classification algorithm: {algorithm}")
        else:
            if algorithm == "LinearRegression":
                estimator = LinearRegression()
            elif algorithm == "Ridge":
                alpha = float(hyperparams.get("alpha", 1.0))
                estimator = Ridge(alpha=alpha, random_state=random_state)
            elif algorithm == "DecisionTree":
                max_depth = int(hyperparams.get("max_depth", 5))
                min_leaf = int(hyperparams.get("min_samples_leaf", 5))
                estimator = DecisionTreeRegressor(max_depth=max_depth, min_samples_leaf=min_leaf, random_state=random_state)
            elif algorithm == "RandomForest":
                default_trees = 200 if target_variable == "dropout_secondary_pct" else 150
                n_estimators = int(hyperparams.get("n_estimators", default_trees))
                max_depth = hyperparams.get("max_depth", 10)
                max_depth = int(max_depth) if max_depth not in (None, "", 0) else None
                min_leaf = int(hyperparams.get("min_samples_leaf", 3))
                hyperparams.setdefault("n_estimators", n_estimators)
                hyperparams.setdefault("max_depth", max_depth)
                hyperparams.setdefault("min_samples_leaf", min_leaf)
                estimator = RandomForestRegressor(
                    n_estimators=n_estimators, max_depth=max_depth, min_samples_leaf=min_leaf, random_state=random_state
                )
            elif algorithm == "GradientBoosting":
                n_estimators = int(hyperparams.get("n_estimators", 120))
                max_depth = int(hyperparams.get("max_depth", 3))
                lr = float(hyperparams.get("learning_rate", 0.05))
                estimator = GradientBoostingRegressor(
                    n_estimators=n_estimators, max_depth=max_depth, learning_rate=lr, subsample=0.8, random_state=random_state
                )
            else:
                raise ValueError(f"Unknown regression algorithm: {algorithm}")

        # Full leak-free Pipeline (median imputation + standard scaling + estimator)
        pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("estimator", estimator),
        ])

        pipeline.fit(X_train, y_train)

        y_train_pred = pipeline.predict(X_train)
        y_test_pred = pipeline.predict(X_test)

        metrics: Dict[str, Any] = {}
        conf_mat = None
        labels = None
        feature_importances: Dict[str, float] = {}
        regression_plot = None

        n_train = int(len(X_train))
        n_test = int(len(X_test))
        n_total = int(len(clean_df))

        if task_type == "classification":
            train_acc = accuracy_score(y_train, y_train_pred)
            test_acc = accuracy_score(y_test, y_test_pred)
            prec = precision_score(y_test, y_test_pred, average="weighted", zero_division=0)
            rec = recall_score(y_test, y_test_pred, average="weighted", zero_division=0)
            f1 = f1_score(y_test, y_test_pred, average="weighted", zero_division=0)

            cv_folds = min(5, max(2, int(np.bincount(y_train.astype(int)).min()))) if len(np.unique(y_train)) > 1 else 2
            cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv_folds, scoring="accuracy")

            roc_auc = None
            if len(np.unique(y_test)) == 2 and hasattr(pipeline, "predict_proba"):
                try:
                    y_test_prob = pipeline.predict_proba(X_test)[:, 1]
                    roc_auc = round(float(roc_auc_score(y_test, y_test_prob)), 4)
                except Exception:
                    roc_auc = None

            metrics = {
                "accuracy": round(float(test_acc), 4),
                "train_accuracy": round(float(train_acc), 4),
                "precision": round(float(prec), 4),
                "recall": round(float(rec), 4),
                "f1_score": round(float(f1), 4),
                "roc_auc": roc_auc,
                "cv_mean": round(float(cv_scores.mean()), 4),
                "cv_std": round(float(cv_scores.std()), 4),
                "n_train": n_train,
                "n_test": n_test,
                "n_total": n_total,
                "missing_imputed_count": missing_imputed_count,
            }
            conf_mat = confusion_matrix(y_test, y_test_pred).tolist()
            labels = ["Standard / Developed", "High Need / Priority"]
            train_score = float(train_acc)
            test_score = float(test_acc)
        else:
            train_r2 = r2_score(y_train, y_train_pred)
            test_r2 = r2_score(y_test, y_test_pred)
            mae = mean_absolute_error(y_test, y_test_pred)
            mse = mean_squared_error(y_test, y_test_pred)
            rmse = float(np.sqrt(mse))

            cv_scores = cross_val_score(pipeline, X_train, y_train, cv=5, scoring="r2")

            metrics = {
                "r2_score": round(float(test_r2), 4),
                "train_r2": round(float(train_r2), 4),
                "mae": round(float(mae), 4),
                "mse": round(float(mse), 4),
                "rmse": round(float(rmse), 4),
                "cv_mean_r2": round(float(cv_scores.mean()), 4),
                "cv_std_r2": round(float(cv_scores.std()), 4),
                "n_train": n_train,
                "n_test": n_test,
                "n_total": n_total,
                "missing_imputed_count": missing_imputed_count,
            }

            plot_samples = []
            for act, prd in zip(y_test[:120], y_test_pred[:120]):
                act_f = round(float(act), 2)
                prd_f = round(float(prd), 2)
                plot_samples.append({
                    "actual": act_f,
                    "predicted": prd_f,
                    "residual": round(act_f - prd_f, 2),
                })
            regression_plot = {"samples": plot_samples}
            train_score = float(train_r2)
            test_score = float(test_r2)

        fitted_est = pipeline.named_steps["estimator"]
        if hasattr(fitted_est, "feature_importances_"):
            for feat, imp in zip(valid_features, fitted_est.feature_importances_):
                feature_importances[feat] = round(float(imp), 4)
        elif hasattr(fitted_est, "coef_"):
            coef = fitted_est.coef_[0] if fitted_est.coef_.ndim > 1 else fitted_est.coef_
            for feat, c in zip(valid_features, coef):
                feature_importances[feat] = round(float(c), 4)

        task_meta = TASK_METADATA.get(target_variable, {})
        is_proxy_task = bool(task_meta.get("is_proxy_task", False))
        task_note = task_meta.get("task_note", "Trained with 5-fold cross-validation and held-out test set evaluation.")
        trained_at = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        gap = train_score - test_score
        if task_type == "regression":
            cv_val = metrics.get("cv_mean_r2", test_score)
            gap_note = (
                f" Notice: Train R² ({train_score:.3f}) exceeds CV R² ({cv_val:.3f}) by {(train_score - cv_val):.3f}, "
                f"indicating residual variance and unobserved socio-economic factors beyond school facility data."
                if (train_score - cv_val) > 0.25
                else ""
            )
            fit_diagnosis = (
                f"Evaluated on {n_test} held-out districts (Train R²={train_score:.3f}, Test R²={test_score:.3f}, "
                f"5-Fold CV R²={cv_val:.3f}). Note: R² measures variance explained in continuous targets, not classification accuracy.{gap_note}"
            )
        else:
            cv_val = metrics.get("cv_mean", test_score)
            fit_diagnosis = (
                f"Evaluated on {n_test} held-out districts (Train Acc={train_score:.3f}, Test Acc={test_score:.3f}, "
                f"5-Fold CV Acc={cv_val:.3f})."
            )

        # Save model artifact using portable project-relative path
        os.makedirs(settings.MODELS_DIR, exist_ok=True)
        model_name = f"{algorithm}_{target_variable}_{len(valid_features)}feats"
        model_filename = f"{model_name}.joblib"
        rel_model_path = os.path.join("data", "models", model_filename)
        abs_model_path = os.path.join(settings.BASE_DIR, rel_model_path)

        model_artifact = {
            "schema_version": "2.0",
            "model_version": "2.0",
            "trained_at": trained_at,
            "dataset_version": dataset,
            "pipeline": pipeline,
            "model": fitted_est,
            "scaler": pipeline.named_steps["scaler"],
            "features": valid_features,
            "target": target_variable,
            "task_type": task_type,
            "dataset": dataset,
            "metrics": metrics,
            "hyperparams": hyperparams,
            "feature_ranges": feature_ranges,
            "feature_importances": feature_importances,
            "is_proxy_task": is_proxy_task,
            "task_note": task_note,
            "fit_diagnosis": fit_diagnosis,
            "random_state": random_state,
            "test_size": test_size,
        }
        joblib.dump(model_artifact, abs_model_path)

        db_metrics_payload = {
            **metrics,
            "dataset": dataset,
            "dataset_version": dataset,
            "schema_version": "2.0",
            "trained_at": trained_at,
            "is_proxy_task": is_proxy_task,
            "task_note": task_note,
            "fit_diagnosis": fit_diagnosis,
        }

        # Persist metadata in DB (portable relative path)
        existing = db.query(MLModel).filter(MLModel.model_name == model_name).first()
        if existing:
            existing.features_used = valid_features
            existing.train_score = train_score
            existing.test_score = test_score
            existing.metrics = db_metrics_payload
            existing.hyperparams = hyperparams
            existing.file_path = rel_model_path
        else:
            db_model = MLModel(
                model_name=model_name,
                task_type=task_type,
                algorithm=algorithm,
                target_variable=target_variable,
                features_used=valid_features,
                hyperparams=hyperparams,
                train_score=train_score,
                test_score=test_score,
                metrics=db_metrics_payload,
                file_path=rel_model_path,
                status="Trained",
            )
            db.add(db_model)

        db.add(AuditLog(
            user_email=user_email,
            action="ML_MODEL_TRAIN",
            entity=f"Model: {model_name}",
            details=f"Trained {algorithm} ({dataset}, {task_type}, n_train={n_train}, n_test={n_test}). Test Score: {test_score:.4f}"
        ))
        db.commit()

        return {
            "model_name": model_name,
            "task_type": task_type,
            "algorithm": algorithm,
            "target_variable": target_variable,
            "dataset": dataset,
            "is_proxy_task": is_proxy_task,
            "task_note": task_note,
            "fit_diagnosis": fit_diagnosis,
            "trained_at": trained_at,
            "features_used": valid_features,
            "n_train": n_train,
            "n_test": n_test,
            "n_total": n_total,
            "train_score": round(train_score, 4),
            "test_score": round(test_score, 4),
            "metrics": metrics,
            "feature_importances": feature_importances,
            "confusion_matrix": conf_mat,
            "labels": labels,
            "regression_plot": regression_plot,
        }

    @staticmethod
    def predict(model_name: str, input_data: Dict[str, float], expected_dataset: Optional[str] = None) -> Dict[str, Any]:
        """Perform validated inference using saved portable Pipeline artifact with schema & out-of-range checks."""
        if not model_name or "/" in model_name or "\\" in model_name or ".." in model_name:
            raise ValueError("Invalid model identifier.")

        rel_path = os.path.join("data", "models", f"{model_name}.joblib")
        abs_path = _resolve_model_path(rel_path)
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"Model '{model_name}' not found on disk.")

        artifact = joblib.load(abs_path)
        model_dataset = artifact.get("dataset")
        if expected_dataset and model_dataset and model_dataset != expected_dataset:
            raise ValueError(
                f"Incompatible dataset: model '{model_name}' was trained on '{model_dataset}', not '{expected_dataset}'."
            )

        features: List[str] = artifact["features"]
        task_type: str = artifact["task_type"]
        feature_ranges: Dict[str, Dict[str, float]] = artifact.get("feature_ranges") or {}
        importances: Dict[str, float] = artifact.get("feature_importances") or {}

        vector = []
        warnings: List[str] = []
        drivers: List[str] = []
        for feat in features:
            if feat not in input_data or input_data[feat] is None:
                raise ValueError(f"Missing required feature for prediction: '{feat}'")
            val = float(input_data[feat])
            if not math.isfinite(val):
                raise ValueError(f"Feature '{feat}' must be a finite numeric value.")
            vector.append(val)
            bounds = feature_ranges.get(feat)
            if bounds:
                if val < bounds["min"] or val > bounds["max"]:
                    warnings.append(
                        f"'{feat}' = {val} falls outside training range [{bounds['min']}, {bounds['max']}]; extrapolate cautiously."
                    )

        # Build plain-language explanation from top model drivers compared to training medians
        ranked_feats = sorted(
            [(f, abs(float(importances.get(f, 0.0)))) for f in features],
            key=lambda x: x[1],
            reverse=True,
        )[:3]
        for f, _ in ranked_feats:
            bounds = feature_ranges.get(f)
            if bounds:
                v = float(input_data[f])
                delta = v - bounds["median"]
                pos = "above" if delta > 0.5 else ("below" if delta < -0.5 else "near")
                drivers.append(f"{f} ({v:.1f} vs training median {bounds['median']:.1f}, {pos})")

        X = np.array([vector])
        pipeline = artifact.get("pipeline")
        if pipeline is not None:
            prediction = pipeline.predict(X)[0]
            estimator = pipeline.named_steps["estimator"]
        else:
            scaler = artifact["scaler"]
            estimator = artifact["model"]
            X_scaled = scaler.transform(X)
            prediction = estimator.predict(X_scaled)[0]
            X = X_scaled

        probabilities = None
        if task_type == "classification" and hasattr(estimator, "predict_proba"):
            probs = (pipeline.predict_proba(X)[0] if pipeline is not None else estimator.predict_proba(X)[0])
            probabilities = {
                "Standard / Developed": round(float(probs[0]), 4),
                "High Need / Priority": round(float(probs[1]), 4),
            }

        explanation = (
            "Top contributing input signals relative to training medians: " + "; ".join(drivers)
            if drivers
            else "Prediction computed via standardized Scikit-learn pipeline."
        )

        return {
            "model_name": model_name,
            "target_variable": artifact.get("target"),
            "dataset": model_dataset,
            "prediction": round(float(prediction), 2) if isinstance(prediction, (float, np.floating)) else int(prediction),
            "probabilities": probabilities,
            "in_distribution": len(warnings) == 0,
            "warnings": warnings,
            "explanation": explanation,
        }
