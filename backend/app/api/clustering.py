from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
import numpy as np
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

from backend.app.core.database import get_db
from backend.app.models.db_models import District
from backend.app.services.stats_engine import get_analysis_dataframe

router = APIRouter(prefix="/clustering", tags=["PCA & District Clustering Laboratory"])

DEFAULT_CLUSTER_FEATURES = [
    "overall_literacy", "female_literacy", "urban_pop_pct",
    "schools_with_electricity_pct", "schools_with_computer_pct",
    "estimated_household_income_annual", "dropout_risk_index"
]

MODERN_CLUSTER_FEATURES = [
    "electricity_pct", "drinking_water_pct", "girls_toilet_pct",
    "computer_pct", "internet_pct", "smart_classroom_func_pct",
    "overall_ptr", "dropout_secondary_pct", "pgi_score"
]

@router.get("/pca")
def compute_pca(
    n_components: int = Query(3, ge=2, le=5),
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    features = MODERN_CLUSTER_FEATURES if dataset == "udise_2025_26" else DEFAULT_CLUSTER_FEATURES
    if df.empty or len(df) < n_components:
        raise HTTPException(status_code=400, detail="Insufficient records for PCA.")

    X = df[features].dropna()
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    pca = PCA(n_components=n_components)
    projections = pca.fit_transform(X_scaled)

    exp_var = [round(float(v), 4) for v in pca.explained_variance_ratio_]
    cum_var = [round(float(v), 4) for v in np.cumsum(pca.explained_variance_ratio_)]

    loadings = {}
    for i, comp in enumerate(pca.components_):
        loadings[f"PC{i+1}"] = {feat: round(float(weight), 4) for feat, weight in zip(features, comp)}

    # Projection points (first 400 for smooth browser plotting)
    points = []
    for idx, (row_idx, row) in enumerate(df.loc[X.index].head(400).iterrows()):
        pt = {
            "district_name": row["name"],
            "state_name": row["state_name"],
            "cluster_label": row["cluster_label"],
            "pc1": round(float(projections[idx, 0]), 3),
            "pc2": round(float(projections[idx, 1]), 3),
            "pc3": round(float(projections[idx, 2]), 3) if n_components >= 3 else 0.0
        }
        points.append(pt)

    return {
        "dataset": dataset,
        "n_components": n_components,
        "features_used": features,
        "explained_variance_ratio": exp_var,
        "cumulative_variance": cum_var,
        "loadings": loadings,
        "projections": points
    }

@router.get("/kmeans")
def compute_kmeans(
    k: int = Query(4, ge=2, le=8),
    state: str = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    df = get_analysis_dataframe(db, state_name=state, dataset=dataset)
    features = MODERN_CLUSTER_FEATURES if dataset == "udise_2025_26" else DEFAULT_CLUSTER_FEATURES
    rank_col = "infrastructure_composite_pct" if dataset == "udise_2025_26" else "overall_literacy"
    if df.empty or len(df) < k:
        raise HTTPException(status_code=400, detail="Insufficient data for K-Means.")

    X = df[features].dropna()
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 1. Elbow curve (k=2 to 8)
    elbow_curve = []
    for test_k in range(2, 9):
        km = KMeans(n_clusters=test_k, random_state=42, n_init=5)
        km.fit(X_scaled)
        elbow_curve.append({
            "k": test_k,
            "inertia": round(float(km.inertia_), 2)
        })

    # 2. Main clustering
    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
    clusters = kmeans.fit_predict(X_scaled)
    sil_score = round(float(silhouette_score(X_scaled, clusters)), 4)

    # Cluster profiles
    df_clustered = df.loc[X.index].copy()
    df_clustered["sim_cluster"] = clusters

    summaries = []
    centers = []
    
    # Interpret clusters by mean primary indicator
    cols_to_agg = list(dict.fromkeys(features + [rank_col]))
    cluster_means = df_clustered.groupby("sim_cluster")[cols_to_agg].mean().round(2)

    # Auto label based on rank column
    sorted_c = cluster_means[rank_col].sort_values()
    name_templates = (
        [
            "High Priority: Digital & Infrastructure Gap",
            "Developing: Moderate Connectivity & PTR Pressure",
            "Advancing: Strong Core Infra, Growing Digital",
            "High Performing: Near-Universal Infra & Digital Readiness",
        ]
        if dataset == "udise_2025_26"
        else [
            "Aspirational: High Disparity & Infrastructure Need",
            "Developing: Moderate Literacy & Rural Disparities",
            "Progressing: Good Infrastructure & Urbanizing",
            "Advanced: High Literacy & Educational Hub",
        ]
    )

    for c_id in range(k):
        cnt = int((clusters == c_id).sum())
        row = cluster_means.loc[c_id].to_dict()

        # Rank among clusters
        rank = list(sorted_c.index).index(c_id)
        label = name_templates[min(rank, len(name_templates)-1)]

        summaries.append({
            "cluster_id": c_id,
            "cluster_label": label,
            "district_count": cnt,
            "percentage": round((cnt / len(df_clustered)) * 100, 1),
            "metrics": row
        })

        center_dict = {feat: round(float(val), 3) for feat, val in zip(features, kmeans.cluster_centers_[c_id])}
        centers.append(center_dict)

    # 2D PCA projection of clusters for scatter plot
    pca2 = PCA(n_components=2)
    proj2 = pca2.fit_transform(X_scaled)
    scatter_points = []
    for i, (row_idx, row) in enumerate(df_clustered.head(400).iterrows()):
        scatter_points.append({
            "name": row["name"],
            "state": row["state_name"],
            "cluster_id": int(clusters[i]),
            "x": round(float(proj2[i, 0]), 2),
            "y": round(float(proj2[i, 1]), 2),
            "metric_val": round(float(row[rank_col]), 1)
        })

    return {
        "dataset": dataset,
        "k": k,
        "silhouette_score": sil_score,
        "inertia": round(float(kmeans.inertia_), 2),
        "elbow_curve": elbow_curve,
        "cluster_centers": centers,
        "cluster_summaries": summaries,
        "scatter_points": scatter_points
    }

