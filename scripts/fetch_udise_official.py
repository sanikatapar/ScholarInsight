"""
Fetch official public UDISE+ (2025-26, 2024-25, 2023-24) National, State/UT, and District
aggregates from the public UDISE+ Open Services API (dashboard.udiseplus.gov.in).
Only uses unauthenticated /public and /open-services endpoints.
"""
import os
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx

BASE = "https://api.udiseplus.gov.in/open-services/v1.1"
OUT_DIR = os.path.join("data", "raw", "udise")
os.makedirs(OUT_DIR, exist_ok=True)


def fetch_json_post(client: httpx.Client, path: str, payload: dict):
    for attempt in range(3):
        try:
            r = client.post(f"{BASE}/{path}", json=payload, timeout=20.0)
            if r.status_code == 200:
                js = r.json()
                if js.get("status"):
                    return js.get("data")
            return None
        except Exception:
            time.sleep(0.3 * (attempt + 1))
    return None


def main():
    limits = httpx.Limits(max_keepalive_connections=10, max_connections=12)
    with httpx.Client(verify=False, limits=limits) as client:
        # 1. Fetch Academic Year master
        years = client.get(f"{BASE}/acad-year-master/public", timeout=15.0).json()["data"]
        with open(os.path.join(OUT_DIR, "udise_years.json"), "w") as f:
            json.dump(years, f, indent=2)

        # 2. Fetch State-wise data for 2025-26 (12), 2024-25 (11), 2023-24 (10)
        state_records = []
        states_2025_26 = client.get(f"{BASE}/states/12", timeout=15.0).json()["data"]
        with open(os.path.join(OUT_DIR, "udise_states_master_2025_26.json"), "w") as f:
            json.dump(states_2025_26, f, indent=2)

        target_years = [(12, "2025-26"), (11, "2024-25"), (10, "2023-24")]
        for year_id, year_desc in target_years:
            # National record
            nat_hl = fetch_json_post(client, "kpi/edu-highlights", {"yearId": year_id, "regionCode": "100", "regionType": 10, "valueType": 1})
            nat_stu = fetch_json_post(client, "students-summarised-stats/public", {"yearId": year_id, "regionCode": "100", "regionType": 10, "valueType": 1})
            nat_tch = fetch_json_post(client, "teachers-summarised-stats/public", {"yearId": year_id, "regionCode": "100", "regionType": 10, "valueType": 1})
            nat_sch = fetch_json_post(client, "schools-summarised-stats/public", {"yearId": year_id, "regionCode": "100", "regionType": 10, "valueType": 1})
            if nat_hl:
                rec = dict(nat_hl[0])
                rec["yearDesc"] = year_desc
                if nat_stu:
                    rec.update({k: v for k, v in nat_stu[0].items() if k not in rec})
                if nat_tch:
                    rec.update({k: v for k, v in nat_tch[0].items() if k not in rec})
                if nat_sch:
                    rec.update({k: v for k, v in nat_sch[0].items() if k not in rec})
                state_records.append(rec)

            # All 36 States/UTs
            for st in states_2025_26:
                sc = st["udiseStateCode"]
                hl = fetch_json_post(client, "kpi/edu-highlights", {"yearId": year_id, "regionCode": sc, "regionType": 11, "valueType": 1})
                stu = fetch_json_post(client, "students-summarised-stats/public", {"yearId": year_id, "regionCode": sc, "regionType": 11, "valueType": 1})
                tch = fetch_json_post(client, "teachers-summarised-stats/public", {"yearId": year_id, "regionCode": sc, "regionType": 11, "valueType": 1})
                sch = fetch_json_post(client, "schools-summarised-stats/public", {"yearId": year_id, "regionCode": sc, "regionType": 11, "valueType": 1})
                if hl:
                    rec = dict(hl[0])
                    rec["yearDesc"] = year_desc
                    rec["udiseStateCode"] = sc
                    rec["udiseStateName"] = st["udiseStateName"]
                    if stu:
                        rec.update({k: v for k, v in stu[0].items() if k not in rec})
                    if tch:
                        rec.update({k: v for k, v in tch[0].items() if k not in rec})
                    if sch:
                        rec.update({k: v for k, v in sch[0].items() if k not in rec})
                    state_records.append(rec)
            print(f"Fetched national + state stats for {year_desc}")

        with open(os.path.join(OUT_DIR, "udise_state_stats_2023_2026.json"), "w") as f:
            json.dump(state_records, f, indent=2)
        print(f"Saved {len(state_records)} state/national records.")

        # 3. Fetch all districts list for 2025-26 (yearId=12)
        all_districts_meta = []
        for st in states_2025_26:
            sc = st["udiseStateCode"]
            d_resp = client.get(f"{BASE}/districts/{sc}/12", timeout=15.0).json()
            for d in d_resp.get("data", []):
                d["udiseStateCode"] = sc
                d["udiseStateName"] = st["udiseStateName"]
                all_districts_meta.append(d)
        print(f"Total UDISE+ 2025-26 districts discovered: {len(all_districts_meta)}")

        # 4. Fetch kpi/edu-highlights for each district concurrently
        def fetch_dist(d_meta):
            dc = d_meta["udiseDistrictCode"]
            hl = fetch_json_post(client, "kpi/edu-highlights", {"yearId": 12, "regionCode": dc, "regionType": 12, "valueType": 1})
            if hl:
                rec = dict(hl[0])
                rec["udiseStateCode"] = d_meta["udiseStateCode"]
                rec["udiseStateName"] = d_meta["udiseStateName"]
                rec["udiseDistrictCode"] = dc
                rec["udiseDistrictName"] = d_meta["udiseDistrictName"]
                rec["yearDesc"] = "2025-26"
                return rec
            return None

        district_records = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = [pool.submit(fetch_dist, dm) for dm in all_districts_meta]
            for fut in as_completed(futs):
                res = fut.result()
                if res:
                    district_records.append(res)

        district_records.sort(key=lambda x: (x["udiseStateCode"], x["udiseDistrictCode"]))
        with open(os.path.join(OUT_DIR, "udise_district_highlights_2025_26.json"), "w") as f:
            json.dump(district_records, f, indent=2)
        print(f"Saved {len(district_records)} UDISE+ 2025-26 district highlight records.")


if __name__ == "__main__":
    main()

