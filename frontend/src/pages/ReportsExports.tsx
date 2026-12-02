import React, { useEffect, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { api } from '@/services/api';
import { FileSpreadsheet, FileText, Download, Database, Eye, X, Loader2, Cpu, Sliders, AlertCircle } from 'lucide-react';

interface ReportSpec {
  id: 'csv_modern' | 'csv_hist' | 'xlsx' | 'pdf' | 'ml_csv' | 'funding_csv' | 'etl_csv';
  title: string;
  type: string;
  datasetUsed: string;
  details: string;
  url: string;
  filename: string;
  icon: React.FC<{ className?: string }>;
}

export const ReportsExports: React.FC = () => {
  const outletCtx = useOutletContext<{ selectedState: string } | null>();
  const selectedState = outletCtx?.selectedState || 'All';
  const [snapshotDate, setSnapshotDate] = useState<string>('2026-04-01');
  const [overview, setOverview] = useState<any>(null);
  const [previewReport, setPreviewReport] = useState<ReportSpec | null>(null);
  const [previewLoading, setPreviewLoading] = useState<boolean>(false);
  const [previewRows, setPreviewRows] = useState<any[]>([]);
  const [previewMode, setPreviewMode] = useState<'table' | 'summary' | 'ml' | 'funding' | 'etl'>('table');
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.getModernOverview().catch(() => null),
      api.getDatasets().catch(() => []),
    ]).then(([ov, dsList]) => {
      if (ov) setOverview(ov);
      if (Array.isArray(dsList) && dsList.length > 0) {
        const latest = dsList
          .map((d: any) => d.updated_at)
          .filter(Boolean)
          .sort()
          .pop();
        if (latest) {
          setSnapshotDate(String(latest).slice(0, 10));
        }
      }
    });
  }, []);

  const stateSuffix = selectedState && selectedState !== 'All' ? `_${selectedState.replace(/[^a-zA-Z0-9]+/g, '_')}` : '';

  const reports: ReportSpec[] = [
    {
      id: 'pdf',
      title: 'Executive Analytical Summary Report',
      type: 'PDF',
      datasetUsed: 'All Official Datasets (National & District KPIs + ML + Limitations)',
      details: 'Executive KPI benchmarks, district vulnerability rankings, ML evaluation metrics & methodological limitations',
      url: api.getPdfReportUrl(selectedState),
      filename: `SCHOLARINSIGHT_Executive_Audit_Report${stateSuffix}.pdf`,
      icon: FileText,
    },
    {
      id: 'xlsx',
      title: 'Multi-Sheet Analytics Workbook',
      type: 'XLSX',
      datasetUsed: 'UDISE+ 2025–26, AISHE 2023–24, PLFS 2025, Baseline & ML',
      details: '6-sheet Excel workbook covering executive overview, districts, NSP schemes, AISHE higher ed & ML evaluations',
      url: api.getExcelReportUrl(selectedState),
      filename: `SCHOLARINSIGHT_National_Report_2026${stateSuffix}.xlsx`,
      icon: FileSpreadsheet,
    },
    {
      id: 'csv_modern',
      title: 'UDISE+ 2025–26 District Analytics Dataset',
      type: 'CSV',
      datasetUsed: 'UDISE+ 2025–26 (784 Districts)',
      details: 'District school infrastructure, digital readiness, PTR, secondary dropout rates & PGI-D scores',
      url: api.getCsvDataUrl('udise_2025_26', selectedState),
      filename: `SCHOLARINSIGHT_UDISE_2025_26_Districts${stateSuffix}.csv`,
      icon: Database,
    },
    {
      id: 'csv_hist',
      title: 'Historical Baseline District Analytics Dataset',
      type: 'CSV',
      datasetUsed: 'Census 2011 & U-DISE 2015–16 (680 Districts)',
      details: 'Baseline literacy, school facilities, cluster tiers & outlier flags',
      url: api.getCsvDataUrl('historical_2015_16', selectedState),
      filename: `SCHOLARINSIGHT_Historical_Districts_Cleaned${stateSuffix}.csv`,
      icon: Database,
    },
    {
      id: 'ml_csv',
      title: 'Machine Learning Model Evaluation Summary',
      type: 'CSV',
      datasetUsed: 'Saved Scikit-Learn Pipelines & Cross-Validation Runs',
      details: 'Train/Test R²/Accuracy, MAE, MSE, RMSE, 5-fold CV scores, sample sizes & proxy labels',
      url: api.getMlCsvReportUrl(),
      filename: 'SCHOLARINSIGHT_ML_Evaluations.csv',
      icon: Cpu,
    },
    {
      id: 'funding_csv',
      title: 'Policy Funding Simulation Scenarios',
      type: 'CSV',
      datasetUsed: 'What-If Budget & Beneficiary Simulations',
      details: 'Simulated beneficiary counts, demand outlay & variance across saved budget scenarios',
      url: api.getFundingCsvReportUrl(),
      filename: 'SCHOLARINSIGHT_Funding_Simulations.csv',
      icon: Sliders,
    },
    {
      id: 'etl_csv',
      title: 'Dataset Registry & Data Quality Inventory',
      type: 'CSV',
      datasetUsed: 'Central Dataset Registry Metadata',
      details: 'Source provenance, reporting years, versions, row/column dimensions & active status',
      url: api.getEtlCsvReportUrl(),
      filename: 'SCHOLARINSIGHT_Dataset_Registry_Quality.csv',
      icon: Database,
    },
  ];

  const handleDownload = async (r: ReportSpec) => {
    setDownloadingId(r.id);
    setDownloadError(null);
    try {
      await api.downloadFile(r.url, r.filename);
    } catch (err: any) {
      setDownloadError(err.message || 'Unable to download report.');
    } finally {
      setDownloadingId(null);
    }
  };

  const openPreview = async (report: ReportSpec) => {
    setPreviewReport(report);
    setPreviewLoading(true);
    setPreviewRows([]);
    try {
      if (report.id === 'csv_hist') {
        setPreviewMode('table');
        const rows = await api.getDistricts({ state: selectedState, limit: 8 });
        setPreviewRows(rows || []);
      } else if (report.id === 'csv_modern' || report.id === 'xlsx') {
        setPreviewMode('table');
        const res = await api.getModernSchoolEducation({ state: selectedState, limit: 8 });
        setPreviewRows(res?.districts || []);
      } else if (report.id === 'ml_csv') {
        setPreviewMode('ml');
        const rows = await api.getMLModels();
        setPreviewRows(rows || []);
      } else if (report.id === 'funding_csv') {
        setPreviewMode('funding');
        const rows = await api.getFundingScenarios();
        setPreviewRows(rows || []);
      } else if (report.id === 'etl_csv') {
        setPreviewMode('etl');
        const rows = await api.getDatasets();
        setPreviewRows(rows || []);
      } else {
        setPreviewMode('summary');
        const ov = overview || (await api.getModernOverview());
        setOverview(ov);
      }
    } catch {
      setPreviewRows([]);
    } finally {
      setPreviewLoading(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-navy-900">Reports</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Preview and export verified analytical tables, ML evaluations, funding simulations, multi-sheet workbooks, and summary PDFs
          </p>
        </div>
        <div className="text-xs bg-white border border-slate-200 rounded-md px-3 py-1.5 text-slate-600">
          Applied Scope: <span className="font-semibold text-navy-900">{selectedState === 'All' ? 'All India' : selectedState}</span>
        </div>
      </div>

      {downloadError && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md text-xs text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{downloadError}</span>
        </div>
      )}

      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px] tracking-wider">
            <tr>
              <th className="py-3 px-4 font-semibold">Report Title</th>
              <th className="py-3 px-4 font-semibold">Report Type</th>
              <th className="py-3 px-4 font-semibold">Dataset Used</th>
              <th className="py-3 px-4 font-semibold">Snapshot Date</th>
              <th className="py-3 px-4 font-semibold text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {reports.map((r) => {
              const Icon = r.icon;
              return (
                <tr key={r.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="py-3.5 px-4">
                    <div className="flex items-start gap-2.5">
                      <div className="w-7 h-7 rounded bg-slate-50 border border-slate-200 flex items-center justify-center text-navy-900 shrink-0 mt-0.5">
                        <Icon className="w-3.5 h-3.5" />
                      </div>
                      <div>
                        <div className="font-semibold text-navy-900">{r.title}</div>
                        <div className="text-[11px] text-slate-500 mt-0.5 max-w-md">{r.details}</div>
                      </div>
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <span className="inline-flex items-center px-2 py-0.5 rounded font-mono text-[11px] font-medium bg-slate-100 text-navy-900 border border-slate-200">
                      {r.type}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">{r.datasetUsed}</td>
                  <td className="py-3.5 px-4 font-mono text-slate-500 whitespace-nowrap">{snapshotDate}</td>
                  <td className="py-3.5 px-4">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => openPreview(r)}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium text-navy-900 bg-white border border-slate-200 hover:bg-slate-50 transition-colors cursor-pointer"
                      >
                        <Eye className="w-3.5 h-3.5 text-slate-500" />
                        <span>Preview</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDownload(r)}
                        disabled={downloadingId === r.id}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 transition-colors cursor-pointer"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>{downloadingId === r.id ? 'Exporting...' : 'Download'}</span>
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <p className="text-[11px] text-slate-400">
        Generated dynamically from active database tables at request time. Chart images can also be exported directly from Plotly graph toolbars.
      </p>

      {/* Live Preview Modal */}
      {previewReport && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-4xl w-full max-h-[85vh] flex flex-col overflow-hidden shadow-lg">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
              <div>
                <h3 className="text-sm font-semibold text-navy-900">
                  Preview: {previewReport.title} ({previewReport.type})
                </h3>
                <p className="text-[11px] text-slate-500">{previewReport.datasetUsed}</p>
              </div>
              <button
                onClick={() => setPreviewReport(null)}
                className="p-1.5 rounded text-slate-400 hover:text-navy-900 hover:bg-slate-200/60 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 overflow-auto flex-1">
              {previewLoading ? (
                <div className="py-12 flex items-center justify-center gap-2 text-xs text-slate-500">
                  <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
                  <span>Loading live preview...</span>
                </div>
              ) : previewMode === 'summary' && overview ? (
                <div className="space-y-4 text-xs">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="p-3 rounded border border-slate-200 bg-slate-50">
                      <span className="text-[10px] uppercase text-slate-500 font-semibold block">Total Schools</span>
                      <span className="text-base font-bold text-navy-900">
                        {Number(overview.udise_total_schools || 0).toLocaleString('en-IN')}
                      </span>
                    </div>
                    <div className="p-3 rounded border border-slate-200 bg-slate-50">
                      <span className="text-[10px] uppercase text-slate-500 font-semibold block">Student Enrolment</span>
                      <span className="text-base font-bold text-navy-900">
                        {(Number(overview.udise_total_enrolment || 0) / 1e7).toFixed(2)} Cr
                      </span>
                    </div>
                    <div className="p-3 rounded border border-slate-200 bg-slate-50">
                      <span className="text-[10px] uppercase text-slate-500 font-semibold block">Total Teachers</span>
                      <span className="text-base font-bold text-navy-900">
                        {(Number(overview.udise_total_teachers || 0) / 1e6).toFixed(2)} M
                      </span>
                    </div>
                    <div className="p-3 rounded border border-slate-200 bg-slate-50">
                      <span className="text-[10px] uppercase text-slate-500 font-semibold block">Literacy (PLFS)</span>
                      <span className="text-base font-bold text-teal-700">
                        {overview.plfs_literacy_total_2025}%
                      </span>
                    </div>
                  </div>
                  <div className="p-4 rounded border border-slate-200 bg-white space-y-2">
                    <div className="font-semibold text-navy-900">Included Report Sections &amp; Limitations</div>
                    <ul className="list-disc pl-5 text-slate-600 space-y-1">
                      <li>National headline metrics (UDISE+ 2025–26, AISHE 2023–24, PLFS 2025)</li>
                      <li>District priority rankings &amp; literacy/infrastructure disparities</li>
                      <li>Saved Scikit-learn ML evaluation metrics &amp; correlation findings</li>
                      <li>Methodological limitations, non-causal notes &amp; authority disclaimers</li>
                    </ul>
                  </div>
                </div>
              ) : previewMode === 'ml' && previewRows.length > 0 ? (
                <div className="border border-slate-200 rounded overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">Algorithm</th>
                        <th className="py-2 px-3">Target</th>
                        <th className="py-2 px-3">Dataset</th>
                        <th className="py-2 px-3 text-right">Test Score</th>
                        <th className="py-2 px-3 text-right">CV Mean</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {previewRows.map((row: any, idx: number) => (
                        <tr key={idx}>
                          <td className="py-2 px-3 font-medium text-navy-900">{row.algorithm}</td>
                          <td className="py-2 px-3 text-slate-600">{row.target_variable}</td>
                          <td className="py-2 px-3 text-slate-500">{row.dataset}</td>
                          <td className="py-2 px-3 text-right font-mono">{row.test_score}</td>
                          <td className="py-2 px-3 text-right font-mono">{row.metrics?.cv_mean_r2 ?? row.metrics?.cv_mean ?? '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : previewMode === 'funding' && previewRows.length > 0 ? (
                <div className="border border-slate-200 rounded overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">Scenario</th>
                        <th className="py-2 px-3 text-right">Budget (₹ Cr)</th>
                        <th className="py-2 px-3 text-right">Sim. Demand (₹ Cr)</th>
                        <th className="py-2 px-3 text-right">Est. Beneficiaries</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {previewRows.map((row: any, idx: number) => (
                        <tr key={idx}>
                          <td className="py-2 px-3 font-medium text-navy-900">{row.scenario_name}</td>
                          <td className="py-2 px-3 text-right font-mono">{row.budget_allocated_crores}</td>
                          <td className="py-2 px-3 text-right font-mono">{row.projected_disbursement_crores}</td>
                          <td className="py-2 px-3 text-right font-mono">{row.estimated_beneficiaries?.toLocaleString('en-IN')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : previewMode === 'etl' && previewRows.length > 0 ? (
                <div className="border border-slate-200 rounded overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">Dataset Title</th>
                        <th className="py-2 px-3">Year</th>
                        <th className="py-2 px-3 text-right">Rows × Cols</th>
                        <th className="py-2 px-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {previewRows.map((row: any, idx: number) => (
                        <tr key={idx}>
                          <td className="py-2 px-3 font-medium text-navy-900">{row.title}</td>
                          <td className="py-2 px-3 text-slate-600">{row.collection_date}</td>
                          <td className="py-2 px-3 text-right font-mono">{row.row_count} × {row.column_count}</td>
                          <td className="py-2 px-3 text-slate-600">{row.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : previewRows.length > 0 ? (
                <div className="border border-slate-200 rounded overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">District</th>
                        <th className="py-2 px-3">State</th>
                        <th className="py-2 px-3 text-right">
                          {previewReport.id === 'csv_hist' ? 'Literacy %' : 'Electricity %'}
                        </th>
                        <th className="py-2 px-3 text-right">
                          {previewReport.id === 'csv_hist' ? 'Composite Score' : 'Computer %'}
                        </th>
                        <th className="py-2 px-3">Cluster Tier</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {previewRows.map((row: any, idx: number) => (
                        <tr key={idx}>
                          <td className="py-2 px-3 font-medium text-navy-900">{row.district_name}</td>
                          <td className="py-2 px-3 text-slate-600">{row.state_name}</td>
                          <td className="py-2 px-3 text-right font-mono">
                            {previewReport.id === 'csv_hist'
                              ? `${row.overall_literacy ?? '—'}%`
                              : `${row.electricity_pct ?? '—'}%`}
                          </td>
                          <td className="py-2 px-3 text-right font-mono">
                            {previewReport.id === 'csv_hist'
                              ? row.composite_educational_index ?? '—'
                              : `${row.computer_pct ?? '—'}%`}
                          </td>
                          <td className="py-2 px-3 text-slate-600">{row.cluster_label || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="py-8 text-center text-xs text-slate-400">No preview rows available.</div>
              )}
            </div>

            <div className="px-5 py-3 border-t border-slate-200 bg-slate-50 flex justify-end gap-2">
              <button
                onClick={() => setPreviewReport(null)}
                className="px-3 py-1.5 rounded-md text-xs font-medium text-slate-600 bg-white border border-slate-200 hover:bg-slate-100 cursor-pointer"
              >
                Close
              </button>
              <button
                type="button"
                onClick={() => handleDownload(previewReport)}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-md text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 cursor-pointer"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download {previewReport.type}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
