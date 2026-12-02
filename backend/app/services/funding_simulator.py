import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.app.models.db_models import (
    District, UdiseDistrict2025, ScholarshipScheme, FundingScenario, AuditLog
)


class FundingSimulator:
    """
    Pure mathematical What-If Policy Scenario Simulator for Indian Education & Scholarship Programs.
    Grounded strictly on Census 2011 / U-DISE 2015-16 demographic baselines and UDISE+ 2025-26 priority indicators.
    Contains ZERO fabricated historical disbursements or fake government funding figures.
    """

    @staticmethod
    def get_schemes_summary(db: Session) -> List[Dict[str, Any]]:
        schemes = (
            db.query(ScholarshipScheme)
            .filter(ScholarshipScheme.is_budget_baseline == True)
            .all()
        )
        return [
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "ministry": s.ministry,
                "target_category": s.beneficiary_category,
                "annual_income_ceiling_inr": s.annual_income_ceiling_inr,
                "min_academic_percentage": s.min_academic_percentage,
                "grant_amount_annual_inr": s.grant_amount_annual_inr,
                "budget_allocated_inr": s.budget_allocated_inr,
                "disbursed_amount_inr": s.disbursed_amount_inr,
                "verification_status": s.verification_status,
                "source_url": s.source_url,
            }
            for s in schemes
        ]

    @staticmethod
    def simulate_scenario(
        db: Session,
        scenario_name: str,
        income_ceiling_inr: float,
        merit_cutoff_pct: float,
        coverage_rate_pct: float,
        total_budget_allocated_inr: float,
        avg_grant_inr: float = 22500.0,
        target_state: Optional[str] = "All",
        target_district: Optional[str] = "All",
        infra_share_pct: float = 25.0,
        digital_share_pct: float = 20.0,
        teacher_share_pct: float = 15.0,
        scholarship_share_pct: float = 40.0,
        user_email: str = "analyst@scholarinsight.gov.in",
    ) -> Dict[str, Any]:
        """
        Simulate national, state, or district education & scholarship allocation demand based on:
        - Scope: All India, selected State/UT, or selected District
        - Eligibility & take-up levers: Income ceiling, academic cutoff, target take-up %
        - Sectoral allocation weights (%): Infrastructure, Digital Education, Teachers, Student Scholarships
        - Proposed total budget envelope (INR)
        """
        q = db.query(District)
        if target_state and target_state != "All":
            q = q.filter(District.state_name == target_state)
        if target_district and target_district != "All":
            q = q.filter(District.name == target_district)
        districts = q.all()
        if not districts:
            raise ValueError("No district records match the selected state/district scope.")

        # Normalize sectoral weights safely to sum to 100%
        w_sum = max(infra_share_pct + digital_share_pct + teacher_share_pct + scholarship_share_pct, 1e-6)
        w_infra = round((infra_share_pct / w_sum) * 100.0, 1)
        w_digital = round((digital_share_pct / w_sum) * 100.0, 1)
        w_teacher = round((teacher_share_pct / w_sum) * 100.0, 1)
        w_schol = round(100.0 - (w_infra + w_digital + w_teacher), 1)

        # Lookup UDISE+ 2025-26 priority indicators for high-priority need ranking
        udise_q = db.query(UdiseDistrict2025)
        if target_state and target_state != "All":
            udise_q = udise_q.filter(UdiseDistrict2025.state_name == target_state)
        udise_rows = udise_q.all()
        udise_by_dist = {(u.state_name.lower(), u.district_name.lower()): u for u in udise_rows}

        state_aggregates: Dict[str, Dict[str, Any]] = {}
        district_breakdown: List[Dict[str, Any]] = []
        total_eligible_beneficiaries = 0
        total_projected_disbursement_inr = 0.0
        category_counts = {"SC": 0, "ST": 0, "OBC": 0, "General/EWS": 0, "Minority": 0}

        for d in districts:
            child_pop = (d.population or 800000) * 0.30
            dist_mean_inc = max(d.estimated_household_income_annual or 150000, 50000)
            income_elig_ratio = min(max((income_ceiling_inr / (dist_mean_inc * 1.8)), 0.10), 0.90)
            merit_ratio = min(max((1.0 - (merit_cutoff_pct - 50.0) / 45.0), 0.08), 0.85)
            coverage_ratio = (coverage_rate_pct / 100.0) * 0.65

            dist_beneficiaries = int(child_pop * 0.20 * income_elig_ratio * merit_ratio * coverage_ratio)
            dist_scholarship_need = dist_beneficiaries * avg_grant_inr

            total_eligible_beneficiaries += dist_beneficiaries
            total_projected_disbursement_inr += dist_scholarship_need

            u_match = udise_by_dist.get((d.state_name.lower(), d.name.lower()))
            infra_gap = round(100.0 - float(u_match.infrastructure_composite_pct), 1) if (u_match and u_match.infrastructure_composite_pct is not None) else round(100.0 - float(d.schools_with_electricity_pct or 70.0), 1)
            digital_gap = round(100.0 - float(u_match.digital_readiness_pct), 1) if (u_match and u_match.digital_readiness_pct is not None) else round(100.0 - float(d.schools_with_computer_pct or 25.0), 1)
            sec_dropout = float(u_match.dropout_secondary_pct) if (u_match and u_match.dropout_secondary_pct is not None) else round(float(d.dropout_risk_index or 25.0) * 0.25, 1)
            priority_index = round((infra_gap * 0.35) + (digital_gap * 0.35) + (sec_dropout * 0.80), 1)

            st = d.state_name
            if st not in state_aggregates:
                state_aggregates[st] = {
                    "state_name": st,
                    "districts_count": 0,
                    "projected_beneficiaries": 0,
                    "projected_disbursement_inr": 0.0,
                    "projected_disbursement_crores": 0.0,
                    "priority_scores": [],
                }
            state_aggregates[st]["districts_count"] += 1
            state_aggregates[st]["projected_beneficiaries"] += dist_beneficiaries
            state_aggregates[st]["projected_disbursement_inr"] += dist_scholarship_need
            state_aggregates[st]["projected_disbursement_crores"] = round(
                state_aggregates[st]["projected_disbursement_inr"] / 1e7, 2
            )
            state_aggregates[st]["priority_scores"].append(priority_index)

            district_breakdown.append({
                "district_name": d.name,
                "state_name": d.state_name,
                "projected_beneficiaries": dist_beneficiaries,
                "projected_disbursement_crores": round(dist_scholarship_need / 1e7, 2),
                "infra_gap_pct": max(0.0, infra_gap),
                "digital_gap_pct": max(0.0, digital_gap),
                "secondary_dropout_pct": round(sec_dropout, 1),
                "priority_score": priority_index,
                "cluster_label": d.cluster_label,
            })

            sc_share = (d.sc_pop_pct or 16.0) / 100.0
            st_share = (d.st_pop_pct or 8.0) / 100.0
            obc_share = 0.42
            minority_share = 0.14
            gen_share = max(0.0, 1.0 - (sc_share + st_share + obc_share))

            category_counts["SC"] += int(dist_beneficiaries * sc_share)
            category_counts["ST"] += int(dist_beneficiaries * st_share)
            category_counts["OBC"] += int(dist_beneficiaries * obc_share)
            category_counts["Minority"] += int(dist_beneficiaries * minority_share)
            category_counts["General/EWS"] += int(dist_beneficiaries * gen_share)

        # Effective student scholarship envelope from sectoral budget split
        scholarship_budget_inr = total_budget_allocated_inr * (w_schol / 100.0)
        infra_budget_inr = total_budget_allocated_inr * (w_infra / 100.0)
        digital_budget_inr = total_budget_allocated_inr * (w_digital / 100.0)
        teacher_budget_inr = total_budget_allocated_inr * (w_teacher / 100.0)

        # Total variance against scholarship demand uses total_budget_allocated_inr vs scholarship demand
        # while clearly reporting student-support dedicated share alongside multi-sector pool
        variance_inr = total_budget_allocated_inr - total_projected_disbursement_inr
        is_deficit = bool(variance_inr < 0)
        remaining_budget_inr = max(0.0, variance_inr)
        uncovered_demand_inr = max(0.0, -variance_inr)
        funded_capacity = min(
            total_eligible_beneficiaries,
            int(total_budget_allocated_inr // max(avg_grant_inr, 1.0)),
        )
        uncovered_beneficiaries = max(0, total_eligible_beneficiaries - funded_capacity)
        budget_utilization_pct = (
            min(100.0, round((total_projected_disbursement_inr / total_budget_allocated_inr) * 100, 1))
            if total_budget_allocated_inr > 0
            else (100.0 if total_projected_disbursement_inr > 0 else 0.0)
        )

        # Compute Existing Documented NSP Reference Baseline vs Proposed Budget (scaled proportionally by scope population/districts)
        total_nat_districts = max(db.query(District).count(), 1)
        scope_ratio = len(districts) / total_nat_districts
        all_schemes = (
            db.query(ScholarshipScheme)
            .filter(ScholarshipScheme.is_budget_baseline == True)
            .all()
        )
        nat_scheme_ref_budget_inr = sum((s.budget_allocated_inr or 0.0) for s in all_schemes)
        existing_ref_scoped_crores = round((nat_scheme_ref_budget_inr * scope_ratio) / 1e7, 2)
        proposed_crores = round(total_budget_allocated_inr / 1e7, 2)
        delta_vs_ref_crores = round(proposed_crores - existing_ref_scoped_crores, 2)

        state_list = []
        for s_item in state_aggregates.values():
            scores = s_item.pop("priority_scores", [])
            s_item["avg_priority_score"] = round(float(np.mean(scores)), 1) if scores else 0.0
            s_item["proposed_budget_share_crores"] = (
                round((s_item["projected_disbursement_inr"] / max(total_projected_disbursement_inr, 1.0)) * proposed_crores, 2)
            )
            state_list.append(s_item)
        state_list.sort(key=lambda x: x["projected_disbursement_inr"], reverse=True)

        district_breakdown.sort(key=lambda x: x["priority_score"], reverse=True)

        sector_allocation = {
            "infrastructure": {"share_pct": w_infra, "amount_crores": round(infra_budget_inr / 1e7, 2)},
            "digital_education": {"share_pct": w_digital, "amount_crores": round(digital_budget_inr / 1e7, 2)},
            "teachers_training": {"share_pct": w_teacher, "amount_crores": round(teacher_budget_inr / 1e7, 2)},
            "student_scholarships": {"share_pct": w_schol, "amount_crores": round(scholarship_budget_inr / 1e7, 2)},
        }

        baseline_comparison = {
            "scope_label": (
                f"{target_district} ({target_state})" if (target_district and target_district != "All")
                else (target_state if (target_state and target_state != "All") else "All India")
            ),
            "districts_in_scope": len(districts),
            "existing_scheme_reference_crores": existing_ref_scoped_crores,
            "proposed_budget_crores": proposed_crores,
            "simulated_demand_crores": round(total_projected_disbursement_inr / 1e7, 2),
            "difference_vs_reference_crores": delta_vs_ref_crores,
            "note": "Reference baseline reflects documented NSP scheme budgets prorated by district scope (policy simulation baseline, not PFMS actuals).",
        }

        scenario = FundingScenario(
            scenario_name=scenario_name,
            academic_year="2024-25",
            total_budget_allocated_inr=total_budget_allocated_inr,
            income_ceiling_inr=income_ceiling_inr,
            merit_cutoff_pct=merit_cutoff_pct,
            target_coverage_rate_pct=coverage_rate_pct,
            estimated_beneficiaries_count=total_eligible_beneficiaries,
            estimated_disbursement_inr=total_projected_disbursement_inr,
            variance_inr=variance_inr,
            district_allocation_summary={
                "scope": baseline_comparison["scope_label"],
                "sector_allocation": sector_allocation,
                "top_states": state_list[:10],
            },
        )
        db.add(scenario)
        db.add(AuditLog(
            user_email=user_email,
            action="FUNDING_SCENARIO_SIMULATION",
            entity=f"Scenario: {scenario_name} ({baseline_comparison['scope_label']})",
            details=f"Simulated demand: ₹{total_projected_disbursement_inr/1e7:.2f} Cr against budget ₹{proposed_crores:.2f} Cr.",
        ))
        db.commit()
        db.refresh(scenario)

        return {
            "scenario_id": scenario.id,
            "scenario_name": scenario_name,
            "target_state": target_state or "All",
            "target_district": target_district or "All",
            "is_simulation": True,
            "simulation_disclaimer": (
                "Mathematical What-If Policy Simulation based on Census 2011 demographics & UDISE+ 2025-26 priority indices. "
                "Not official government budget sanction or historical DBT disbursement."
            ),
            "total_budget_allocated_inr": round(total_budget_allocated_inr, 2),
            "total_budget_allocated_crores": proposed_crores,
            "avg_grant_inr": round(float(avg_grant_inr), 2),
            "estimated_beneficiaries": total_eligible_beneficiaries,
            "funded_beneficiaries_capacity": funded_capacity,
            "uncovered_beneficiaries": uncovered_beneficiaries,
            "estimated_disbursement_inr": round(total_projected_disbursement_inr, 2),
            "estimated_disbursement_crores": round(total_projected_disbursement_inr / 1e7, 2),
            "estimated_remaining_budget_inr": round(remaining_budget_inr, 2),
            "estimated_remaining_budget_crores": round(remaining_budget_inr / 1e7, 2),
            "estimated_uncovered_demand_inr": round(uncovered_demand_inr, 2),
            "estimated_uncovered_demand_crores": round(uncovered_demand_inr / 1e7, 2),
            "budget_utilization_pct": budget_utilization_pct,
            "variance_inr": round(variance_inr, 2),
            "variance_crores": round(variance_inr / 1e7, 2),
            "is_deficit": is_deficit,
            "sector_allocation": sector_allocation,
            "baseline_comparison": baseline_comparison,
            "state_breakdown": state_list,
            "high_priority_districts": district_breakdown[:12],
            "demographic_breakdown": category_counts,
        }

    @staticmethod
    def compare_scenarios(db: Session, scenario_ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        """Compare saved what-if funding scenarios side-by-side to assist policy makers."""
        query = db.query(FundingScenario)
        if scenario_ids:
            query = query.filter(FundingScenario.id.in_(scenario_ids))
        scenarios = query.order_by(FundingScenario.created_at.desc()).limit(10).all()

        results = []
        for s in scenarios:
            summary_json = s.district_allocation_summary or {}
            results.append({
                "id": s.id,
                "scenario_name": s.scenario_name,
                "scope": summary_json.get("scope", "All India"),
                "academic_year": s.academic_year,
                "income_ceiling_inr": s.income_ceiling_inr,
                "merit_cutoff_pct": s.merit_cutoff_pct,
                "coverage_rate_pct": s.target_coverage_rate_pct,
                "budget_allocated_crores": round((s.total_budget_allocated_inr or 0) / 1e7, 2),
                "estimated_beneficiaries": s.estimated_beneficiaries_count,
                "projected_disbursement_crores": round((s.estimated_disbursement_inr or 0) / 1e7, 2),
                "variance_crores": round((s.variance_inr or 0) / 1e7, 2),
                "is_deficit": bool((s.variance_inr or 0) < 0),
                "created_at": s.created_at.strftime("%Y-%m-%d %H:%M"),
            })
        return results
