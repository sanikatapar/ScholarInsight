import os
import re
import json
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.models.db_models import District, UdiseDistrict2025

GEOJSON_PATH = os.path.join(settings.PROCESSED_DATA_DIR, "india_districts_simplified.geojson")


def normalize_key(s: str) -> str:
    if not isinstance(s, str):
        return ""
    return re.sub(r"[^A-Z0-9]", "", s.upper())


# Normalize GeoJSON state names (NAME_1) to database state_name values
GEO_STATE_ALIASES = {
    "ORISSA": "Odisha",
    "UTTARANCHAL": "Uttarakhand",
    "ANDAMANANDNICOBAR": "A  N Islands",
    "DADRAANDNAGARHAVELI": "Dadra and Nagar Haveli",
    "DAMANANDDIU": "Daman and Diu",
    "JAMMUANDKASHMIR": "Jammu and Kashmir",
}

# Districts in the pre-2014 GeoJSON under Andhra Pradesh that belong to Telangana in U-DISE 2015-16
TELANGANA_GEO_DISTRICTS = {
    "ADILABAD", "HYDERABAD", "KARIMNAGAR", "KHAMMAM", "MAHBUBNAGAR",
    "MEDAK", "NALGONDA", "NIZAMABAD", "RANGAREDDI", "WARANGAL",
}

# Comprehensive district spelling/rename/subdivision alias mapping (normalized GeoJSON -> normalized DB)
DISTRICT_ALIASES = {
    "ANDAMANISLANDS": "ANDAMANS",
    "NICOBARISLANDS": "NICOBARS",
    "VISHAKHAPATNAM": "VISAKHAPATNAM",
    "CUDDAPAH": "KADAPA",
    "RANGAREDDI": "RANGAREDDY",
    "UPPERDIBANGVALLEY": "DIBANGVALLEY",
    "KAMRUP": "KAMRUPRURAL",
    "DHUBURI": "DHUBRI",
    "MARIGAON": "MORIGAON",
    "NORTHCACHARHILLS": "DIMAHASAO",
    "AURANGABAD": "AURANGABADBILAR_COLLISION_GUARD",  # handled state-specifically below
    "BHABUA": "KAIMURBHABUA",
    "BASTAR": "BASTER",
    "DADRAANDNAGARHAVELI": "DADRAANDNAGARHAVELIUT",
    "DELHI": "NEWDELHI",
    "AHMADABAD": "AHMEDABAD",
    "DAHOD": "DOHAD",
    "SONEPAT": "SONIPAT",
    "LAHULANDSPITI": "LAHULSPITI",
    "ANANTNAGKASHMIRSOUTH": "ANANTNAG",
    "BAGDAM": "BADGAM",
    "BARAMULAKASHMIRNORTH": "BARAMULA",
    "KUPWARAMUZAFFARABAD": "KUPWARA",
    "LADAKHLEH": "LEHLADAKH",
    "KODERMA": "KODARMA",
    "PAKUR": "PAKAUR",
    "PASHCHIMSINGHBHUM": "PASHCHIMISINGHBHUM",
    "PURBASINGHBHUM": "PURBISINGHBHUM",
    "BANGALOREURBAN": "BANGALOREUNORTH",
    "CHAMRAJNAGAR": "CHAMARAJANAGARA",
    "CHIKMAGALUR": "CHIKKAMANGALORE",
    "DAKSHINKANNAD": "DAKSHINAKANNADA",
    "UTTARKANNAND": "UTTARAKANNADA",
    "PATTANAMTITTA": "PATHANAMTHITTA",
    "KAVARATTI": "LAKSHADWEEP",
    "NARSINGHPUR": "NARSIMHAPUR",
    "KANKER": "KANKER",
    "DANTEWADA": "DANTEWADA",
    "EASTNIMAR": "KHANDWA",
    "WESTNIMAR": "KHARGONE",
    "AHMEDNAGAR": "AHMADNAGAR",
    "GARHCHIROLI": "GADCHIROLI",
    "GREATERBOMBAY": "MUMBAISUBURBAN",
    "EASTIMPHAL": "IMPHALEAST",
    "WESTIMPHAL": "IMPHALWEST",
    "BALESHWAR": "BALASORE",
    "BARAGARH": "BARGARH",
    "SUNDARGARH": "SUNDERGARH",
    "PUDUCHERRY": "PONDICHERRY",
    "NAWANSHEHAR": "NAWANSHAHR",
    "FIROZPUR": "FIROZPUR",
    "JALORE": "JALOR",
    "EAST": "EASTSIKKIM",
    "ARIYALUR": "PERAMBALUR",
    "NILGIRIs": "THENILGIRIS",
    "NILGIRIS": "THENILGIRIS",
    "THOOTHUKUDI": "THOOTHUKKUDI",
    "TIRUCHCHIRAPPALLI": "TIRUCHIRAPPALLI",
    "TIRUNELVELIKATTABO": "TIRUNELVELI",
    "VILLUPURAM": "VILUPPURAM",
    "BADAUN": "BUDAUN",
    "KANPUR": "KANPURNAGAR",
    "LAKHIMPURKHERI": "KHERI",
    "SANTRAVIDASNAGAR": "BHADOI",
    "SHRAVASTI": "SHRAWASTI",
    "HARIDWAR": "HARDWAR",
    "PAURIGARHWAL": "GARHWAL",
    "EASTMIDNAPORE": "PURBAMEDINIPUR",
    "WESTMIDNAPORE": "PASCHIMMEDINIPUR",
    "NORTH24PARGANAS": "NORTHTWENTYFOURPARGANAS",
    "SOUTH24PARGANAS": "SOUTHTWENTYFOURPARGANAS",
    "PASCHIMMEDINIPUR": "PASCHIMMEDINIPUR",
    "PURBAMEDINIPUR": "PURBAMEDINIPUR",
}

