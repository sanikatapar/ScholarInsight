const API_BASE = '/api';

// Helper for authorized fetch
async function apiFetch(endpoint: string, options: RequestInit = {}) {
  const token = localStorage.getItem('token');
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;
  const headers: Record<string, string> = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401 && endpoint !== '/auth/login') {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    const errorData = await response.json().catch(() => ({ detail: 'Network error or invalid server response' }));
    throw new Error(errorData.detail || `Request failed with status ${response.status}`);
  }

  return response.json();
}

export async function downloadWithAuth(endpointUrl: string, fallbackFilename: string) {
  const token = localStorage.getItem('token');
  const headers: Record<string, string> = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(endpointUrl, { headers });
  if (!res.ok) {
    if (res.status === 401 && typeof window !== 'undefined') {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    const err = await res.json().catch(() => ({ detail: `Download failed (${res.status})` }));
    throw new Error(err.detail || `Download failed (${res.status})`);
  }

  const blob = await res.blob();
  const disp = res.headers.get('content-disposition') || '';
  const match = disp.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;

  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  // Auth
  login: (credentials: { email: string; password: string }) =>
    apiFetch('/auth/login', { method: 'POST', body: JSON.stringify(credentials) }),
  getMe: () => apiFetch('/auth/me'),

  // Dashboard
  getDashboardKPI: (state: string = 'All') =>
    apiFetch(`/dashboard/kpi?state=${encodeURIComponent(state)}`),
  getStateComparisons: () => apiFetch('/dashboard/state-comparisons'),

  // Districts & States
  getDistricts: (params?: { state?: string; cluster?: string; is_anomaly?: boolean; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.state) q.set('state', params.state);
    if (params?.cluster) q.set('cluster', params.cluster);
    if (params?.is_anomaly !== undefined) q.set('is_anomaly', String(params.is_anomaly));
    if (params?.limit) q.set('limit', String(params.limit));
    return apiFetch(`/districts?${q.toString()}`);
  },
  getStates: () => apiFetch('/districts/states'),
  getDistrictGeoJSON: (metric: string = 'overall_literacy', state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/districts/geojson?metric=${metric}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  getChoroplethData: (metric: string = 'overall_literacy', state: string = 'All') =>
    apiFetch(`/districts/choropleth-data?metric=${metric}&state=${encodeURIComponent(state)}`),
  getDistrictDetails: (id: number) => apiFetch(`/districts/${id}`),

  // Statistical Engine
  getFeatures: (dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/features?dataset=${encodeURIComponent(dataset)}`),
  getDescriptiveStats: (feature: string, state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/descriptive?feature=${feature}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  getHistogram: (feature: string, bins: number = 25, state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/histogram?feature=${feature}&bins=${bins}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  getBoxPlot: (feature: string, groupBy: string = 'state_name', state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/boxplot?feature=${feature}&group_by=${groupBy}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  getCorrelation: (state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/correlation?state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  getScatter: (xFeature: string, yFeature: string, state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/scatter?x_feature=${encodeURIComponent(xFeature)}&y_feature=${encodeURIComponent(yFeature)}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  runHypothesisTest: (data: any, dataset: string = 'historical_2015_16') =>
    apiFetch(`/statistics/hypothesis-test?dataset=${encodeURIComponent(dataset)}`, { method: 'POST', body: JSON.stringify(data) }),

  // EDA
  getEDAProfile: (state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/eda/profile?state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),

  // ETL
  previewETL: (dataset: string = 'udise_2025_26', datasetId?: number) => {
    const q = new URLSearchParams({ dataset });
    if (datasetId !== undefined) q.set('dataset_id', String(datasetId));
    return apiFetch(`/etl/preview?${q.toString()}`);
  },
  runETL: (config: any) =>
    apiFetch('/etl/run', { method: 'POST', body: JSON.stringify(config) }),
  combineETLDatasets: (payload: { left_dataset_id: number; right_dataset_id: number; join_key: string; right_join_key?: string; how?: string; output_name?: string }) =>
    apiFetch('/etl/combine', { method: 'POST', body: JSON.stringify(payload) }),
  getETLJobs: () => apiFetch('/etl/jobs'),
  getCleanedEtlUrl: (datasetKey: string = 'udise_2025_26') =>
    `${API_BASE}/etl/download-cleaned?dataset_key=${encodeURIComponent(datasetKey)}`,

  // Datasets & Admin Dataset Management
  getDatasets: () => apiFetch('/datasets'),
  getDataset: (id: number) => apiFetch(`/datasets/${id}`),
  previewRegisteredDataset: (id: number, limit: number = 20) =>
    apiFetch(`/datasets/${id}/preview?limit=${limit}`),
  exploreRegisteredDataset: (id: number, params?: { search?: string; page?: number; page_size?: number }) => {
    const q = new URLSearchParams();
    if (params?.search) q.set('search', params.search);
    if (params?.page) q.set('page', String(params.page));
    if (params?.page_size) q.set('page_size', String(params.page_size));
    return apiFetch(`/datasets/${id}/explore?${q.toString()}`);
  },
  previewDatasetUpload: (formData: FormData) =>
    apiFetch('/datasets/preview', { method: 'POST', body: formData }),
  uploadDataset: (formData: FormData) =>
    apiFetch('/datasets/upload', { method: 'POST', body: formData }),
  updateDataset: (id: number, formData: FormData) =>
    apiFetch(`/datasets/${id}`, { method: 'PUT', body: formData }),
  deleteDataset: (id: number) =>
    apiFetch(`/datasets/${id}`, { method: 'DELETE' }),

  // Machine Learning
  getMLTasks: () => apiFetch('/ml/tasks'),
  trainMLModel: (config: any) =>
    apiFetch('/ml/train', { method: 'POST', body: JSON.stringify(config) }),
  getMLModels: () => apiFetch('/ml/models'),
  predictML: (modelName: string, inputData: Record<string, number>, expectedDataset?: string) =>
    apiFetch('/ml/predict', {
      method: 'POST',
      body: JSON.stringify({ model_name: modelName, input_data: inputData, expected_dataset: expectedDataset }),
    }),

  // Clustering & PCA
  getPCA: (nComponents: number = 3, state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/clustering/pca?n_components=${nComponents}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),
  getKMeans: (k: number = 4, state: string = 'All', dataset: string = 'historical_2015_16') =>
    apiFetch(`/clustering/kmeans?k=${k}&state=${encodeURIComponent(state)}&dataset=${encodeURIComponent(dataset)}`),

  // Anomalies
  getAnomalies: (params?: { severity?: string; status?: string; state?: string; dataset?: string }) => {
    const q = new URLSearchParams();
    if (params?.severity) q.set('severity', params.severity);
    if (params?.status) q.set('status', params.status);
    if (params?.state) q.set('state', params.state);
    if (params?.dataset) q.set('dataset', params.dataset);
    return apiFetch(`/anomalies?${q.toString()}`);
  },
  updateAnomalyStatus: (id: number, status: string, notes?: string) =>
    apiFetch(`/anomalies/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ review_status: status, notes }),
    }),

  // Scholarships & Eligibility
  getScholarships: (
    category: string = 'All',
    ministry: string = 'All',
    scope: string = 'All',
    state: string = 'All',
    search: string = ''
  ) => {
    const q = new URLSearchParams();
    if (category && category !== 'All') q.set('category', category);
    if (ministry && ministry !== 'All') q.set('ministry', ministry);
    if (scope && scope !== 'All') q.set('scope', scope);
    if (state && state !== 'All') q.set('state', state);
    if (search.trim()) q.set('search', search.trim());
    const qs = q.toString();
    return apiFetch(`/scholarships${qs ? `?${qs}` : ''}`);
  },
  getScholarshipMonitoring: () => apiFetch('/scholarships/monitoring'),
  getScholarshipDetails: (id: number) => apiFetch(`/scholarships/${id}`),
  getEligibilityRules: () => apiFetch('/eligibility/rules'),
  saveEligibilityRule: (rule: any) =>
    apiFetch('/eligibility/rules', { method: 'POST', body: JSON.stringify(rule) }),
  evaluateEligibility: (applicantProfile: any) =>
    apiFetch('/eligibility/evaluate', { method: 'POST', body: JSON.stringify(applicantProfile) }),

  // Funding Analytics & Policy Simulator
  getFundingSummary: () => apiFetch('/funding/summary'),
  simulateFunding: (scenario: any) =>
    apiFetch('/funding/simulate', { method: 'POST', body: JSON.stringify(scenario) }),
  compareFundingScenarios: (ids?: string) =>
    apiFetch(`/funding/compare${ids ? `?ids=${ids}` : ''}`),
  getFundingScenarios: () => apiFetch('/funding/scenarios'),

  // Audit
  getAuditLogs: (action?: string, limit: number = 50) =>
    apiFetch(`/audit/logs?limit=${limit}${action ? `&action=${action}` : ''}`),

  // Users
  getUsers: () => apiFetch('/users'),
  createUser: (user: any) =>
    apiFetch('/users', { method: 'POST', body: JSON.stringify(user) }),
  updateUser: (id: number, data: any) =>
    apiFetch(`/users/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  toggleUserStatus: (id: number) =>
    apiFetch(`/users/${id}/toggle-status`, { method: 'PATCH' }),

  // System Monitoring, Platform Settings & Backups (Admin Only)
  getSystemInfo: () => apiFetch('/admin/system-info'),
  getSystemSettings: () => apiFetch('/admin/settings'),
  updateSystemSettings: (updates: Record<string, string>) =>
    apiFetch('/admin/settings', { method: 'PUT', body: JSON.stringify(updates) }),
  getBackups: () => apiFetch('/admin/backups'),
  createBackup: () => apiFetch('/admin/backups/create', { method: 'POST' }),
  restoreBackup: (filename: string) =>
    apiFetch(`/admin/backups/${encodeURIComponent(filename)}/restore`, { method: 'POST' }),
  getBackupDownloadUrl: (filename: string) =>
    `${API_BASE}/admin/backups/${encodeURIComponent(filename)}/download`,

  // Downloads (Auth-aware endpoints)
  getExcelReportUrl: (state: string = 'All') => `${API_BASE}/reports/excel?state=${encodeURIComponent(state)}`,
  getPdfReportUrl: (state: string = 'All') => `${API_BASE}/reports/pdf?state=${encodeURIComponent(state)}`,
  getCsvDataUrl: (dataset: string = 'udise_2025_26', state: string = 'All') =>
    `${API_BASE}/reports/csv?dataset=${encodeURIComponent(dataset)}&state=${encodeURIComponent(state)}`,
  getMlCsvReportUrl: () => `${API_BASE}/reports/ml-csv`,
  getFundingCsvReportUrl: () => `${API_BASE}/reports/funding-csv`,
  getEtlCsvReportUrl: () => `${API_BASE}/reports/etl-csv`,
  downloadFile: (url: string, fallbackFilename: string) => downloadWithAuth(url, fallbackFilename),

  // Modern Official Datasets (UDISE+ 2023-26, AISHE 2023-24, PLFS 2025, NCP Pop 2011-2036)
  getModernOverview: (year: string = '2025-26') =>
    apiFetch(`/modern/overview?year=${encodeURIComponent(year)}`),
  getModernSchoolEducation: (params?: { state?: string; year?: string; search?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.state) q.set('state', params.state);
    if (params?.year) q.set('year', params.year);
    if (params?.search) q.set('search', params.search);
    if (params?.limit) q.set('limit', String(params.limit));
    return apiFetch(`/modern/school-education?${q.toString()}`);
  },
  getModernHigherEducation: (state: string = 'All') =>
    apiFetch(`/modern/higher-education?state=${encodeURIComponent(state)}`),
  getModernEducationEmployment: (params?: { state?: string; sector?: string; gender?: string }) => {
    const q = new URLSearchParams();
    if (params?.state) q.set('state', params.state);
    if (params?.sector) q.set('sector', params.sector);
    if (params?.gender) q.set('gender', params.gender);
    return apiFetch(`/modern/education-employment?${q.toString()}`);
  },
  getHistoricalComparison: () => apiFetch('/modern/historical-comparison'),
  getDataSources: () => apiFetch('/modern/data-sources'),
};
