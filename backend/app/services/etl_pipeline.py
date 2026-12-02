import os
import re
import time
import numpy as np
import pandas as pd
from typing import Dict, Any, List
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.models.db_models import ETLJob, AuditLog


class ETLPipeline:
    def __init__(self, df: pd.DataFrame):
        self.df_original = df.copy()
        self.df_transformed = df.copy()
        self.transformations_log: List[str] = []
        self.validation_errors: List[str] = []
        self.missing_imputed_count: int = 0
        self.outliers_handled_count: int = 0
        self.invalid_values_fixed: int = 0

    def get_summary_profile(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Generate comprehensive profiling & validation metrics for before/after comparison."""
        total_rows = int(len(df))
        total_cols = int(len(df.columns))
        null_counts = {str(k): int(v) for k, v in df.isnull().sum().to_dict().items()}
        total_nulls = int(sum(null_counts.values()))
        duplicate_rows = int(df.duplicated().sum())

        column_types = {str(col): str(df[col].dtype) for col in df.columns}
        invalid_details: List[str] = []
        invalid_total = 0

        for col in df.columns:
            s = df[col]
            if pd.api.types.is_numeric_dtype(s):
                vals = pd.to_numeric(s, errors="coerce")
                inf_cnt = int(np.isinf(vals.dropna()).sum())
                if inf_cnt > 0:
                    invalid_total += inf_cnt
                    invalid_details.append(f"Column '{col}' has {inf_cnt} infinite values.")
                if col.endswith("_pct") or "percentage" in str(col).lower():
                    bad_pct = int(((vals < 0) | (vals > 100)).sum())
                    if bad_pct > 0:
                        invalid_total += bad_pct
                        invalid_details.append(f"Column '{col}' has {bad_pct} out-of-bounds % values.")

        num_summary = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            series = df[col].dropna()
            if not series.empty:
                num_summary[str(col)] = {
                    "mean": round(float(series.mean()), 2),
                    "std": round(float(series.std()), 2) if len(series) > 1 else 0.0,
                    "min": round(float(series.min()), 2),
                    "q25": round(float(series.quantile(0.25)), 2),
                    "median": round(float(series.median()), 2),
                    "q75": round(float(series.quantile(0.75)), 2),
                    "max": round(float(series.max()), 2),
                }

        return {
            "total_rows": total_rows,
            "total_columns": total_cols,
            "total_nulls": total_nulls,
            "null_percentage": round((total_nulls / max(total_rows * total_cols, 1)) * 100, 2),
            "duplicate_rows": duplicate_rows,
            "invalid_values": invalid_total,
            "invalid_details": invalid_details,
            "null_counts_by_column": null_counts,
            "column_types": column_types,
            "numeric_summary": num_summary,
        }

    def validate_and_clean_invalid(self, columns: List[str]):
        """Detect infinite values or out-of-range percentage values without silently corrupting identifiers."""
        cols = [c for c in columns if c in self.df_transformed.columns]
        for col in cols:
            if pd.api.types.is_numeric_dtype(self.df_transformed[col]):
                inf_mask = np.isinf(self.df_transformed[col])
                inf_cnt = int(inf_mask.sum())
                if inf_cnt > 0:
                    self.df_transformed.loc[inf_mask, col] = np.nan
                    self.invalid_values_fixed += inf_cnt
                    self.transformations_log.append(f"Converted {inf_cnt} infinite values in '{col}' to NaN prior to imputation.")
                if col.endswith("_pct"):
                    bad_mask = (self.df_transformed[col] < 0) | (self.df_transformed[col] > 100)
                    bad_cnt = int(bad_mask.sum())
                    if bad_cnt > 0:
                        self.df_transformed[col] = self.df_transformed[col].clip(lower=0.0, upper=100.0)
                        self.invalid_values_fixed += bad_cnt
                        self.transformations_log.append(f"Clipped {bad_cnt} out-of-range % values in '{col}' to [0, 100].")

    def handle_missing_values(self, columns: List[str], strategy: str = "median", fill_value: Any = None):
        """Impute missing values using specified strategy."""
        cols = [c for c in columns if c in self.df_transformed.columns]
        for col in cols:
            null_count = int(self.df_transformed[col].isnull().sum())
            if null_count == 0:
                continue

            if pd.api.types.is_numeric_dtype(self.df_transformed[col]):
                if strategy == "mean":
                    val = self.df_transformed[col].mean()
                elif strategy == "mode":
                    mode_series = self.df_transformed[col].mode()
                    val = mode_series[0] if not mode_series.empty else 0.0
                elif strategy == "zero":
                    val = 0.0
                elif strategy == "custom" and fill_value is not None:
                    val = float(fill_value)
                else:
                    val = self.df_transformed[col].median()

                self.df_transformed[col] = self.df_transformed[col].fillna(val)
            else:
                if strategy == "mode":
                    mode_series = self.df_transformed[col].mode()
                    val = str(mode_series[0]) if not mode_series.empty else "Unknown"
                else:
                    val = str(fill_value) if fill_value is not None else "Unknown"
                self.df_transformed[col] = self.df_transformed[col].fillna(val)

            self.missing_imputed_count += null_count
            self.transformations_log.append(f"Imputed {null_count} missing cells in '{col}' using {strategy}.")

    def handle_outliers(self, columns: List[str], method: str = "iqr_clip", threshold: float = 1.5):
        """Detect and clip outliers via IQR or Z-Score."""
        cols = [c for c in columns if c in self.df_transformed.columns and pd.api.types.is_numeric_dtype(self.df_transformed[c])]
        for col in cols:
            series = self.df_transformed[col].dropna()
            if series.empty:
                continue

            if method == "iqr_clip":
                q1 = series.quantile(0.25)
                q3 = series.quantile(0.75)
                iqr = q3 - q1
                lower = q1 - threshold * iqr
                upper = q3 + threshold * iqr

                outlier_mask = (self.df_transformed[col] < lower) | (self.df_transformed[col] > upper)
                count = int(outlier_mask.sum())
                self.df_transformed[col] = self.df_transformed[col].clip(lower=lower, upper=upper)
                self.outliers_handled_count += count
                self.transformations_log.append(
                    f"Clipped {count} outliers in '{col}' to [{lower:.2f}, {upper:.2f}] (IQR×{threshold})."
                )

            elif method == "zscore_clip":
                mean = series.mean()
                std = series.std()
                if std == 0 or pd.isna(std):
                    continue
                lower = mean - threshold * std
                upper = mean + threshold * std
                outlier_mask = (self.df_transformed[col] < lower) | (self.df_transformed[col] > upper)
                count = int(outlier_mask.sum())
                self.df_transformed[col] = self.df_transformed[col].clip(lower=lower, upper=upper)
                self.outliers_handled_count += count
                self.transformations_log.append(
                    f"Clipped {count} outliers in '{col}' via Z-score threshold={threshold}."
                )

    def encode_categorical(self, columns: List[str], method: str = "frequency"):
        """Encode categorical columns cleanly without overwriting raw human-readable labels."""
        cols = [
            c for c in columns
            if c in self.df_transformed.columns and not pd.api.types.is_numeric_dtype(self.df_transformed[c])
        ]
        for col in cols:
            if method == "label":
                codes, _ = pd.factorize(self.df_transformed[col].astype(str), sort=True)
                self.df_transformed[f"{col}_code"] = codes.astype(int)
                self.transformations_log.append(f"Encoded '{col}' into '{col}_code' (sorted integer codes).")
            else:
                freq = self.df_transformed[col].astype(str).value_counts(normalize=True).round(4).to_dict()
                self.df_transformed[f"{col}_freq"] = self.df_transformed[col].astype(str).map(freq).fillna(0.0)
                self.transformations_log.append(f"Encoded '{col}' into '{col}_freq' (relative category frequency).")

    def convert_data_types(self, type_conversions: Dict[str, str]):
        """Coerce columns cleanly to numeric, integer, or string dtypes (stripping %, commas, and spaces)."""
        for col, target_type in (type_conversions or {}).items():
            if col not in self.df_transformed.columns:
                continue
            t = str(target_type).strip().lower()
            if t in ("numeric", "float"):
                cleaned_str = self.df_transformed[col].astype(str).str.replace(",", "", regex=False).str.replace("%", "", regex=False).str.strip()
                self.df_transformed[col] = pd.to_numeric(cleaned_str, errors="coerce")
                self.transformations_log.append(f"Converted '{col}' to numeric dtype.")
            elif t in ("int", "integer"):
                cleaned_str = self.df_transformed[col].astype(str).str.replace(",", "", regex=False).str.replace("%", "", regex=False).str.strip()
                self.df_transformed[col] = pd.to_numeric(cleaned_str, errors="coerce").round(0).astype("Int64")
                self.transformations_log.append(f"Converted '{col}' to nullable integer dtype.")
            elif t in ("str", "string", "text"):
                self.df_transformed[col] = self.df_transformed[col].astype(str)
                self.transformations_log.append(f"Converted '{col}' to string dtype.")

    def apply_scaling(self, columns: List[str], scaler_type: str = "standard"):
        """Apply reproducible feature scaling (Standard, MinMax, Robust) as new *_scaled columns."""
        cols = [c for c in columns if c in self.df_transformed.columns and pd.api.types.is_numeric_dtype(self.df_transformed[c])]
        if not cols:
            return

        # Fill any leftover NaN in selected cols cleanly before scaling
        clean_block = self.df_transformed[cols].apply(lambda s: s.fillna(s.median() if not s.dropna().empty else 0.0))

        if scaler_type == "minmax":
            scaler = MinMaxScaler()
        elif scaler_type == "robust":
            scaler = RobustScaler()
        else:
            scaler = StandardScaler()

        scaled_vals = scaler.fit_transform(clean_block)
        for i, col in enumerate(cols):
            self.df_transformed[f"{col}_scaled"] = np.round(scaled_vals[:, i], 4)

        self.transformations_log.append(f"Applied {scaler_type} scaling to {len(cols)} column(s): {', '.join(cols)}.")

    def remove_duplicates(self):
        """Drop exact duplicate records."""
        dup_count = int(self.df_transformed.duplicated().sum())
        if dup_count > 0:
            self.df_transformed = self.df_transformed.drop_duplicates().reset_index(drop=True)
            self.transformations_log.append(f"Removed {dup_count} exact duplicate row(s).")

    def standardize_geo_names(self, columns: List[str] | None = None):
        """Standardize Indian state/UT names and district formatting cleanly."""
        from scripts.common_normalizer import normalize_state_name

        candidates = columns or [
            c for c in self.df_transformed.columns
            if any(k in str(c).lower() for k in ("state", "statname", "district", "distname"))
            and not pd.api.types.is_numeric_dtype(self.df_transformed[c])
        ]
        for col in candidates:
            if col not in self.df_transformed.columns:
                continue
            low = str(col).lower()
            if "state" in low or "statname" in low:
                self.df_transformed[col] = self.df_transformed[col].apply(
                    lambda v: normalize_state_name(str(v)) if pd.notna(v) and str(v).strip() else v
                )
                self.transformations_log.append(f"Standardized canonical Indian State/UT names in '{col}'.")
            elif "district" in low or "distname" in low:
                self.df_transformed[col] = self.df_transformed[col].apply(
                    lambda v: re.sub(r"\s+", " ", str(v)).strip().title() if pd.notna(v) and str(v).strip() else v
                )
                self.transformations_log.append(f"Standardized district capitalization and spacing in '{col}'.")

    def save_cleaned_output(self, dataset_key: str) -> str:
        """Persist cleaned copy under data/processed/cleaned_*.csv without modifying raw originals."""
        os.makedirs(settings.PROCESSED_DATA_DIR, exist_ok=True)
        safe_key = re.sub(r"[^a-zA-Z0-9_-]+", "_", dataset_key).strip("_") or "dataset"
        filename = f"cleaned_{safe_key}.csv"
        abs_path = os.path.join(settings.PROCESSED_DATA_DIR, filename)
        self.df_transformed.to_csv(abs_path, index=False)
        return os.path.join("data", "processed", filename)

    def run_pipeline(
        self,
        pipeline_config: Dict[str, Any],
        db: Session = None,
        user_email: str = "analyst@scholarinsight.gov.in"
    ) -> Dict[str, Any]:
        """Execute configured ETL steps, compare before/after, validate, and record reproducible job."""
        start_time = time.time()
        dataset_name = str(pipeline_config.get("dataset_name", "udise_2025_26"))

        profile_before = self.get_summary_profile(self.df_original)

        # 1. Deduplication
        if pipeline_config.get("remove_duplicates", True):
            self.remove_duplicates()

        # 2. Data type conversion (coerce dirty numeric strings etc.)
        if pipeline_config.get("type_conversions"):
            self.convert_data_types(pipeline_config["type_conversions"])

        # 2b. Optional State/District geographic name standardization
        std_cfg = pipeline_config.get("standardize_names")
        if std_cfg:
            self.standardize_geo_names(std_cfg if isinstance(std_cfg, list) else None)

        # 3. Invalid-value validation
        check_cols = pipeline_config.get("validate_columns") or list(self.df_transformed.select_dtypes(include=[np.number]).columns)
        self.validate_and_clean_invalid(check_cols)

        # 3. Missing-value imputation
        impute_cfg = pipeline_config.get("imputation")
        if impute_cfg:
            for rule in impute_cfg:
                self.handle_missing_values(
                    columns=rule.get("columns", []),
                    strategy=rule.get("strategy", "median"),
                    fill_value=rule.get("fill_value")
                )

        # 4. Outlier handling
        outlier_cfg = pipeline_config.get("outliers")
        if outlier_cfg:
            for rule in outlier_cfg:
                self.handle_outliers(
                    columns=rule.get("columns", []),
                    method=rule.get("method", "iqr_clip"),
                    threshold=float(rule.get("threshold", 1.5))
                )

        # 5. Categorical encoding
        encode_cfg = pipeline_config.get("encoding")
        if encode_cfg:
            self.encode_categorical(
                columns=encode_cfg.get("columns", []),
                method=encode_cfg.get("method", "frequency"),
            )

        # 6. Feature scaling
        scale_cfg = pipeline_config.get("scaling")
        if scale_cfg:
            self.apply_scaling(
                columns=scale_cfg.get("columns", []),
                scaler_type=scale_cfg.get("type", "standard")
            )

        duration_ms = round((time.time() - start_time) * 1000, 2)
        profile_after = self.get_summary_profile(self.df_transformed)

        cleaned_rel_path = None
        if pipeline_config.get("save_cleaned", False):
            cleaned_rel_path = self.save_cleaned_output(dataset_name)
            self.transformations_log.append(f"Generated cleaned CSV artifact at {cleaned_rel_path} (original archive untouched).")

        if db:
            job = ETLJob(
                dataset_name=dataset_name,
                step_name="Cleaning & Preprocessing Pipeline",
                transformations_applied=self.transformations_log,
                rows_before=profile_before["total_rows"],
                rows_after=profile_after["total_rows"],
                missing_imputed_count=self.missing_imputed_count,
                outliers_handled_count=self.outliers_handled_count,
                execution_time_ms=duration_ms,
                status="SUCCESS"
            )
            db.add(job)
            db.add(AuditLog(
                user_email=user_email,
                action="ETL_PIPELINE_EXECUTION",
                entity=f"Dataset: {dataset_name}",
                details=(
                    f"Rows {profile_before['total_rows']} -> {profile_after['total_rows']}, "
                    f"imputed {self.missing_imputed_count}, outliers {self.outliers_handled_count}."
                )
            ))
            db.commit()

        sample_before = self.df_original.head(10).fillna("").to_dict(orient="records")
        sample_after = self.df_transformed.head(10).fillna("").to_dict(orient="records")

        return {
            "dataset_name": dataset_name,
            "execution_time_ms": duration_ms,
            "rows_before": profile_before["total_rows"],
            "rows_after": profile_after["total_rows"],
            "missing_imputed_count": self.missing_imputed_count,
            "outliers_handled_count": self.outliers_handled_count,
            "invalid_values_fixed": self.invalid_values_fixed,
            "cleaned_file_path": cleaned_rel_path,
            "transformations_log": self.transformations_log,
            "profile_before": profile_before,
            "profile_after": profile_after,
            "sample_before": sample_before,
            "sample_after": sample_after,
            "columns": [str(c) for c in self.df_transformed.columns],
        }