# State-specific disambiguation for GeoJSON districts that share names across states or have state suffixes in U-DISE
STATE_DISTRICT_OVERRIDES: Dict[Tuple[str, str], str] = {
    ("BIHAR", "AURANGABAD"): "AURANGABADBIHAR",
    ("MAHARASHTRA", "AURANGABAD"): "AURANGABADMAHARASHTRA",
    ("CHHATTISGARH", "BILASPUR"): "BILASPURCHHATTISGARH",
    ("HIMACHALPRADESH", "BILASPUR"): "BILASPURHP",
    ("CHHATTISGARH", "RAIGARH"): "RAIGARHCHHATTISGARH",
    ("MAHARASHTRA", "RAIGARH"): "RAIGARHMAHARASHTRA",
    ("HIMACHALPRADESH", "HAMIRPUR"): "HAMIRPURHP",
    ("UTTARPRADESH", "HAMIRPUR"): "HAMIRPURUP",
}

MODERN_STATE_ALIASES = {
    "ORISSA": "Odisha",
    "UTTARANCHAL": "Uttarakhand",
    "ANDAMANANDNICOBAR": "Andaman & Nicobar Islands",
    "DADRAANDNAGARHAVELI": "Dadra & Nagar Haveli and Daman & Diu",
    "DAMANANDDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "JAMMUANDKASHMIR": "Jammu & Kashmir",
}

