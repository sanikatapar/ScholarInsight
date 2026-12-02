import os
import joblib
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.models.db_models import MLModel
from backend.app.schemas.api_schemas import (
    MLTrainRequest, MLTrainResponse, MLPredictRequest, MLPredictResponse
)
from backend.app.services.ml_engine import MLEngine, TASK_METADATA

router = APIRouter(prefix="/ml", tags=["Machine Learning Studio"])


def _abs_model_path(stored_path: str) -> str:
    if not stored_path:
        return ""
    if os.path.isabs(stored_path):
        return stored_path
    return os.path.join(settings.BASE_DIR, stored_path)


@router.get("/tasks")
def get_ml_tasks():
    return MLEngine.get_supported_tasks()


@router.post("/train", response_model=MLTrainResponse)
def train_model(req: MLTrainRequest, db: Session = Depends(get_db)):
    try:
        res = MLEngine.train_model(
            db=db,
            task_type=req.task_type,
            algorithm=req.algorithm,
            target_variable=req.target_variable,
            features=req.feature_variables,
            dataset=req.dataset,
            test_size=req.test_size,
            random_state=req.random_state,
            hyperparams=req.hyperparameters,
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/models")
def get_saved_models(db: Session = Depends(get_db)):
    models = db.query(MLModel).order_by(MLModel.created_at.desc()).all()
    results = []
    for m in models:
        feature_importances = {}
        abs_path = _abs_model_path(m.file_path)
        meta = TASK_METADATA.get(m.target_variable, {})
        dataset = (m.metrics or {}).get("dataset") or meta.get("dataset", "historical_2015_16")
        is_proxy_task = (m.metrics or {}).get("is_proxy_task")
        if is_proxy_task is None:
            is_proxy_task = bool(meta.get("is_proxy_task", False))
        task_note = (m.metrics or {}).get("task_note") or meta.get("task_note")

        if abs_path and os.path.exists(abs_path):
            try:
                artifact = joblib.load(abs_path)
                pipeline = artifact.get("pipeline")
                est = pipeline.named_steps["estimator"] if pipeline is not None else artifact.get("model")
                feats = artifact.get("features") or m.features_used or []
                dataset = artifact.get("dataset") or dataset
                if hasattr(est, "feature_importances_"):
                    feature_importances = {f: round(float(v), 4) for f, v in zip(feats, est.feature_importances_)}
                elif hasattr(est, "coef_"):
                    coef = est.coef_[0] if est.coef_.ndim > 1 else est.coef_
                    feature_importances = {f: round(float(v), 4) for f, v in zip(feats, coef)}
            except Exception:
                feature_importances = {}
        results.append({
            "id": m.id,
            "model_name": m.model_name,
            "task_type": m.task_type,
            "algorithm": m.algorithm,
            "target_variable": m.target_variable,
            "dataset": dataset,
            "is_proxy_task": bool(is_proxy_task),
            "task_note": task_note,
            "features_used": m.features_used,
            "hyperparams": m.hyperparams or {},
            "train_score": round(m.train_score, 4),
            "test_score": round(m.test_score, 4),
            "metrics": m.metrics,
            "feature_importances": feature_importances,
            "status": m.status,
            "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
    return results


@router.post("/predict", response_model=MLPredictResponse)
def predict(req: MLPredictRequest):
    try:
        return MLEngine.predict(model_name=req.model_name, input_data=req.input_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
