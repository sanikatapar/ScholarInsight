import os
import io
import datetime
import pandas as pd
from typing import Dict, Any, List
from sqlalchemy.orm import Session
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# Disable lxml backend in openpyxl to prevent stream serialization errors on Windows BytesIO
openpyxl.LXML = False
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable, Image
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend.app.core.config import settings
from backend.app.models.db_models import (
    District, State, ScholarshipScheme, AnomalyRecord, MLModel,
    UdiseStateStat, UdiseDistrict2025, AisheStateStat, PlfsLiteracy2025, PlfsEducationEmployment2025
)

class ReportGenerator:
    @staticmethod
    def _normalize_scope(state: str = "All"):
        if state and state.strip().lower() not in ("all", "all india", ""):
            return state.strip()
        return None

    @staticmethod
    def generate_excel_summary(db: Session, state: str = "All") -> io.BytesIO:
        """Generate comprehensive multi-tab Excel workbook with formatted sheets."""
        wb = Workbook()
        scope_state = ReportGenerator._normalize_scope(state)
        scope_label = scope_state or "All India"
        
        # Styles (Deep Navy & Slate palette)
        header_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        title_font = Font(name="Calibri", size=14, bold=True, color="0F2942")
        bold_font = Font(name="Calibri", size=10, bold=True)
        thin_border = Border(
            left=Side(style='thin', color='E5E7EB'),
            right=Side(style='thin', color='E5E7EB'),
            top=Side(style='thin', color='E5E7EB'),
            bottom=Side(style='thin', color='E5E7EB')
        )

        # Tab 1: Executive KPI Summary
        ws1 = wb.active
        ws1.title = "Executive Summary"
        ws1.append(["SCHOLARINSIGHT: Indian Education & Scholarship Analytics Report"])
        ws1.cell(row=1, column=1).font = title_font
        ws1.append([f"Applied Scope: {scope_label} | Generated: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')} | Sources: UDISE+ 2025-26, AISHE 2023-24, PLFS 2025, Census 2011 & U-DISE 2015-16"])
        ws1.append([])

        districts_q = db.query(District)
        udise_q = db.query(UdiseDistrict2025)
        aishe_q = db.query(AisheStateStat)
        anomaly_q = db.query(AnomalyRecord)
        if scope_state:
            districts_q = districts_q.filter(District.state_name == scope_state)
            udise_q = udise_q.filter(UdiseDistrict2025.state_name == scope_state)
            aishe_q = aishe_q.filter(AisheStateStat.state_name == scope_state)
            anomaly_q = anomaly_q.filter(AnomalyRecord.state_name == scope_state)

        districts = districts_q.all()
        udise_26 = udise_q.all()
        udise_ind = (
            db.query(UdiseStateStat).filter(UdiseStateStat.year == "2025-26", UdiseStateStat.state_name == scope_state).first()
            if scope_state
            else db.query(UdiseStateStat).filter(UdiseStateStat.year == "2025-26", UdiseStateStat.is_all_india == True).first()
        )
        aishe_ind = db.query(AisheStateStat).filter(AisheStateStat.state_name == scope_label).first()
        aishe_states = aishe_q.all()
        plfs_ind = db.query(PlfsLiteracy2025).filter(PlfsLiteracy2025.state_name == scope_label, PlfsLiteracy2025.sector == "rural+urban").first()
        plfs_grad = db.query(PlfsEducationEmployment2025).filter(
            PlfsEducationEmployment2025.state_name == scope_label,
            PlfsEducationEmployment2025.sector == "rural+urban",
            PlfsEducationEmployment2025.gender == "person",
            PlfsEducationEmployment2025.education_level == "graduate"
        ).first()
        schemes = db.query(ScholarshipScheme).all()
        anomalies = anomaly_q.all()
        central_schemes_cnt = sum(1 for s in schemes if (s.scheme_scope or "Central") == "Central")
        state_schemes_cnt = sum(1 for s in schemes if s.scheme_scope == "State")

        total_pop = sum(d.population for d in districts if d.population is not None)
        lit_vals = [d.overall_literacy for d in districts if d.overall_literacy is not None and d.overall_literacy > 0]
        avg_lit = sum(lit_vals) / max(len(lit_vals), 1)
        total_demand = sum(d.scholarship_demand_potential_inr or 0 for d in districts)
        total_budget = sum(s.budget_allocated_inr or 0 for s in schemes)

        kpi_data = [
            ["Metric Name", "Analyzed Value", "Context / Units"],
            ["UDISE+ 2025-26 Districts", len(udise_26), "All 36 States & UTs (Latest Official UDISE+)"],
            ["UDISE+ 2025-26 Schools", f"{udise_ind.total_schools:,}" if udise_ind else "N/A", "Foundational to Class 12 (DoSEL)"],
            ["UDISE+ 2025-26 Students / Teachers", f"{udise_ind.total_students:,} / {udise_ind.total_teachers:,}" if udise_ind else "N/A", f"National PTR {udise_ind.overall_ptr}" if udise_ind else ""],
            ["AISHE 2023-24 HEIs / Enrolment", f"{aishe_ind.total_institutions_registered:,} / {aishe_ind.enrolment_total:,}" if aishe_ind else "N/A", f"GER {aishe_ind.ger_total}% | GPI {aishe_ind.gpi_all}" if aishe_ind else ""],
            ["PLFS 2025 Literacy (Age 7+)", f"{plfs_ind.person_literacy_7plus}%" if plfs_ind else "N/A", f"Male {plfs_ind.male_literacy_7plus}% | Female {plfs_ind.female_literacy_7plus}%" if plfs_ind else ""],
            ["PLFS 2025 Graduate Unemployment", f"{plfs_grad.ur}%" if plfs_grad else "N/A", f"Graduate LFPR {plfs_grad.lfpr}% (Jan-Dec 2025)" if plfs_grad else ""],
            ["Historical Districts Baseline", len(districts), f"U-DISE 2015-16 & Census 2011 (Mean Lit {avg_lit:.2f}%)"],
            ["Active Scholarship Schemes", len(schemes), f"{central_schemes_cnt} Central, {state_schemes_cnt} State/UT | Ref Budget INR {total_budget/1e7:,.2f} Cr | Est. Demand INR {total_demand/1e7:,.2f} Cr"],
            ["Statistical Verification Flags", len(anomalies), "Isolation Forest Audit Verification Queue"]
        ]

        for r_idx, row in enumerate(kpi_data, start=4):
            ws1.append(row)
            if r_idx == 4:
                for c_idx in range(1, 4):
                    cell = ws1.cell(row=r_idx, column=c_idx)
                    cell.fill = header_fill
                    cell.font = header_font
            else:
                for c_idx in range(1, 4):
                    cell = ws1.cell(row=r_idx, column=c_idx)
                    cell.border = thin_border
                    if c_idx == 1:
                        cell.font = bold_font

        # Tab 2: District Master Data
        ws2 = wb.create_sheet(title="District Analytics")
        headers = [
            "State Name", "District Name", "Population", "Urban %", "Overall Lit %",
            "Female Lit %", "Water Fac %", "Elec Fac %", "Girls Toilet %",
            "PTR", "Est. Income (INR)", "Composite Index", "Cluster Label", "Verification Flag"
        ]
        ws2.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws2.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font

        for d in districts:
            ws2.append([
                d.state_name, d.name, d.population, round(d.urban_pop_pct or 0, 1),
                round(d.overall_literacy or 0, 1), round(d.female_literacy or 0, 1),
                round(d.schools_with_water_pct or 0, 1), round(d.schools_with_electricity_pct or 0, 1),
                round(d.schools_with_girls_toilet_pct or 0, 1), round(d.pupil_teacher_ratio or 0, 1),
                round(d.estimated_household_income_annual or 0, 0), round(d.composite_educational_index or 0, 1),
                d.cluster_label, "Flagged" if d.is_anomaly else "Normal"
            ])

        # Tab 3: Scholarship Schemes
        ws3 = wb.create_sheet(title="Scholarship Directory")
        scheme_headers = [
            "Scheme Code", "Scheme Name", "Scope", "Eligible States / UT", "Ministry / Dept", "Category", "Level",
            "Income Cap (INR)", "Min Academic %", "Grant (INR/Yr)", "Budget Ref (Cr)", "Target Beneficiaries"
        ]
        ws3.append(scheme_headers)
        for col_idx in range(1, len(scheme_headers) + 1):
            cell = ws3.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font

        for s in schemes:
            ws3.append([
                s.code,
                s.name,
                s.scheme_scope or "Central",
                s.eligible_states or "All India",
                s.ministry,
                s.beneficiary_category,
                s.level,
                s.annual_income_ceiling_inr if (s.has_income_cap and (s.annual_income_ceiling_inr or 0) > 0) else "No Income Cap",
                s.min_academic_percentage if (s.min_academic_percentage or 0) > 0 else "Qualifying Pass",
                s.grant_amount_annual_inr if (s.grant_amount_annual_inr or 0) > 0 else "Variable / Waiver",
                round((s.budget_allocated_inr or 0) / 1e7, 2),
                s.total_beneficiaries_target or 0
            ])

        # Tab 4: UDISE+ 2025-26 Modern Districts (784)
        ws4 = wb.create_sheet(title="UDISE+ 2025-26 Districts")
        u26_headers = [
            "State Name", "District Name", "Total Schools", "Total Students", "Total Teachers",
            "PTR", "Electricity %", "Drinking Water %", "Girls Toilet %",
            "Computer %", "Internet %", "Smart Class %", "Dropout Sec %", "PGI-D Score", "PGI Grade"
        ]
        ws4.append(u26_headers)
        for col_idx in range(1, len(u26_headers) + 1):
            cell = ws4.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
        for u in udise_26:
            ws4.append([
                u.state_name, u.district_name, u.total_schools, u.total_students, u.total_teachers,
                u.overall_ptr, u.electricity_pct, u.drinking_water_pct, u.girls_toilet_pct,
                u.computer_pct, u.internet_pct, u.smart_classroom_func_pct,
                u.dropout_secondary_pct, u.pgi_score, u.pgi_grade
            ])

        # Tab 5: AISHE 2023-24 Higher Education
        ws5 = wb.create_sheet(title="AISHE 2023-24 Higher Ed")
        aishe_headers = [
            "State/UT", "Universities", "Colleges", "Standalone Inst.", "Total Enrolment",
            "Male Enrolment", "Female Enrolment", "GER Total %", "GPI (All)", "Teachers Total", "PTR (All)"
        ]
        ws5.append(aishe_headers)
        for col_idx in range(1, len(aishe_headers) + 1):
            cell = ws5.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
        for a in aishe_states:
            ws5.append([
                a.state_name, a.universities_registered, a.colleges_registered, a.standalone_registered,
                a.enrolment_total, a.enrolment_male, a.enrolment_female,
                a.ger_total, a.gpi_all, a.teachers_total, a.ptr_all_institutions
            ])

        # Tab 6: ML Models & Methodology Limitations
        ws6 = wb.create_sheet(title="ML & Limitations")
        ml_headers = ["Model Name", "Algorithm", "Task Type", "Target Variable", "Test Score", "CV Mean", "Key Metrics", "Trained At"]
        ws6.append(ml_headers)
        for col_idx in range(1, len(ml_headers) + 1):
            cell = ws6.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
        ml_models = db.query(MLModel).order_by(MLModel.created_at.desc()).all()
        for m in ml_models:
            mets = m.metrics or {}
            cv_val = mets.get("cv_mean_r2") if m.task_type == "regression" else mets.get("cv_mean")
            summary_str = (
                f"R2={mets.get('r2_score')} | MSE={mets.get('mse')} | RMSE={mets.get('rmse')} | MAE={mets.get('mae')}"
                if m.task_type == "regression"
                else f"Acc={mets.get('accuracy')} | F1={mets.get('f1_score')} | Prec={mets.get('precision')}"
            )
            ws6.append([
                m.model_name, m.algorithm, m.task_type, m.target_variable,
                round(float(m.test_score or 0), 4), cv_val, summary_str,
                m.created_at.strftime("%Y-%m-%d %H:%M") if m.created_at else ""
            ])
        ws6.append([])
        ws6.append(["Limitations & Analytical Notes", "Details"])
        ws6.append(["Historical Baseline Districts", "680 districts reflect Census 2011 and U-DISE 2015-16 (retained as historical baseline, not merged with 2025-26 rows)."])
        ws6.append(["Funding Simulator Disclaimer", "Policy demand estimates use Census demographic proxies and are simulations, not official disbursement records."])
        ws6.append(["Statistical Correlation Note", "Correlation coefficients measure linear statistical association and do not establish causal relationships."])
        ws6.append(["Scholarship Eligibility Notice", "Eligibility checks reflect documented scheme criteria; final verification rests with the official scholarship authority."])

        # Auto-fit column widths
        for ws in [ws1, ws2, ws3, ws4, ws5, ws6]:
            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    @staticmethod
    def generate_pdf_report(db: Session, state: str = "All") -> io.BytesIO:
        """Generate high-resolution executive policy and audit report in PDF format."""
        scope_state = ReportGenerator._normalize_scope(state)
        scope_label = scope_state or "All India"
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0F2942")
        )
        subtitle_style = ParagraphStyle(
            'DocSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#475569")
        )
        h2_style = ParagraphStyle(
            'H2',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=12,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#334155")
        )
        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11
        )

        elements = []

        # Header Title
        elements.append(Paragraph("SCHOLARINSIGHT", title_style))
        elements.append(Paragraph(f"Indian Education &amp; Scholarship Analytics Summary Report — Scope: {scope_label}", subtitle_style))
        elements.append(Paragraph(f"Generated: {datetime.date.today().strftime('%B %d, %Y')} | Official Sources: UDISE+ 2025-26, AISHE 2023-24, PLFS 2025 &amp; Census/U-DISE Baselines", subtitle_style))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1E3A5F"), spaceAfter=15))

        # Executive Summary
        elements.append(Paragraph("1. Executive Summary & Dataset Provenance", h2_style))
        summary_text = (
            "SCHOLARINSIGHT integrates latest official government datasets from UDISE+ (2023-24 to 2025-26, 784 districts), "
            "AISHE Final Report (2023-24 higher education), MoSPI PLFS Annual Report (Jan-Dec 2025 literacy and labour outcomes), "
            "and MoHFW Population Projections (2011-2036), alongside retained Census 2011 and U-DISE 2015-16 baselines and NSP scheme rules."
        )
        elements.append(Paragraph(summary_text, body_style))
        elements.append(Spacer(1, 12))

        # KPI Table
        districts = db.query(District).filter(District.state_name == scope_state).all() if scope_state else db.query(District).all()
        udise_26_count = db.query(UdiseDistrict2025).filter(UdiseDistrict2025.state_name == scope_state).count() if scope_state else db.query(UdiseDistrict2025).count()
        udise_ind = (
            db.query(UdiseStateStat).filter(UdiseStateStat.year == "2025-26", UdiseStateStat.state_name == scope_state).first()
            if scope_state
            else db.query(UdiseStateStat).filter(UdiseStateStat.year == "2025-26", UdiseStateStat.is_all_india == True).first()
        )
        aishe_ind = db.query(AisheStateStat).filter(AisheStateStat.state_name == scope_label).first()
        plfs_ind = db.query(PlfsLiteracy2025).filter(PlfsLiteracy2025.state_name == scope_label, PlfsLiteracy2025.sector == "rural+urban").first()
        schemes = db.query(ScholarshipScheme).all()
        anomalies = db.query(AnomalyRecord).filter(AnomalyRecord.state_name == scope_state).all() if scope_state else db.query(AnomalyRecord).all()

        total_pop = sum(d.population for d in districts if d.population is not None)
        lit_vals = [d.overall_literacy for d in districts if d.overall_literacy is not None and d.overall_literacy > 0]
        avg_lit = sum(lit_vals) / max(len(lit_vals), 1)
        total_budget_cr = sum(s.budget_allocated_inr or 0 for s in schemes) / 1e7
        total_demand_cr = sum(d.scholarship_demand_potential_inr or 0 for d in districts) / 1e7

        kpi_table_data = [
            [Paragraph("<b>Analytical Parameter</b>", table_cell_style), Paragraph("<b>Observed Metric</b>", table_cell_style), Paragraph("<b>Provenance / Benchmark</b>", table_cell_style)],
            [Paragraph("UDISE+ 2025-26 Districts & Schools", table_cell_style), Paragraph(f"{udise_26_count} / {udise_ind.total_schools:,}" if udise_ind else str(udise_26_count), table_cell_style), Paragraph(f"Enrolment: {udise_ind.total_students:,} (DoSEL 2025-26)" if udise_ind else "DoSEL 2025-26", table_cell_style)],
            [Paragraph("AISHE 2023-24 Higher Education", table_cell_style), Paragraph(f"GER {aishe_ind.ger_total}% | GPI {aishe_ind.gpi_all}" if aishe_ind else "N/A", table_cell_style), Paragraph(f"{aishe_ind.total_institutions_registered:,} HEIs, {aishe_ind.enrolment_total:,} students" if aishe_ind else "AISHE 2023-24", table_cell_style)],
            [Paragraph("PLFS 2025 Literacy Rate (7+)", table_cell_style), Paragraph(f"{plfs_ind.person_literacy_7plus}%" if plfs_ind else "N/A", table_cell_style), Paragraph(f"Male {plfs_ind.male_literacy_7plus}% | Female {plfs_ind.female_literacy_7plus}% (Jan-Dec 2025)" if plfs_ind else "MoSPI PLFS 2025", table_cell_style)],
            [Paragraph("Historical Baseline Districts", table_cell_style), Paragraph(str(len(districts)), table_cell_style), Paragraph(f"U-DISE 2015-16 & Census 2011 (Mean Lit {avg_lit:.2f}%)", table_cell_style)],
            [Paragraph("Active Scholarship Schemes", table_cell_style), Paragraph(f"{len(schemes)} Total ({sum(1 for s in schemes if (s.scheme_scope or 'Central') == 'Central')} Central, {sum(1 for s in schemes if s.scheme_scope == 'State')} State/UT)", table_cell_style), Paragraph(f"8 NSP Baseline Budgets (INR {total_budget_cr:,.0f} Cr) + MyScheme Catalog", table_cell_style)],
            [Paragraph("Modelled Demand Potential", table_cell_style), Paragraph(f"INR {total_demand_cr:,.2f} Cr", table_cell_style), Paragraph("Demographic Proxy Estimate (Modelled)", table_cell_style)],
            [Paragraph("Statistical Outlier Districts", table_cell_style), Paragraph(str(len(anomalies)), table_cell_style), Paragraph("Isolation Forest Outlier Detection", table_cell_style)]
        ]

        t_kpi = Table(kpi_table_data, colWidths=[2.2*inch, 1.8*inch, 3.2*inch])
        t_kpi.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#EFF6FF")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0F2942")),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT')
        ]))
        elements.append(t_kpi)
        elements.append(Spacer(1, 14))

        # Top Performing vs Aspirational Districts
        elements.append(Paragraph("2. District Priority & Vulnerability Assessment", h2_style))
        valid_districts = [d for d in districts if d.overall_literacy is not None]
        sorted_districts = sorted(valid_districts or districts, key=lambda d: d.composite_educational_index or 0)
        aspirational_5 = sorted_districts[:5]
        developed_5 = sorted_districts[-5:]

        prio_table_data = [
            [Paragraph("<b>Category</b>", table_cell_style), Paragraph("<b>District Name</b>", table_cell_style), Paragraph("<b>State</b>", table_cell_style), Paragraph("<b>Literacy %</b>", table_cell_style), Paragraph("<b>Comp. Index</b>", table_cell_style), Paragraph("<b>Priority Reason</b>", table_cell_style)]
        ]
        for d in aspirational_5:
            prio_table_data.append([
                Paragraph("<font color='#DC2626'><b>High Need</b></font>", table_cell_style),
                Paragraph(d.name, table_cell_style),
                Paragraph(d.state_name, table_cell_style),
                Paragraph(f"{(d.overall_literacy or 0):.1f}%", table_cell_style),
                Paragraph(f"{(d.composite_educational_index or 0):.1f}", table_cell_style),
                Paragraph("Critical infrastructure disparity", table_cell_style)
            ])
        for d in reversed(developed_5):
            prio_table_data.append([
                Paragraph("<font color='#16A34A'><b>Advanced</b></font>", table_cell_style),
                Paragraph(d.name, table_cell_style),
                Paragraph(d.state_name, table_cell_style),
                Paragraph(f"{(d.overall_literacy or 0):.1f}%", table_cell_style),
                Paragraph(f"{(d.composite_educational_index or 0):.1f}", table_cell_style),
                Paragraph("High literacy & facility coverage", table_cell_style)
            ])

        t_prio = Table(prio_table_data, colWidths=[1.1*inch, 1.3*inch, 1.4*inch, 0.9*inch, 0.9*inch, 1.6*inch])
        t_prio.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ]))
        elements.append(t_prio)
        elements.append(Spacer(1, 14))

        # Statistical Findings & Modeling (computed dynamically)
        elements.append(Paragraph("3. Statistical Correlation & Machine Learning Summary", h2_style))
        df_dist = pd.DataFrame([
            {
                "overall_literacy": d.overall_literacy,
                "female_literacy": d.female_literacy,
                "elec": d.schools_with_electricity_pct,
                "comp": d.schools_with_computer_pct,
            }
            for d in districts
            if d.overall_literacy is not None and d.female_literacy is not None
        ])
        r_elec = df_dist["elec"].corr(df_dist["female_literacy"]) if not df_dist.empty else 0.0
        r_comp = df_dist["comp"].corr(df_dist["overall_literacy"]) if not df_dist.empty else 0.0
        ml_models = db.query(MLModel).order_by(MLModel.created_at.desc()).all()
        if ml_models:
            ml_rows = [
                [Paragraph("<b>Model</b>", table_cell_style), Paragraph("<b>Target</b>", table_cell_style), Paragraph("<b>Task</b>", table_cell_style), Paragraph("<b>Test Metric</b>", table_cell_style), Paragraph("<b>Cross-Val</b>", table_cell_style)]
            ]
            for m in ml_models[:6]:
                mets = m.metrics or {}
                if m.task_type == "regression":
                    metric_str = f"R²={mets.get('r2_score', m.test_score):.3f}, RMSE={mets.get('rmse', 'N/A')}, MSE={mets.get('mse', 'N/A')}"
                    cv_str = f"CV R²={mets.get('cv_mean_r2', 'N/A')}"
                else:
                    metric_str = f"Acc={mets.get('accuracy', m.test_score):.3f}, F1={mets.get('f1_score', 'N/A')}"
                    cv_str = f"CV Acc={mets.get('cv_mean', 'N/A')}"
                ml_rows.append([
                    Paragraph(m.algorithm, table_cell_style),
                    Paragraph(m.target_variable, table_cell_style),
                    Paragraph(m.task_type.title(), table_cell_style),
                    Paragraph(metric_str, table_cell_style),
                    Paragraph(cv_str, table_cell_style),
                ])
            t_ml = Table(ml_rows, colWidths=[1.1*inch, 1.8*inch, 0.9*inch, 2.2*inch, 1.2*inch])
            t_ml.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#EFF6FF")),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(t_ml)
            elements.append(Spacer(1, 10))
        ml_summary = (
            f"Computed Pearson correlations across {len(df_dist)} historical baseline districts show school electrification "
            f"correlates at r = {r_elec:.3f} with female literacy, and computer availability correlates at r = {r_comp:.3f} "
            f"with overall literacy (statistical association only, not causal proof)."
        )
        elements.append(Paragraph(ml_summary, body_style))
        elements.append(Spacer(1, 10))

        # Embedded High-Resolution Chart inside PDF (UDISE+ 2025-26 Infrastructure vs Dropout)
        try:
            u26_rows = (
                db.query(UdiseDistrict2025).filter(UdiseDistrict2025.state_name == scope_state).all()
                if scope_state
                else db.query(UdiseDistrict2025).all()
            )
            if u26_rows:
                df_u = pd.DataFrame([
                    {
                        "label": u.district_name if scope_state else u.state_name,
                        "infra": u.infrastructure_composite_pct,
                        "comp": u.computer_pct,
                        "drop": u.dropout_secondary_pct,
                    }
                    for u in u26_rows
                ])
                grouped = df_u.groupby("label", as_index=False)[["infra", "comp", "drop"]].mean().dropna()
                if not grouped.empty:
                    top_plot = grouped.sort_values("drop", ascending=False).head(10)
                    fig, ax = plt.subplots(figsize=(6.8, 2.5), dpi=160)
                    y_pos = range(len(top_plot))
                    ax.barh(y_pos, top_plot["drop"], color="#1E3A5F", height=0.6)
                    ax.set_yticks(list(y_pos))
                    ax.set_yticklabels(top_plot["label"].tolist(), fontsize=7.5)
                    ax.invert_yaxis()
                    ax.set_xlabel("Secondary Dropout Rate (%)", fontsize=8)
                    ax.set_title(f"Top 10 Highest Secondary Dropout Areas — {scope_label} (UDISE+ 2025-26)", fontsize=9, fontweight="bold")
                    ax.grid(axis="x", linestyle="--", alpha=0.4)
                    plt.tight_layout()
                    chart_buf = io.BytesIO()
                    fig.savefig(chart_buf, format="png", dpi=160)
                    plt.close(fig)
                    chart_buf.seek(0)
                    elements.append(Image(chart_buf, width=6.7 * inch, height=2.45 * inch))
                    elements.append(Spacer(1, 10))
        except Exception:
            pass

        # Audit & Limitations Notice
        elements.append(Paragraph("4. Methodological Scope, Limitations & Audit Notice", h2_style))
        anomaly_note = (
            "Limitations: (1) UDISE+ 2025-26 (N=784 districts) and 2011/2015-16 Census/U-DISE baselines (N=680 districts) "
            "are maintained separately to preserve temporal accuracy. (2) Funding projections are mathematical what-if "
            "simulations rather than official disbursement figures. (3) Scholarship checks are indicative; official NSP portals govern final approval. "
            "(4) Detected anomaly flags represent statistical variance from distribution baselines for officer review, not proof of non-compliance."
        )
        elements.append(Paragraph(anomaly_note, body_style))

        # Build Document
        doc.build(elements)
        buffer.seek(0)
        return buffer