MODERN_DISTRICT_ALIASES = {
    "ANDAMANISLANDS": "ANDAMANS",
    "NICOBARISLANDS": "NICOBARS",
    "CUDDAPAH": "KADAPA",
    "VISHAKHAPATNAM": "VISAKHAPATNAM",
    "MAHBUBNAGAR": "MAHABUBNAGAR",
    "RANGAREDDI": "RANGAREDDY",
    "UPPERDIBANGVALLEY": "DIBANGVALLEY",
    "KARIMGANJ": "SRIBHUMI",
    "MARIGAON": "MORIGAON",
    "DHUBURI": "DHUBRI",
    "NORTHCACHARHILLS": "DIMAHASAO",
    "KAMRUP": "KAMRUPRURAL",
    "BASTAR": "BASTER",
    "BHABUA": "KAIMURBHABUA",
    "DELHI": "NEWDELHI",
    "PUDUCHERRY": "PONDICHERRY",
    "THOOTHUKUDI": "THOOTHUKKUDI",
    "TIRUCHCHIRAPPALLI": "TIRUCHIRAPPALLI",
    "THEDANGS": "DANGS",
    "AHMADABAD": "AHMEDABAD",
    "GURGAON": "GURUGRAM",
    "SONEPAT": "SONIPAT",
    "LAHULANDSPITI": "LAHULSPITI",
    "ANANTNAGKASHMIRSOUTH": "ANANTNAG",
    "BAGDAM": "BUDGAM",
    "BARAMULAKASHMIRNORTH": "BARAMULLA",
    "KUPWARAMUZAFFARABAD": "KUPWARA",
    "PUNCH": "POONCH",
    "RAJAURI": "RAJOURI",
    "HAZARIBAG": "HAZARIBAGH",
    "PASHCHIMSINGHBHUM": "WESTSINGHBHUM",
    "PURBASINGHBHUM": "EASTSINGHBHUM",
    "KODERMA": "KODARMA",
    "SAHIBGANJ": "SAHEBGANJ",
    "BANGALORERURAL": "BENGALURURURAL",
    "BANGALOREURBAN": "BENGALURUUNORTH",
    "BELGAUM": "BELAGAVI",
    "BELLARY": "BALLARI",
    "CHIKMAGALUR": "CHIKKAMANGALURU",
    "CHAMRAJNAGAR": "CHAMARAJANAGARA",
    "DAKSHINKANNAD": "DAKSHINAKANNADA",
    "GULBARGA": "KALBURGI",
    "MYSORE": "MYSURU",
    "SHIMOGA": "SHIVAMOGGA",
    "TUMKUR": "TUMAKURU",
    "UTTARKANNAND": "UTTARAKANNADA",
    "PATTANAMTITTA": "PATHANAMTHITTA",
    "KAVARATTI": "LAKSHADWEEP",
    "AHMEDNAGAR": "AHILYANAGAR",
    "GARHCHIROLI": "GADCHIROLI",
    "GREATERBOMBAY": "MUMBAISUBURBAN",
    "OSMANABAD": "DHARASHIV",
    "JAINTIAHILLS": "WESTJAINTIAHILLS",
    "SAIHA": "SIAHA",
    "EASTIMPHAL": "IMPHALEAST",
    "WESTIMPHAL": "IMPHALWEST",
    "EASTNIMAR": "KHANDWA",
    "WESTNIMAR": "KHARGONE",
    "NARSINGHPUR": "NARSIMHAPUR",
    "BALESHWAR": "BALASORE",
    "BARAGARH": "BARGARH",
    "BOLANGIR": "BALANGIR",
    "JAGATSINGHPUR": "JAGATSINGHAPUR",
    "SONEPUR": "SONEPUR",
    "SUNDARGARH": "SUNDARGARH",
    "FIROZPUR": "FEROZEPUR",
    "MUKTSAR": "SRIMUKTSARSAHIB",
    "NAWANSHEHAR": "SHAHIDBHAGATSINGHNAGAR",
    "CHITTAURGARH": "CHITTORGARH",
    "DHAULPUR": "DHOLPUR",
    "JALOR": "JALORE",
    "JHUNJHUNUN": "JHUNJHUNU",
    "EAST": "GANGTOK",
    "NORTHSIKKIM": "MANGAN",
    "SOUTHSIKKIM": "NAMCHI",
    "WESTSIKKIM": "GYALSHING",
    "CHENNAI": "CHENNAIEXTGCC",
    "NILGIRIS": "THENILGIRIS",
    "SIVAGANGA": "SIVAGANGAI",
    "THIRUVALLUR": "TIRUVALLUR",
    "THIRUVARUR": "TIRUVARUR",
    "TIRUNELVELIKATTABO": "TIRUNELVELI",
    "ALLAHABAD": "PRAYAGRAJ",
    "BADAUN": "BUDAUN",
    "FAIZABAD": "AYODHYA",
    "JYOTIBAPHULENAGAR": "AMROHA",
    "KANPUR": "KANPURNAGAR",
    "LAKHIMPURKHERI": "KHERI",
    "MAHARAJGANJ": "MAHRAJGANJ",
    "SANTRAVIDASNAGAR": "BHADOHI",
    "SHRAVASTI": "SHRAWASTI",
    "HARIDWAR": "HARIDWAR",
    "PAURIGARHWAL": "PAURIGARHWAL",
    "BARDDHAMAN": "PURBABARDHAMAN",
    "EASTMIDNAPORE": "PURBAMEDINIPUR",
    "WESTMIDNAPORE": "PASCHIMMEDINIPUR",
    "HAORA": "HOWRAH",
    "HUGLI": "HOOGHLY",
    "KOCHBIHAR": "COOCHBEHAR",
    "NORTH24PARGANAS": "NORTHTWENTYFOURPARGANAS",
    "SOUTH24PARGANAS": "SOUTHTWENTYFOURPARGANAS",
    "KAVARATTI": "LAKSHADWEEPDISTRICT",
    "LADAKHLEH": "LEHLADAKH",
    "SONEPUR": "SUBARNAPUR",
}

