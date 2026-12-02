import os
import sys
import uvicorn

if __name__ == "__main__":
    print("=" * 70)
    print("  SCHOLARINSIGHT: Government Scholarship Analytics and Monitoring System")
    print("  Data Science, Machine Learning & Geospatial Intelligence Platform")
    print("=" * 70)
    print("\nStarting full-stack production server at: http://127.0.0.1:8000")
    print("Interactive API Docs available at:      http://127.0.0.1:8000/docs")
    print("Default demo credentials:")
    print("  - Admin:   admin@scholarinsight.gov.in   / Admin@2026")
    print("  - Analyst: analyst@scholarinsight.gov.in / Analyst@2026")
    print("=" * 70 + "\n")

    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=False)

