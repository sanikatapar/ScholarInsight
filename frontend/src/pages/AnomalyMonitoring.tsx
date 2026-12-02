import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { api } from '@/services/api';
import { ChartCard } from '@/components/ui/ChartCard';

interface AnomalyMonitoringProps {
  defaultDataset?: 'udise_2025_26' | 'historical_2015_16';
}

export const AnomalyMonitoring: React.FC<AnomalyMonitoringProps> = ({ defaultDataset }) => {
  const { selectedState } = useOutletContext<{ selectedState: string }>();
  const [dataset, setDataset] = useState<'udise_2025_26' | 'historical_2015_16'>(defaultDataset || 'udise_2025_26');

  useEffect(() => {
    if (defaultDataset) setDataset(defaultDataset);
  }, [defaultDataset]);
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [allDistricts, setAllDistricts] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [statusFilter, setStatusFilter] = useState<string>('All');
  const [severityFilter, setSeverityFilter] = useState<string>('All');
  const [updatingId, setUpdatingId] = useState<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    loadData();
  }, [selectedState, statusFilter, severityFilter, dataset]);

  const loadData = () => {
    setLoading(true);
    setErrorMsg(null);
    Promise.all([
      api.getAnomalies({ state: selectedState, status: statusFilter, severity: severityFilter, dataset }),
      dataset === 'udise_2025_26'
        ? api.getModernSchoolEducation({ state: selectedState, limit: 800 }).then((r) => r.districts || [])
        : api.getDistricts({ state: selectedState, limit: 700 }),
    ])
      .then(([anomData, distData]) => {
        setAnomalies(anomData || []);
        setAllDistricts(distData || []);
        setLoading(false);
      })
      .catch((err) => {
        setErrorMsg(err.message || 'Failed to load anomaly data.');
        setLoading(false);
      });
  };

  const handleStatusChange = async (id: number, newStatus: string) => {
    setUpdatingId(id);
    setErrorMsg(null);
    try {
      await api.updateAnomalyStatus(id, newStatus, 'Updated in Anomaly Review');
      loadData();
    } catch (err: any) {
      setErrorMsg(err.message || 'Unable to update status.');
    } finally {
      setUpdatingId(null);
    }
  };

  const isModern = dataset === 'udise_2025_26';
  const normalPts = isModern
    ? allDistricts.filter((d) => !d.is_anomaly && d.electricity_pct !== null)
    : allDistricts.filter((d) => !d.is_anomaly && d.overall_literacy !== null);
  const anomPts = isModern
    ? allDistricts.filter((d) => d.is_anomaly && d.electricity_pct !== null)
    : allDistricts.filter((d) => d.is_anomaly && d.overall_literacy !== null);

  return (
    <div className="space-y-4">
      {/* Compact Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          {!defaultDataset && (
            <select
              aria-label="Anomaly Dataset"
              value={dataset}
              onChange={(e) => setDataset(e.target.value as any)}
              className="font-semibold bg-white border border-slate-200 rounded-md px-2.5 py-1.5 text-navy-900 cursor-pointer"
            >
              <option value="udise_2025_26">UDISE+ 2025–26 (784 Districts)</option>
              <option value="historical_2015_16">Baseline 2011 / 2015–16 Audit Queue</option>
            </select>
          )}
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="font-medium bg-white border border-slate-200 rounded-md px-2.5 py-1.5 cursor-pointer"
          >
            <option value="All">All Severities</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
          </select>
          {!isModern && (
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="font-medium bg-white border border-slate-200 rounded-md px-2.5 py-1.5 cursor-pointer"
            >
              <option value="All">All Statuses</option>
              <option value="Pending Verification">Pending Verification</option>
              <option value="Verified Normal">Verified Normal</option>
              <option value="Under Investigation">Under Investigation</option>
            </select>
          )}
        </div>
        <span className="text-slate-600 font-medium">
          <strong className="text-navy-900">{anomalies.length}</strong> outliers flagged
        </span>
      </div>

      {errorMsg && <div className="p-2.5 bg-red-50 border border-red-200 rounded text-xs text-red-700">{errorMsg}</div>}

      <ChartCard
        title="Outlier Districts vs. National Distribution"
        subtitle={
          isModern
            ? 'UDISE+ 2025–26 School Electricity (%) vs. Computers (%) · Isolation Forest outliers'
            : 'School Electricity (%) vs. Overall Literacy (%) · Isolation Forest outliers'
        }
        loading={loading}
        empty={!loading && allDistricts.length === 0}
        heightClass="h-80"
      >
        <Plot
          data={[
            {
              x: normalPts.map((d) => (isModern ? d.electricity_pct : d.schools_with_electricity_pct)),
              y: normalPts.map((d) => (isModern ? d.computer_pct : d.overall_literacy)),
              text: normalPts.map((d) =>
                isModern
                  ? `<b>${d.district_name}</b> (${d.state_name})<br>Electricity: ${d.electricity_pct}% · Computers: ${d.computer_pct}%`
                  : `<b>${d.name}</b> (${d.state_name})<br>Literacy: ${d.overall_literacy}% · Electricity: ${d.schools_with_electricity_pct}%`
              ),
              mode: 'markers',
              type: 'scatter',
              name: 'Normal',
              marker: { color: '#94A3B8', size: 5.5, opacity: 0.55 },
              hovertemplate: '%{text}<extra></extra>',
            },
            {
              x: anomPts.map((d) => (isModern ? d.electricity_pct : d.schools_with_electricity_pct)),
              y: anomPts.map((d) => (isModern ? d.computer_pct : d.overall_literacy)),
              text: anomPts.map((d) =>
                isModern
                  ? `<b>${d.district_name}</b> (${d.state_name})<br>Elec: ${d.electricity_pct}% · Comp: ${d.computer_pct}% · Drop Sec: ${d.dropout_secondary_pct}%`
                  : `<b>${d.name}</b> (${d.state_name})<br>Lit: ${d.overall_literacy}% · Elec: ${d.schools_with_electricity_pct}%`
              ),
              mode: 'markers',
              type: 'scatter',
              name: 'Outlier',
              marker: { color: '#DC2626', size: 8.5, symbol: 'diamond' },
              hovertemplate: '%{text}<extra></extra>',
            },
          ]}
          layout={{
            autosize: true,
            height: 300,
            margin: { l: 48, r: 16, t: 10, b: 48 },
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent',
            legend: { orientation: 'h', y: -0.18, x: 0 },
            xaxis: { title: { text: 'Electricity (%)', font: { size: 10 } }, gridcolor: '#F1F5F9' },
            yaxis: { title: { text: isModern ? 'Computers (%)' : 'Overall Literacy (%)', font: { size: 10 } }, gridcolor: '#F1F5F9' },
          }}
          useResizeHandler
          style={{ width: '100%', height: '300px' }}
          config={PLOT_EXPORT_CONFIG}
        />
      </ChartCard>

      {/* Flagged Districts Table */}
      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
            <tr>
              <th className="py-2.5 px-3">District</th>
              <th className="py-2.5 px-3">State</th>
              <th className="py-2.5 px-3 text-right">{isModern ? 'Sec Drop %' : 'Literacy %'}</th>
              <th className="py-2.5 px-3 text-right">Elec %</th>
              <th className="py-2.5 px-3 text-right">Comp %</th>
              <th className="py-2.5 px-3">Reason</th>
              <th className="py-2.5 px-3 text-center">Severity</th>
              <th className="py-2.5 px-3 text-center">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {loading ? (
              <tr><td colSpan={8} className="py-8 text-center text-slate-400">Loading...</td></tr>
            ) : anomalies.length === 0 ? (
              <tr><td colSpan={8} className="py-8 text-center text-slate-400">No flagged districts match filter.</td></tr>
            ) : (
              anomalies.map((anom) => (
                <tr key={anom.id} className="hover:bg-slate-50">
                  <td className="py-2 px-3 font-medium text-navy-900">{anom.district_name}</td>
                  <td className="py-2 px-3 text-slate-500">{anom.state_name}</td>
                  <td className="py-2 px-3 text-right font-mono">
                    {isModern
                      ? (anom.dropout_secondary_pct ?? '—') + '%'
                      : (anom.overall_literacy ?? '—') + '%'}
                  </td>
                  <td className="py-2 px-3 text-right font-mono">{anom.schools_with_electricity_pct ?? '—'}%</td>
                  <td className="py-2 px-3 text-right font-mono">{anom.schools_with_computer_pct ?? '—'}%</td>
                  <td className="py-2 px-3 max-w-xs text-slate-500">{anom.notes}</td>
                  <td className="py-2 px-3 text-center">
                    <span className={`text-[11px] font-semibold ${anom.severity === 'High' ? 'text-red-700' : 'text-amber-700'}`}>
                      {anom.severity}
                    </span>
                  </td>
                  <td className="py-2 px-3 text-center">
                    {isModern ? (
                      <span className="text-[11px] text-slate-500">{anom.review_status}</span>
                    ) : (
                      <select
                        value={anom.review_status}
                        disabled={updatingId === anom.id}
                        onChange={(e) => handleStatusChange(anom.id, e.target.value)}
                        className="text-xs bg-white border border-slate-200 rounded px-2 py-1 cursor-pointer"
                      >
                        <option value="Pending Verification">Pending Verification</option>
                        <option value="Verified Normal">Verified Normal</option>
                        <option value="Under Investigation">Under Investigation</option>
                      </select>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