MODERN_STATE_DISTRICT_OVERRIDES = {
    ("MAHARASHTRA", "AURANGABAD"): "CHHATRAPATISAMBHAJINAGAR",
    ("BIHAR", "AURANGABAD"): "AURANGABADBIHAR",
    ("UTTARPRADESH", "HAMIRPUR"): "HAMIRPUR",
    ("HIMACHALPRADESH", "HAMIRPUR"): "HAMIRPURHP",
    ("HIMACHALPRADESH", "BILASPUR"): "BILASPURHP",
    ("CHHATTISGARH", "BILASPUR"): "BILASPUR",
    ("LADAKH", "LADAKHLEH"): "LEHLADAKH",
    ("JAMMUKASHMIR", "LADAKHLEH"): "LEHLADAKH",
    ("JAMMUANDKASHMIR", "LADAKHLEH"): "LEHLADAKH",
    ("LAKSHADWEEP", "KAVARATTI"): "LAKSHADWEEPDISTRICT",
    ("PUNJAB", "MUKTSAR"): "SRIMUKTSARSAHIB",
    ("ODISHA", "SONEPUR"): "SONEPUR",
    ("CHHATTISGARH", "RAIGARH"): "RAIGARH",
    ("MAHARASHTRA", "RAIGARH"): "RAIGARHMAHARASHTRA",
}


