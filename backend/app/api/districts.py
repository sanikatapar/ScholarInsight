from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.app.core.database import get_db
from backend.app.models.db_models import District, State
from backend.app.schemas.api_schemas import DistrictResponse, StateResponse
from backend.app.services.geo_service import GeoService

router = APIRouter(prefix="/districts", tags=["District Intelligence & Geography"])

@router.get("", response_model=List[DistrictResponse])
def get_districts(
    state: Optional[str] = Query("All"),
    cluster: Optional[str] = Query(None),
    is_anomaly: Optional[bool] = Query(None),
    limit: int = Query(700, le=1000),
    db: Session = Depends(get_db)
):
    query = db.query(District)
    if state and state != "All":
        query = query.filter(District.state_name == state)
    if cluster and cluster != "All":
        query = query.filter(District.cluster_label == cluster)
    if is_anomaly is not None:
        query = query.filter(District.is_anomaly == is_anomaly)
    
    return query.limit(limit).all()

@router.get("/states", response_model=List[StateResponse])
def get_states(db: Session = Depends(get_db)):
    return db.query(State).order_by(State.name.asc()).all()

@router.get("/geojson")
def get_district_geojson(
    metric: str = Query("overall_literacy"),
    state: Optional[str] = Query("All"),
    dataset: str = Query("historical_2015_16"),
    db: Session = Depends(get_db)
):
    """Serve boundary GeoJSON enriched with dynamic live database indicators."""
    return GeoService.get_geojson(db=db, metric=metric, state_filter=state, dataset=dataset)

@router.get("/choropleth-data")
def get_choropleth_data(
    metric: str = Query("overall_literacy"),
    state: Optional[str] = Query("All"),
    db: Session = Depends(get_db)
):
    return GeoService.get_district_choropleth_data(db=db, metric=metric, state_filter=state)

@router.get("/{district_id}", response_model=DistrictResponse)
def get_district_details(district_id: int, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        raise HTTPException(status_code=404, detail="District not found")
    return district

