import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { api } from '@/services/api';
import { Search, Filter, Eye, ArrowUpDown, GitCompare } from 'lucide-react';
import { ChartCard } from '@/components/ui/ChartCard';

export const DistrictIntelligence: React.FC = () => {
  const { selectedState } = useOutletContext<{ selectedState: string }>();
  const [districts, setDistricts] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [clusterFilter, setClusterFilter] = useState<string>('All');
  const [sortField, setSortField] = useState<string>('overall_literacy');
  const [sortAsc, setSortAsc] = useState<boolean>(false);
  const [selectedDistrict, setSelectedDistrict] = useState<any>(null);

  // Side-by-side district comparison
  const [compareA, setCompareA] = useState<number | ''>('');
  const [compareB, setCompareB] = useState<number | ''>('');

  useEffect(() => {
    setLoading(true);
    setError(null);
    api.getDistricts({
      state: selectedState,
      cluster: clusterFilter,
      limit: 700,
    })
      .then((data) => {
        setDistricts(data || []);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load districts.');
        setLoading(false);
      });
  }, [selectedState, clusterFilter]);

  // Default comparison selections once districts load
  useEffect(() => {
    const valid = districts.filter((d) => d.overall_literacy !== null && d.overall_literacy !== undefined);
    if (valid.length >= 2) {
      const sorted = [...valid].sort((a, b) => b.overall_literacy - a.overall_literacy);
      setCompareA(sorted[0].id);
      setCompareB(sorted[sorted.length - 1].id);
    } else if (districts.length >= 2) {
      setCompareA(districts[0].id);
      setCompareB(districts[1].id);
    } else {
      setCompareA('');
      setCompareB('');
    }
  }, [districts]);

  const filteredDistricts = useMemo(() => {
    const q = searchQuery.toLowerCase();
    const list = districts.filter(
      (d) =>
        d.name.toLowerCase().includes(q) ||
        d.state_name.toLowerCase().includes(q)
    );
    return list.sort((a, b) => {
      const va = a[sortField] ?? -1;
      const vb = b[sortField] ?? -1;
      return sortAsc ? va - vb : vb - va;
    });
  }, [districts, searchQuery, sortField, sortAsc]);

  const distA = districts.find((d) => d.id === Number(compareA));
  const distB = districts.find((d) => d.id === Number(compareB));

  const toggleSort = (field: string) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Interactive Two-District Visual Comparison */}
      {districts.length >= 2 && distA && distB && (
        <ChartCard
          title="Side-by-Side District Comparison"
          subtitle="Compare literacy and school infrastructure percentages between any two districts in scope"
          controls={
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <GitCompare className="w-3.5 h-3.5 text-slate-400" />
              <select
                aria-label="First District"
                value={compareA}
                onChange={(e) => setCompareA(Number(e.target.value))}
                className="bg-slate-50 border border-slate-300 rounded px-2 py-1 text-xs font-medium max-w-[180px]"
              >
                {districts.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.state_name})
                  </option>
                ))}
              </select>
              <span className="text-slate-400 font-semibold">vs</span>
              <select
                aria-label="Second District"
                value={compareB}
                onChange={(e) => setCompareB(Number(e.target.value))}
                className="bg-slate-50 border border-slate-300 rounded px-2 py-1 text-xs font-medium max-w-[180px]"
              >
                {districts.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.state_name})
                  </option>
                ))}
              </select>
            </div>
          }
          heightClass="h-64"
          insight={`Comparing ${distA.name} (${distA.state_name}) and ${distB.name} (${distB.state_name}): Composite Index difference is ${Math.abs((distA.composite_educational_index || 0) - (distB.composite_educational_index || 0)).toFixed(1)} points.`}
        >
          <Plot
            data={[
              {
                x: ['Overall Literacy', 'Female Literacy', 'Male Literacy', 'Electricity', 'Computers', 'Composite Index'],
                y: [
                  distA.overall_literacy ?? 0,
                  distA.female_literacy ?? 0,
                  distA.male_literacy ?? 0,
                  distA.schools_with_electricity_pct ?? 0,
                  distA.schools_with_computer_pct ?? 0,
                  distA.composite_educational_index ?? 0,
                ],
                name: `${distA.name} (${distA.state_name})`,
                type: 'bar',
                marker: { color: '#0F2942' },
              },
              {
                x: ['Overall Literacy', 'Female Literacy', 'Male Literacy', 'Electricity', 'Computers', 'Composite Index'],
                y: [
                  distB.overall_literacy ?? 0,
                  distB.female_literacy ?? 0,
                  distB.male_literacy ?? 0,
                  distB.schools_with_electricity_pct ?? 0,
                  distB.schools_with_computer_pct ?? 0,
                  distB.composite_educational_index ?? 0,
                ],
                name: `${distB.name} (${distB.state_name})`,
                type: 'bar',
                marker: { color: '#3B82F6' },
              },
            ]}
            layout={{
              autosize: true,
              height: 240,
              barmode: 'group',
              margin: { l: 45, r: 16, t: 10, b: 42 },
              paper_bgcolor: 'transparent',
              plot_bgcolor: 'transparent',
              legend: { orientation: 'h', y: 1.12, x: 0, font: { size: 10 } },
              yaxis: {
                title: { text: 'Score / %', font: { size: 10.5, color: '#475569' } },
                range: [0, 105],
                gridcolor: '#F1F5F9',
              },
              xaxis: { tickfont: { size: 10, color: '#334155' } },
            }}
            useResizeHandler={true}
            style={{ width: '100%', height: '100%' }}
            config={PLOT_EXPORT_CONFIG}
          />
        </ChartCard>
      )}

      {/* Filter & Search Bar */}
      <div className="bg-white p-4 rounded-lg border border-slate-200 flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search district or state name..."
            className="w-full pl-9 pr-4 py-1.5 text-xs border border-slate-300 rounded-md bg-white focus:outline-none focus:ring-1 focus:ring-blue-600"
          />
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-600">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <span>Cluster:</span>
          <select
            value={clusterFilter}
            onChange={(e) => setClusterFilter(e.target.value)}
            className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
          >
            <option value="All">All Clusters</option>
            <option value="Aspirational: Critical Infrastructure & High Need">Aspirational (High Need)</option>
            <option value="Developing: Moderate Literacy & Rural Disparity">Developing</option>
            <option value="Progressing: Strong Coverage & Urbanizing">Progressing</option>
            <option value="Advanced: High Literacy & Educational Hub">Advanced</option>
          </select>
        </div>
      </div>

      {/* Main Table */}
      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto max-h-[540px]">
          <table className="w-full text-left text-xs border-collapse">
            <thead className="bg-slate-50 sticky top-0 border-b border-slate-200 text-slate-600 uppercase text-[10px] tracking-wider z-10">
              <tr>
                <th className="py-2.5 px-3">District</th>
                <th className="py-2.5 px-3">State</th>
                <th className="py-2.5 px-3 text-right cursor-pointer hover:text-navy-900" onClick={() => toggleSort('population')}>
                  Population <ArrowUpDown className="w-3 h-3 inline ml-0.5" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer hover:text-navy-900" onClick={() => toggleSort('overall_literacy')}>
                  Literacy % <ArrowUpDown className="w-3 h-3 inline ml-0.5" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer hover:text-navy-900" onClick={() => toggleSort('female_literacy')}>
                  Female Lit % <ArrowUpDown className="w-3 h-3 inline ml-0.5" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer hover:text-navy-900" onClick={() => toggleSort('schools_with_electricity_pct')}>
                  Electricity % <ArrowUpDown className="w-3 h-3 inline ml-0.5" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer hover:text-navy-900" onClick={() => toggleSort('schools_with_computer_pct')}>
                  Computers % <ArrowUpDown className="w-3 h-3 inline ml-0.5" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer hover:text-navy-900" onClick={() => toggleSort('composite_educational_index')}>
                  Index <ArrowUpDown className="w-3 h-3 inline ml-0.5" />
                </th>
                <th className="py-2.5 px-3">Cluster</th>
                <th className="py-2.5 px-3 text-center">Profile</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {loading ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-slate-400">
                    Loading district records...
                  </td>
                </tr>
              ) : error ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-red-600">{error}</td>
                </tr>
              ) : filteredDistricts.length === 0 ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-slate-400">
                    No matching districts found.
                  </td>
                </tr>
              ) : (
                filteredDistricts.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50 transition-colors">
                    <td className="py-2.5 px-3 font-semibold text-navy-900">{d.name}</td>
                    <td className="py-2.5 px-3 text-slate-500">{d.state_name}</td>
                    <td className="py-2.5 px-3 text-right">
                      {d.population ? d.population.toLocaleString('en-IN') : 'N/A'}
                    </td>
                    <td className="py-2.5 px-3 text-right font-semibold text-slate-900">
                      {d.overall_literacy !== null && d.overall_literacy !== undefined ? `${d.overall_literacy}%` : 'N/A'}
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      {d.female_literacy !== null && d.female_literacy !== undefined ? `${d.female_literacy}%` : 'N/A'}
                    </td>
                    <td className="py-2.5 px-3 text-right">{d.schools_with_electricity_pct}%</td>
                    <td className="py-2.5 px-3 text-right">{d.schools_with_computer_pct}%</td>
                    <td className="py-2.5 px-3 text-right font-semibold text-blue-700">
                      {d.composite_educational_index}
                    </td>
                    <td className="py-2.5 px-3 text-slate-600">{d.cluster_label?.split(':')[0]}</td>
                    <td className="py-2.5 px-3 text-center">
                      <button
                        onClick={() => setSelectedDistrict(d)}
                        className="p-1 hover:bg-slate-200 rounded text-slate-500 hover:text-navy-900 transition-colors cursor-pointer"
                        title="Inspect District Profile"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* District Detail Modal */}
      {selectedDistrict && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-lg w-full p-6 shadow-lg max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between pb-3 border-b border-slate-100 mb-4">
              <div>
                <h3 className="text-base font-bold text-navy-900">{selectedDistrict.name}</h3>
                <p className="text-xs text-slate-500">
                  {selectedDistrict.state_name} • {selectedDistrict.cluster_label}
                </p>
              </div>
              <button
                onClick={() => setSelectedDistrict(null)}
                className="text-slate-400 hover:text-slate-700 font-semibold p-1 cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <h4 className="font-semibold text-navy-900 mb-2">Demographics (Census 2011)</h4>
                <div className="grid grid-cols-2 gap-2 bg-slate-50 p-3 rounded border border-slate-200">
                  <div>Population: <b>{selectedDistrict.population ? selectedDistrict.population.toLocaleString('en-IN') : 'N/A'}</b></div>
                  <div>Urbanization: <b>{selectedDistrict.urban_pop_pct !== null ? `${selectedDistrict.urban_pop_pct}%` : 'N/A'}</b></div>
                  <div>SC Share: <b>{selectedDistrict.sc_pop_pct !== null ? `${selectedDistrict.sc_pop_pct}%` : 'N/A'}</b></div>
                  <div>ST Share: <b>{selectedDistrict.st_pop_pct !== null ? `${selectedDistrict.st_pop_pct}%` : 'N/A'}</b></div>
                  <div>Overall Literacy: <b>{selectedDistrict.overall_literacy !== null ? `${selectedDistrict.overall_literacy}%` : 'N/A'}</b></div>
                  <div>Sex Ratio: <b>{selectedDistrict.sex_ratio ?? 'N/A'}</b></div>
                </div>
              </div>

              <div>
                <h4 className="font-semibold text-navy-900 mb-2">School Infrastructure (U-DISE 2015–16)</h4>
                <div className="grid grid-cols-2 gap-2 bg-slate-50 p-3 rounded border border-slate-200">
                  <div>Total Schools: <b>{selectedDistrict.total_schools?.toLocaleString('en-IN')}</b></div>
                  <div>Drinking Water: <b>{selectedDistrict.schools_with_water_pct}%</b></div>
                  <div>Electricity: <b>{selectedDistrict.schools_with_electricity_pct}%</b></div>
                  <div>Girls Toilets: <b>{selectedDistrict.schools_with_girls_toilet_pct}%</b></div>
                  <div>Computers: <b>{selectedDistrict.schools_with_computer_pct}%</b></div>
                  <div>Composite Index: <b>{selectedDistrict.composite_educational_index}/100</b></div>
                </div>
              </div>
            </div>

            <div className="mt-5 pt-3 border-t border-slate-100 flex justify-end">
              <button
                onClick={() => setSelectedDistrict(null)}
                className="px-4 py-1.5 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 transition-colors cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