class GeoService:
    @staticmethod
    def _resolve_geo_state(raw_geo_state: str, raw_geo_dist: str) -> str:
        norm_st = normalize_key(raw_geo_state)
        norm_dist = normalize_key(raw_geo_dist)
        if norm_st == "ANDHRAPRADESH" and norm_dist in TELANGANA_GEO_DISTRICTS:
            return "Telangana"
        return GEO_STATE_ALIASES.get(norm_st, raw_geo_state)

    @staticmethod
    def _resolve_modern_geo_state(raw_geo_state: str, raw_geo_dist: str) -> str:
        norm_st = normalize_key(raw_geo_state)
        norm_dist = normalize_key(raw_geo_dist)
        if norm_st == "ANDHRAPRADESH" and norm_dist in TELANGANA_GEO_DISTRICTS:
            return "Telangana"
        if norm_st == "JAMMUANDKASHMIR" and "LADAKH" in norm_dist:
            return "Ladakh"
        return MODERN_STATE_ALIASES.get(norm_st, raw_geo_state)

    @staticmethod
    def _get_modern_geojson(db: Session, metric: str = "infrastructure_composite_pct", state_filter: Optional[str] = None) -> Dict[str, Any]:
        with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
            geojson = json.load(f)

        districts = db.query(UdiseDistrict2025).all()
        scoped_lookup: Dict[Tuple[str, str], UdiseDistrict2025] = {}
        global_lookup: Dict[str, UdiseDistrict2025] = {}
        for d in districts:
            st_key = normalize_key(d.state_name)
            d_key = normalize_key(d.district_name)
            scoped_lookup[(st_key, d_key)] = d
            if d_key not in global_lookup:
                global_lookup[d_key] = d

        # Precompute modern fallback aliases for known special GeoJSON names
        extra_scoped = {
            ("ANDAMANANDNICOBAR", "ANDAMANISLANDS"): ("ANDAMANNICOBARISLANDS", "SOUTHANDAMAN"),
            ("DADRAANDNAGARHAVELI", "DADRAANDNAGARHAVELI"): ("DADRANAGARHAVELIANDDAMANDIU", "DADRAANDNAGARHAVELI"),
        }

        enriched_features = []
        for feat in geojson.get("features", []):
            props = dict(feat.get("properties", {}))
            geo_dist = props.get("NAME_2", "")
            raw_geo_state = props.get("NAME_1", "")
            resolved_state = GeoService._resolve_modern_geo_state(raw_geo_state, geo_dist)

            if state_filter and state_filter != "All":
                if normalize_key(resolved_state) != normalize_key(state_filter):
                    continue

            norm_state = normalize_key(resolved_state)
            norm_dist = normalize_key(geo_dist)
            target_key = MODERN_STATE_DISTRICT_OVERRIDES.get(
                (norm_state, norm_dist),
                MODERN_DISTRICT_ALIASES.get(norm_dist, norm_dist)
            )

            db_dist = (
                scoped_lookup.get((norm_state, target_key))
                or scoped_lookup.get((norm_state, norm_dist))
                or global_lookup.get(target_key)
                or global_lookup.get(norm_dist)
            )
            if not db_dist and (normalize_key(raw_geo_state), norm_dist) in extra_scoped:
                es_st, es_dt = extra_scoped[(normalize_key(raw_geo_state), norm_dist)]
                db_dist = global_lookup.get(es_dt)

            geo_id = f"{raw_geo_state}::{geo_dist}"
            props["geo_id"] = geo_id
            props["dataset_version"] = "UDISE+ 2025-26"

            if db_dist:
                raw_val = getattr(db_dist, metric, None)
                val = round(float(raw_val), 2) if raw_val is not None else None
                props.update({
                    "district_id": db_dist.id,
                    "udise_district_code": db_dist.udise_district_code,
                    "district_name": db_dist.district_name,
                    "state_name": db_dist.state_name,
                    "metric_name": metric,
                    "metric_value": val,
                    "infrastructure_composite_pct": db_dist.infrastructure_composite_pct,
                    "digital_readiness_pct": db_dist.digital_readiness_pct,
                    "schools_with_electricity_pct": db_dist.electricity_pct,
                    "schools_with_water_pct": db_dist.drinking_water_pct,
                    "schools_with_computer_pct": db_dist.computer_pct,
                    "schools_with_girls_toilet_pct": db_dist.girls_toilet_pct,
                    "internet_pct": db_dist.internet_pct,
                    "smart_classroom_func_pct": db_dist.smart_classroom_func_pct,
                    "pupil_teacher_ratio": db_dist.overall_ptr,
                    "dropout_secondary_pct": db_dist.dropout_secondary_pct,
                    "total_schools": db_dist.total_schools,
                    "total_students": db_dist.total_students,
                    "total_teachers": db_dist.total_teachers,
                    "pgi_score": db_dist.pgi_score,
                    "pgi_grade": db_dist.pgi_grade,
                    "cluster_label": db_dist.cluster_label,
                    "is_anomaly": db_dist.is_anomaly,
                    "is_mapped": True,
                })
            else:
                props.update({
                    "district_name": geo_dist,
                    "state_name": resolved_state,
                    "metric_name": metric,
                    "metric_value": None,
                    "cluster_label": "Split/Unmapped Boundary",
                    "is_anomaly": False,
                    "is_mapped": False,
                })

            enriched_features.append({
                "type": feat.get("type", "Feature"),
                "geometry": feat.get("geometry"),
                "properties": props,
            })

        return {"type": "FeatureCollection", "features": enriched_features}

    @staticmethod
    def get_geojson(
        db: Session,
        metric: str = "overall_literacy",
        state_filter: Optional[str] = None,
        dataset: str = "historical_2015_16",
    ) -> Dict[str, Any]:
        """Return India district GeoJSON enriched with dynamic live metrics (supports historical & UDISE+ 2025-26)."""
        if not os.path.exists(GEOJSON_PATH):
            raise FileNotFoundError(f"GeoJSON file not found at {GEOJSON_PATH}")

        if dataset == "udise_2025_26":
            return GeoService._get_modern_geojson(db=db, metric=metric, state_filter=state_filter)

        with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
            geojson = json.load(f)

        # Load all districts so state-scoped lookup works cleanly even for Telangana / renamed states
        districts = db.query(District).all()

        scoped_lookup: Dict[Tuple[str, str], District] = {}
        global_lookup: Dict[str, District] = {}
        for d in districts:
            st_key = normalize_key(d.state_name)
            d_key = normalize_key(d.name)
            scoped_lookup[(st_key, d_key)] = d
            if d_key not in global_lookup:
                global_lookup[d_key] = d
            if d.district_code:
                global_lookup[normalize_key(d.district_code)] = d

        enriched_features = []
        for feat in geojson.get("features", []):
            props = dict(feat.get("properties", {}))
            geo_dist = props.get("NAME_2", "")
            raw_geo_state = props.get("NAME_1", "")
            resolved_state = GeoService._resolve_geo_state(raw_geo_state, geo_dist)

            if state_filter and state_filter != "All":
                if normalize_key(resolved_state) != normalize_key(state_filter):
                    continue

            norm_state = normalize_key(resolved_state)
            norm_dist = normalize_key(geo_dist)

            # Check state-specific override first, then general alias, then raw normalized key
            target_key = STATE_DISTRICT_OVERRIDES.get(
                (norm_state, norm_dist),
                DISTRICT_ALIASES.get(norm_dist, norm_dist)
            )

            db_dist = (
                scoped_lookup.get((norm_state, target_key))
                or scoped_lookup.get((norm_state, norm_dist))
                or global_lookup.get(target_key)
                or global_lookup.get(norm_dist)
            )

            geo_id = f"{raw_geo_state}::{geo_dist}"
            props["geo_id"] = geo_id

            if db_dist:
                raw_val = getattr(db_dist, metric, None)
                val = round(float(raw_val), 2) if raw_val is not None else None
                props.update({
                    "district_id": db_dist.id,
                    "district_name": db_dist.name,
                    "state_name": db_dist.state_name,
                    "metric_name": metric,
                    "metric_value": val,
                    "overall_literacy": round(float(db_dist.overall_literacy), 1) if db_dist.overall_literacy is not None else None,
                    "male_literacy": round(float(db_dist.male_literacy), 1) if db_dist.male_literacy is not None else None,
                    "female_literacy": round(float(db_dist.female_literacy), 1) if db_dist.female_literacy is not None else None,
                    "population": int(db_dist.population) if db_dist.population is not None else None,
                    "urban_pop_pct": round(float(db_dist.urban_pop_pct), 1) if db_dist.urban_pop_pct is not None else None,
                    "schools_with_electricity_pct": round(float(db_dist.schools_with_electricity_pct or 0.0), 1),
                    "schools_with_water_pct": round(float(db_dist.schools_with_water_pct or 0.0), 1),
                    "schools_with_computer_pct": round(float(db_dist.schools_with_computer_pct or 0.0), 1),
                    "schools_with_girls_toilet_pct": round(float(db_dist.schools_with_girls_toilet_pct or 0.0), 1),
                    "pupil_teacher_ratio": round(float(db_dist.pupil_teacher_ratio or 0.0), 1),
                    "estimated_income_inr": round(float(db_dist.estimated_household_income_annual or 0.0), 0),
                    "composite_index": round(float(db_dist.composite_educational_index or 0.0), 1),
                    "dropout_risk_index": round(float(db_dist.dropout_risk_index or 0.0), 1),
                    "cluster_label": db_dist.cluster_label,
                    "is_anomaly": db_dist.is_anomaly,
                    "anomaly_severity": db_dist.anomaly_severity,
                    "is_mapped": True,
                })
            else:
                props.update({
                    "district_name": geo_dist,
                    "state_name": resolved_state,
                    "metric_name": metric,
                    "metric_value": None,
                    "overall_literacy": None,
                    "composite_index": None,
                    "cluster_label": "Unmapped",
                    "is_anomaly": False,
                    "is_mapped": False,
                })

            feat_copy = {
                "type": feat.get("type", "Feature"),
                "geometry": feat.get("geometry"),
                "properties": props,
            }
            enriched_features.append(feat_copy)

        return {
            "type": "FeatureCollection",
            "features": enriched_features,
        }

    @staticmethod
    def get_district_choropleth_data(db: Session, metric: str = "overall_literacy", state_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return flat list of district records for Plotly choropleth rendering."""
        query = db.query(District)
        if state_filter and state_filter != "All":
            query = query.filter(District.state_name == state_filter)
        districts = query.all()

        results = []
        for d in districts:
            val = getattr(d, metric, None)
            results.append({
                "id": d.id,
                "district_name": d.name,
                "state_name": d.state_name,
                "value": round(float(val), 2) if val is not None else None,
                "overall_literacy": d.overall_literacy,
                "male_literacy": d.male_literacy,
                "female_literacy": d.female_literacy,
                "urban_pct": d.urban_pop_pct,
                "income_inr": d.estimated_household_income_annual,
                "composite_index": d.composite_educational_index,
                "cluster_label": d.cluster_label,
                "is_anomaly": d.is_anomaly,
            })
        return results
