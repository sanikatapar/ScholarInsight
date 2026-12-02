from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session
import io
import pandas as pd

from backend.app.core.database import get_db
from backend.app.services.report_generator import ReportGenerator
from backend.app.services.stats_engine import get_districts_dataframe

router = APIRouter(prefix="/reports", tags=["Reports & Analytical Exports"])

@router.get("/excel")
def download_excel_report(db: Session = Depends(get_db)):
    """Generate and stream formatted multi-tab Excel report."""
    output = ReportGenerator.generate_excel_summary(db)
    headers = {
        'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_National_Report_2026.xlsx"'
    }
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers
    )

@router.get("/pdf")
def download_pdf_report(db: Session = Depends(get_db)):
    """Generate and stream publication-quality PDF audit report."""
    output = ReportGenerator.generate_pdf_report(db)
    headers = {
        'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_Executive_Audit_Report.pdf"'
    }
    return Response(
        content=output.getvalue(),
        media_type="application/pdf",
        headers=headers
    )

@router.get("/csv")
def download_csv_data(db: Session = Depends(get_db)):
    """Download cleaned district master analytics as standard CSV."""
    df = get_districts_dataframe(db)
    csv_str = df.to_csv(index=False)
    headers = {
        'Content-Disposition': 'attachment; filename="SCHOLARINSIGHT_Districts_Cleaned.csv"'
    }
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers=headers
    )

