import subprocess
import time
import urllib.request
import urllib.error
import sys

def main():
    print("Starting FastAPI Uvicorn test server on port 8000...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:
        # Wait for server to bind
        time.sleep(3)

        endpoints = [
            ("GET", "http://127.0.0.1:8000/api/health"),
            ("GET", "http://127.0.0.1:8000/api/dashboard/kpi"),
            ("GET", "http://127.0.0.1:8000/api/districts?limit=5"),
            ("GET", "http://127.0.0.1:8000/api/statistics/descriptive?feature=overall_literacy"),
            ("GET", "http://127.0.0.1:8000/api/statistics/histogram?feature=estimated_household_income_annual&bins=20"),
            ("GET", "http://127.0.0.1:8000/api/statistics/boxplot?feature=overall_literacy"),
            ("GET", "http://127.0.0.1:8000/api/statistics/correlation"),
            ("GET", "http://127.0.0.1:8000/api/modern/overview"),
            ("GET", "http://127.0.0.1:8000/api/scholarships"),
            ("GET", "http://127.0.0.1:8000/api/funding/summary"),
            ("GET", "http://127.0.0.1:8000/api/clustering/kmeans?k=4"),
            ("GET", "http://127.0.0.1:8000/api/clustering/pca?n_components=3"),
            ("GET", "http://127.0.0.1:8000/api/anomalies"),
            ("GET", "http://127.0.0.1:8000/api/datasets"),
            ("GET", "http://127.0.0.1:8000/"),  # Production static frontend
        ]

        passed = 0
        for method, url in endpoints:
            try:
                req = urllib.request.Request(url, method=method)
                with urllib.request.urlopen(req, timeout=5) as res:
                    body = res.read()
                    if res.status == 200:
                        print(f" [OK] {method} {url} -> 200 OK ({len(body)} bytes)")
                        passed += 1
                    else:
                        print(f" [FAIL] {method} {url} -> HTTP {res.status}")
            except urllib.error.HTTPError as e:
                print(f" [FAIL] {method} {url} -> HTTP {e.code}: {e.read().decode(errors='ignore')[:150]}")
            except Exception as e:
                print(f" [ERROR] {method} {url} -> {e}")

        print(f"\nLive API Verification Results: {passed}/{len(endpoints)} endpoints succeeded.")
        assert passed == len(endpoints), "Not all endpoints succeeded!"

    finally:
        print("Terminating test server...")
        proc.terminate()
        proc.wait(timeout=5)

if __name__ == "__main__":
    main()

