export interface FeatureMeta {
  key: string;
  label: string;
  shortLabel: string;
  unit: string;
  description?: string;
}

export const FEATURE_META: Record<string, FeatureMeta> = {
  overall_literacy: {
    key: 'overall_literacy',
    label: 'Overall Literacy Rate (%)',
    shortLabel: 'Overall Literacy',
    unit: '%',
  },
  female_literacy: {
    key: 'female_literacy',
    label: 'Female Literacy Rate (%)',
    shortLabel: 'Female Literacy',
    unit: '%',
  },
  male_literacy: {
    key: 'male_literacy',
    label: 'Male Literacy Rate (%)',
    shortLabel: 'Male Literacy',
    unit: '%',
  },
  gender_parity_index: {
    key: 'gender_parity_index',
    label: 'Gender Parity Index (Female/Male)',
    shortLabel: 'Gender Parity',
    unit: 'ratio',
  },
  urban_pop_pct: {
    key: 'urban_pop_pct',
    label: 'Urban Population Share (%)',
    shortLabel: 'Urban Pop',
    unit: '%',
  },
  sc_pop_pct: {
    key: 'sc_pop_pct',
    label: 'SC Population Share (%)',
    shortLabel: 'SC Pop',
    unit: '%',
  },
  st_pop_pct: {
    key: 'st_pop_pct',
    label: 'ST Population Share (%)',
    shortLabel: 'ST Pop',
    unit: '%',
  },
  sex_ratio: {
    key: 'sex_ratio',
    label: 'Sex Ratio (Females per 1,000 Males)',
    shortLabel: 'Sex Ratio',
    unit: 'per 1k',
  },
  population: {
    key: 'population',
    label: 'District Population (Census 2011)',
    shortLabel: 'Population',
    unit: 'people',
  },
  total_schools: {
    key: 'total_schools',
    label: 'Total Schools (U-DISE 2015–16)',
    shortLabel: 'Total Schools',
    unit: 'schools',
  },
  schools_with_water_pct: {
    key: 'schools_with_water_pct',
    label: 'Schools with Drinking Water (%)',
    shortLabel: 'Drinking Water',
    unit: '%',
  },
  schools_with_electricity_pct: {
    key: 'schools_with_electricity_pct',
    label: 'Schools with Electricity (%)',
    shortLabel: 'Electricity',
    unit: '%',
  },
  schools_with_girls_toilet_pct: {
    key: 'schools_with_girls_toilet_pct',
    label: 'Schools with Girls Toilets (%)',
    shortLabel: 'Girls Toilets',
    unit: '%',
  },
  schools_with_computer_pct: {
    key: 'schools_with_computer_pct',
    label: 'Schools with Computers (%)',
    shortLabel: 'Computers',
    unit: '%',
  },
  pupil_teacher_ratio: {
    key: 'pupil_teacher_ratio',
    label: 'School-to-Village Ratio Proxy (PTR Proxy)',
    shortLabel: 'PTR Proxy',
    unit: 'index',
  },
  estimated_household_income_annual: {
    key: 'estimated_household_income_annual',
    label: 'Modelled Income Proxy (₹/yr, Non-Census)',
    shortLabel: 'Income Proxy',
    unit: '₹',
  },
  composite_educational_index: {
    key: 'composite_educational_index',
    label: 'Composite Educational Index (0–100)',
    shortLabel: 'Composite Index',
    unit: '/100',
  },
  dropout_risk_index: {
    key: 'dropout_risk_index',
    label: 'Dropout Vulnerability Index (0–100)',
    shortLabel: 'Dropout Risk',
    unit: '/100',
  },
  scholarship_demand_potential_inr: {
    key: 'scholarship_demand_potential_inr',
    label: 'Modelled Scholarship Demand (₹/yr)',
    shortLabel: 'Demand Proxy',
    unit: '₹',
  },
  // UDISE+ 2025-26 Modern Features
  total_students: {
    key: 'total_students',
    label: 'Total Enrolled Students (2025–26)',
    shortLabel: 'Students',
    unit: 'people',
  },
  total_teachers: {
    key: 'total_teachers',
    label: 'Total School Teachers (2025–26)',
    shortLabel: 'Teachers',
    unit: 'people',
  },
  govt_school_pct: {
    key: 'govt_school_pct',
    label: 'Government School Share (%)',
    shortLabel: 'Govt Schools %',
    unit: '%',
  },
  govt_enrolment_pct: {
    key: 'govt_enrolment_pct',
    label: 'Government Enrolment Share (%)',
    shortLabel: 'Govt Enrol %',
    unit: '%',
  },
  pvt_enrolment_pct: {
    key: 'pvt_enrolment_pct',
    label: 'Private Unaided Enrolment Share (%)',
    shortLabel: 'Pvt Enrol %',
    unit: '%',
  },
  sc_enrolment_pct: {
    key: 'sc_enrolment_pct',
    label: 'SC Enrolment Share (%)',
    shortLabel: 'SC Enrol %',
    unit: '%',
  },
  st_enrolment_pct: {
    key: 'st_enrolment_pct',
    label: 'ST Enrolment Share (%)',
    shortLabel: 'ST Enrol %',
    unit: '%',
  },
  overall_ptr: {
    key: 'overall_ptr',
    label: 'Overall Pupil–Teacher Ratio (Students/Teacher)',
    shortLabel: 'Overall PTR',
    unit: 'ratio',
  },
  ptr_foundational: {
    key: 'ptr_foundational',
    label: 'Foundational Stage PTR',
    shortLabel: 'PTR Foundational',
    unit: 'ratio',
  },
  ptr_preparatory: {
    key: 'ptr_preparatory',
    label: 'Preparatory Stage PTR',
    shortLabel: 'PTR Preparatory',
    unit: 'ratio',
  },
  ptr_middle: {
    key: 'ptr_middle',
    label: 'Middle Stage PTR',
    shortLabel: 'PTR Middle',
    unit: 'ratio',
  },
  ptr_secondary: {
    key: 'ptr_secondary',
    label: 'Secondary Stage PTR',
    shortLabel: 'PTR Secondary',
    unit: 'ratio',
  },
  electricity_pct: {
    key: 'electricity_pct',
    label: 'Schools with Electricity (UDISE+ 2025–26 %)',
    shortLabel: 'Electricity 25-26',
    unit: '%',
  },
  drinking_water_pct: {
    key: 'drinking_water_pct',
    label: 'Schools with Drinking Water (2025–26 %)',
    shortLabel: 'Water 25-26',
    unit: '%',
  },
  girls_toilet_pct: {
    key: 'girls_toilet_pct',
    label: 'Schools with Girls Toilets (2025–26 %)',
    shortLabel: 'Girls Toilet 25-26',
    unit: '%',
  },
  computer_pct: {
    key: 'computer_pct',
    label: 'Schools with Computers (2025–26 %)',
    shortLabel: 'Computers 25-26',
    unit: '%',
  },
  internet_pct: {
    key: 'internet_pct',
    label: 'Schools with Internet Access (2025–26 %)',
    shortLabel: 'Internet 25-26',
    unit: '%',
  },
  smart_classroom_func_pct: {
    key: 'smart_classroom_func_pct',
    label: 'Functional Smart Classrooms (2025–26 %)',
    shortLabel: 'Smart Class 25-26',
    unit: '%',
  },
  library_pct: {
    key: 'library_pct',
    label: 'Schools with Library Facility (%)',
    shortLabel: 'Library %',
    unit: '%',
  },
  playground_pct: {
    key: 'playground_pct',
    label: 'Schools with Playground (%)',
    shortLabel: 'Playground %',
    unit: '%',
  },
  infrastructure_composite_pct: {
    key: 'infrastructure_composite_pct',
    label: 'Composite School Infrastructure Index (2025–26 %)',
    shortLabel: 'Infra Composite',
    unit: '%',
  },
  digital_readiness_pct: {
    key: 'digital_readiness_pct',
    label: 'Digital Readiness Index (Comp+Net+Smart %)',
    shortLabel: 'Digital Readiness',
    unit: '%',
  },
  dropout_preparatory_pct: {
    key: 'dropout_preparatory_pct',
    label: 'Preparatory Dropout Rate (%)',
    shortLabel: 'Dropout Prep',
    unit: '%',
  },
  dropout_middle_pct: {
    key: 'dropout_middle_pct',
    label: 'Middle Stage Dropout Rate (%)',
    shortLabel: 'Dropout Middle',
    unit: '%',
  },
  dropout_secondary_pct: {
    key: 'dropout_secondary_pct',
    label: 'Secondary Dropout Rate (2025–26 %)',
    shortLabel: 'Dropout Sec',
    unit: '%',
  },
  transition_prep_to_middle_pct: {
    key: 'transition_prep_to_middle_pct',
    label: 'Preparatory-to-Middle Transition (%)',
    shortLabel: 'Trans Prep->Mid',
    unit: '%',
  },
  transition_middle_to_sec_pct: {
    key: 'transition_middle_to_sec_pct',
    label: 'Middle-to-Secondary Transition (%)',
    shortLabel: 'Trans Mid->Sec',
    unit: '%',
  },
  pgi_score: {
    key: 'pgi_score',
    label: 'PGI-D District Performance Score',
    shortLabel: 'PGI-D Score',
    unit: 'pts',
  },
};

export function getFeatureLabel(key: string, short = false): string {
  const meta = FEATURE_META[key];
  if (meta) return short ? meta.shortLabel : meta.label;
  return key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

export function getFeatureUnit(key: string): string {
  return FEATURE_META[key]?.unit || '';
}

export function formatMetricValue(key: string, val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A';
  const unit = getFeatureUnit(key);
  if (unit === '%') return `${Number(val).toFixed(1)}%`;
  if (unit === '₹') return `₹${Math.round(Number(val)).toLocaleString('en-IN')}`;
  if (unit === 'people' || unit === 'schools') return Math.round(Number(val)).toLocaleString('en-IN');
  return Number(val).toFixed(2);
}

