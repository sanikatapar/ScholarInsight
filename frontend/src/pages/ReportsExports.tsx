import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { FileSpreadsheet, FileText, Download, Database, Eye, X, Loader2 } from 'lucide-react';

interface ReportSpec {
  id: 'csv' | 'xlsx' | 'pdf';
  title: string;
  type: string;
  datasetUsed: string;
  details: string;
  url: string;
  icon: React.FC<{ className?: string }>;
}

export const ReportsExports: React.FC = () => {
  const [snapshotDate, setSnapshotDate] = useState<string>('2026-04-01');
  const [overview, setOverview] = useState<any>(null);
  const [previewReport, setPreviewReport] = useState<ReportSpec | null>(null);
  const [previewLoading, setPreviewLoading] = useState<boolean>(false);
  const [previewRows, setPreviewRows] = useState<any[]>([]);
  const [previewMode, setPreviewMode] = useState<'table' | 'summary'>('table');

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

  const reports: ReportSpec[] = [
    {
      id: 'csv',
      title: 'District Analytics Dataset',
      type: 'CSV',
      datasetUsed: 'Census 2011 & U-DISE 2015–16 (680 Districts)',
      details: 'Clean district-level literacy, school infrastructure percentages, cluster assignments & anomaly flags',
      url: api.getCsvDataUrl(),
      icon: Database,
    },
    {
      id: 'xlsx',
      title: 'Multi-Sheet Analytics Workbook',
      type: 'XLSX',
      datasetUsed: 'UDISE+ 2025–26, AISHE 2023–24, PLFS 2025 & Baseline',
      details: 'Multi-sheet workbook containing national overview, state & district tables, higher education and NSP schemes',
      url: api.getExcelReportUrl(),
      icon: FileSpreadsheet,
    },
    {
      id: 'pdf',
      title: 'Executive Analytical Summary Report',
      type: 'PDF',
      datasetUsed: 'All Official Datasets (National & District KPIs)',
      details: 'Formatted executive summary of national benchmarks, state rankings, correlations & flagged anomalies',
      url: api.getPdfReportUrl(),
      icon: FileText,
    },
  ];

  const openPreview = async (report: ReportSpec) => {
    setPreviewReport(report);
    setPreviewLoading(true);
    setPreviewRows([]);
    try {
      if (report.id === 'csv') {
        setPreviewMode('table');
        const rows = await api.getDistricts({ limit: 8 });
        setPreviewRows(rows || []);
      } else if (report.id === 'xlsx') {
        setPreviewMode('table');
        const res = await api.getModernSchoolEducation({ limit: 8 });
        setPreviewRows(res?.districts || []);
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
      <div>
        <h1 className="text-xl font-semibold text-navy-900">Reports</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Preview and export verified analytical tables, multi-sheet workbooks, and summary reports
        </p>
      </div>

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
                      <a
                        href={r.url}
                        download
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 transition-colors"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>Download</span>
                      </a>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <p className="text-[11px] text-slate-400">
        Generated dynamically from active database tables at request time. Chart snapshots can also be exported from interactive graph toolbars.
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
                    <div className="font-semibold text-navy-900">Included PDF Report Sections</div>
                    <ul className="list-disc pl-5 text-slate-600 space-y-1">
                      <li>National headline metrics (UDISE+ 2025–26, AISHE 2023–24, PLFS 2025)</li>
                      <li>State &amp; Union Territory literacy and infrastructure disparities</li>
                      <li>Key correlation findings and statistical anomaly watchlist</li>
                    </ul>
                  </div>
                </div>
              ) : previewRows.length > 0 ? (
                <div className="border border-slate-200 rounded overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">District</th>
                        <th className="py-2 px-3">State</th>
                        <th className="py-2 px-3 text-right">
                          {previewReport.id === 'xlsx' ? 'Electricity %' : 'Literacy %'}
                        </th>
                        <th className="py-2 px-3 text-right">
                          {previewReport.id === 'xlsx' ? 'Computer %' : 'Composite Score'}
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
                            {previewReport.id === 'xlsx'
                              ? `${row.electricity_pct ?? '—'}%`
                              : `${row.overall_literacy ?? '—'}%`}
                          </td>
                          <td className="py-2 px-3 text-right font-mono">
                            {previewReport.id === 'xlsx'
                              ? `${row.computer_pct ?? '—'}%`
                              : row.composite_educational_index ?? '—'}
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
              <a
                href={previewReport.url}
                download
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-md text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download {previewReport.type}</span>
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
