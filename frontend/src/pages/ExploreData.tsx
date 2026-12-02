import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { Info, Search } from 'lucide-react';
import { api } from '@/services/api';
import { ChartCard } from '@/components/ui/ChartCard';

import {
  SchoolEducationView,
  HigherEducationView,
  EducationEmploymentView,
  HistoricalComparisonView,
} from './ModernExplorers';
import { DistrictIntelligence } from './DistrictIntelligence';

const DATASET_OPTIONS = [
  { id: 'school', registryKey: 'udise_plus_2025_26', label: 'School Education · UDISE+ (2023–26)', source: 'DoSEL, Ministry of Education', updated: '2025–26 Official', cols: 'Schools, NEP Enrolment, Teachers, PTR, Utilities, Digital Access, Dropouts, PGI-D' },
  { id: 'higher', registryKey: 'aishe_2023_24', label: 'Higher Education · AISHE (2023–24)', source: 'Dept. of Higher Education, MoE', updated: '2023–24 Final Report', cols: 'Universities, Colleges, Standalone Inst., Enrolment (PhD/PG/UG/Diploma), GER, GPI, PTR' },
  { id: 'employment', registryKey: 'plfs_2025', label: 'Literacy & Labour · PLFS (2025)', source: 'NSO / MoSPI', updated: 'Jan–Dec 2025 (Rev. May 2026)', cols: 'Literacy 7+ & 5+, LFPR, WPR, Unemployment Rate by 10 Education Levels, Sector & Gender' },
  { id: 'historical', registryKey: 'udise_plus_2025_26', label: '10-Yr Historical Shifts (2015–16 vs 2025–26)', source: 'Census 2011, U-DISE 2015–16, PLFS 2025, UDISE+ 2025–26', updated: '2025–26 Comparison', cols: 'State Literacy Shift, Electrification Gain, Computer Access Gain, Projected 2026 Population' },
  { id: 'districts', registryKey: 'education_in_india_dise', label: 'Baseline Districts · 2011 & 2015–16', source: 'Census PCA 2011 & U-DISE 2015–16', updated: '2015–16 Baseline', cols: 'Census Literacy, Urban %, SC/ST %, Baseline School Infra, Composite Index' },
];

const RegisteredDatasetExplorer: React.FC<{ datasetId: number }> = ({ datasetId }) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const [chartCol, setChartCol] = useState<string>('');

  useEffect(() => {
    setPage(1);
    setChartCol('');
  }, [datasetId]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api.exploreRegisteredDataset(datasetId, { search, page, page_size: 25 })
      .then((res) => {
        setData(res);
        if (!chartCol && res.numeric_columns?.length > 0) {
          setChartCol(res.numeric_columns[0]);
        }
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Unable to load dataset.');
        setLoading(false);
      });
  }, [datasetId, search, page]);

  const rows = data?.rows || [];
  const cols: string[] = data?.columns || [];
  const numCols: string[] = data?.numeric_columns || [];
  const activeCol = chartCol && numCols.includes(chartCol) ? chartCol : numCols[0] || '';
  const totalPages = Math.max(1, Math.ceil((data?.total_filtered || 0) / (data?.page_size || 25)));
  const labelCol = cols.find((c) => !numCols.includes(c)) || cols[0] || '';

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
          <input
            type="text"
            placeholder="Search records..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="w-full pl-8 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded text-xs"
          />
        </div>
        <div className="flex items-center gap-3 text-slate-500">
          <span>
            Rows: <strong className="text-navy-900">{data?.total_filtered ?? 0}</strong> / {data?.dataset?.total_rows ?? 0}
          </span>
          <span>
            Columns: <strong className="text-navy-900">{data?.dataset?.total_columns ?? 0}</strong>
          </span>
        </div>
      </div>

      {error && <div className="p-3 bg-red-50 border border-red-200 rounded text-xs text-red-700">{error}</div>}

      {activeCol && rows.length > 0 && (
        <ChartCard
          title={`Distribution across Previewed Rows: ${activeCol}`}
          subtitle={`Mean: ${data?.numeric_stats?.[activeCol]?.mean ?? '—'} · Median: ${data?.numeric_stats?.[activeCol]?.median ?? '—'} · Range: [${data?.numeric_stats?.[activeCol]?.min ?? '—'}, ${data?.numeric_stats?.[activeCol]?.max ?? '—'}]`}
          heightClass="h-64"
          controls={
            <select
              value={activeCol}
              onChange={(e) => setChartCol(e.target.value)}
              className="text-xs font-medium bg-slate-50 border border-slate-200 rounded px-2 py-1"
            >
              {numCols.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          }
        >
          <Plot
            data={[
              {
                type: 'bar',
                x: rows.slice(0, 15).map((r: any, i: number) => String(r[labelCol] || `Row ${i + 1}`)),
                y: rows.slice(0, 15).map((r: any) => Number(r[activeCol] ?? 0)),
                marker: { color: '#2563EB' },
              },
            ]}
            layout={{
              autosize: true,
              height: 240,
              margin: { l: 48, r: 16, t: 10, b: 64 },
              paper_bgcolor: 'transparent',
              plot_bgcolor: 'transparent',
              xaxis: { tickangle: -25, tickfont: { size: 9.5 } },
              yaxis: { gridcolor: '#F1F5F9', tickfont: { size: 9.5 } },
            }}
            useResizeHandler
            style={{ width: '100%', height: '240px' }}
            config={PLOT_EXPORT_CONFIG}
          />
        </ChartCard>
      )}

      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
            <tr>
              {cols.slice(0, 12).map((c) => (
                <th key={c} className="py-2.5 px-3 whitespace-nowrap">{c}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {loading ? (
              <tr><td colSpan={Math.max(1, Math.min(cols.length, 12))} className="py-10 text-center text-slate-400">Loading dataset...</td></tr>
            ) : rows.length === 0 ? (
              <tr><td colSpan={Math.max(1, Math.min(cols.length, 12))} className="py-10 text-center text-slate-400">No matching rows found.</td></tr>
            ) : (
              rows.map((r: any, idx: number) => (
                <tr key={idx} className="hover:bg-slate-50">
                  {cols.slice(0, 12).map((c) => (
                    <td key={c} className="py-2 px-3 whitespace-nowrap">{r[c] === null || r[c] === undefined ? '—' : String(r[c])}</td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Page {page} of {totalPages}</span>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1 rounded border border-slate-200 bg-white disabled:opacity-40 cursor-pointer"
            >
              Previous
            </button>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="px-3 py-1 rounded border border-slate-200 bg-white disabled:opacity-40 cursor-pointer"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export const ExploreData: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlTab = searchParams.get('tab') || 'school';
  const [activeDataset, setActiveDataset] = useState<string>(urlTab);
  const [showInfo, setShowInfo] = useState<boolean>(false);
  const [registryRows, setRegistryRows] = useState<any[]>([]);
  const [registryMap, setRegistryMap] = useState<Record<string, any>>({});

  useEffect(() => {
    const nextTab = searchParams.get('tab') || 'school';
    setActiveDataset(nextTab);
  }, [searchParams]);

  useEffect(() => {
    api.getDatasets()
      .then((rows) => {
        setRegistryRows(rows || []);
        const map: Record<string, any> = {};
        (rows || []).forEach((r: any) => {
          map[r.dataset_key] = r;
        });
        setRegistryMap(map);
      })
      .catch(() => {});
  }, []);

  const customDatasets = registryRows.filter(
    (r) =>
      (String(r.file_path).startsWith('data/uploads') || String(r.file_path).includes('cleaned_')) &&
      (/\.(csv|xlsx|xls)$/i.test(String(r.file_path)))
  );

  const handleSelect = (id: string) => {
    setActiveDataset(id);
    setSearchParams({ tab: id });
  };

  const isCustom = activeDataset.startsWith('custom:');
  const customId = isCustom ? Number(activeDataset.split(':')[1]) : null;
  const customEntry = isCustom ? registryRows.find((r) => r.id === customId) : null;

  const currentMeta = DATASET_OPTIONS.find((d) => d.id === activeDataset) || DATASET_OPTIONS[0];
  const reg = customEntry || registryMap[currentMeta.registryKey];
  const lastUpdatedStr = reg?.updated_at
    ? reg.updated_at.slice(0, 10)
    : reg?.collection_date || currentMeta.updated;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <label htmlFor="explore-dataset-select" className="text-xs font-medium text-slate-500">
            Dataset
          </label>
          <select
            id="explore-dataset-select"
            value={activeDataset}
            onChange={(e) => handleSelect(e.target.value)}
            className="text-xs font-semibold bg-white border border-slate-200 rounded-md px-3 py-1.5 text-navy-900 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
          >
            <optgroup label="Core Official Datasets">
              {DATASET_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </optgroup>
            {customDatasets.length > 0 && (
              <optgroup label="Uploaded &amp; ETL Preprocessed Datasets">
                {customDatasets.map((cd) => (
                  <option key={cd.id} value={`custom:${cd.id}`}>
                    {cd.title} (v{cd.version})
                  </option>
                ))}
              </optgroup>
            )}
          </select>
        </div>

        <div className="flex items-center gap-3">
          <span className="hidden sm:inline text-[11px] text-slate-500">
            Source: <strong className="font-medium text-slate-700">{reg?.source_name || currentMeta.source}</strong> · Updated: <strong className="font-medium text-slate-700">{lastUpdatedStr}</strong>
          </span>
          <button
            onClick={() => setShowInfo((prev) => !prev)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-navy-900 px-2.5 py-1.5 rounded-md border border-slate-200 bg-white cursor-pointer"
          >
            <Info className="w-3.5 h-3.5 text-slate-400" />
            <span>{showInfo ? 'Hide metadata' : 'Metadata'}</span>
          </button>
        </div>
      </div>

      {showInfo && (
        <div className="bg-white border border-slate-200 rounded-lg px-4 py-3 text-xs text-slate-600 grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <span className="text-slate-400 block text-[11px]">Source</span>
            <span className="font-medium text-navy-900">{reg?.source_name || currentMeta.source}</span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Version / Reference Period</span>
            <span className="font-medium text-navy-900">{reg?.version || currentMeta.updated} ({lastUpdatedStr})</span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Coverage / Indicators</span>
            <span className="font-medium text-slate-700">
              {customEntry ? `${customEntry.row_count} rows × ${customEntry.column_count} cols` : currentMeta.cols}
            </span>
          </div>
        </div>
      )}

      <div>
        {isCustom && customId ? (
          <RegisteredDatasetExplorer datasetId={customId} />
        ) : activeDataset === 'higher' ? (
          <HigherEducationView />
        ) : activeDataset === 'employment' ? (
          <EducationEmploymentView />
        ) : activeDataset === 'historical' ? (
          <HistoricalComparisonView />
        ) : activeDataset === 'districts' ? (
          <DistrictIntelligence />
        ) : (
          <SchoolEducationView />
        )}
      </div>
    </div>
  );
};
