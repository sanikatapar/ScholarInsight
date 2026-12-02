import React, { useState, useEffect, useMemo } from 'react';
import Plot from 'react-plotly.js';
import { useOutletContext } from 'react-router-dom';
import { api } from '@/services/api';
import { Search, ArrowUpDown } from 'lucide-react';
import { ChartCard } from '@/components/ui/ChartCard';

export const SchoolEducationView: React.FC = () => {
  const { selectedState, setSelectedState, statesList } = useOutletContext<{
    selectedState: string;
    setSelectedState: (s: string) => void;
    statesList: Array<{ name: string; code: string }>;
  }>();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedDistrict, setSelectedDistrict] = useState<string>('All');
  const [selectedYear, setSelectedYear] = useState<string>('2025-26');
  const [sortCol, setSortCol] = useState<string>('infrastructure_composite_pct');
  const [sortAsc, setSortAsc] = useState<boolean>(false);

  useEffect(() => {
    setSelectedDistrict('All');
  }, [selectedState]);

  useEffect(() => {
    setLoading(true);
    api.getModernSchoolEducation({ state: selectedState, year: selectedYear, search: searchTerm, limit: 800 })
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [selectedState, selectedYear, searchTerm]);

  const rawDistricts = data?.districts || [];
  const stateRows = data?.states || [];

  const filteredDistricts = useMemo(() => {
    const base =
      selectedDistrict === 'All'
        ? rawDistricts
        : rawDistricts.filter((d: any) => d.district_name === selectedDistrict);
    return [...base].sort((a: any, b: any) => {
      const va = a[sortCol] ?? -1;
      const vb = b[sortCol] ?? -1;
      return sortAsc ? va - vb : vb - va;
    });
  }, [rawDistricts, selectedDistrict, sortCol, sortAsc]);

  const handleSort = (col: string) => {
    if (sortCol === col) setSortAsc(!sortAsc);
    else {
      setSortCol(col);
      setSortAsc(false);
    }
  };

  // Visualisation adapts dynamically to year/state/district selection
  const chartItems = selectedYear !== '2025-26'
    ? [...stateRows].sort((a: any, b: any) => (b.infrastructure_composite_pct ?? 0) - (a.infrastructure_composite_pct ?? 0)).slice(0, 15)
    : filteredDistricts.slice(0, 15);

  return (
    <div className="space-y-4">
      {/* Unified Filter Controls */}
      <div className="bg-white rounded-lg border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Filter by Year"
            value={selectedYear}
            onChange={(e) => setSelectedYear(e.target.value)}
            className="bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-medium text-navy-900 cursor-pointer"
          >
            <option value="2025-26">Year: 2025–26</option>
            <option value="2024-25">Year: 2024–25 (State)</option>
            <option value="2023-24">Year: 2023–24 (State)</option>
          </select>

          <select
            aria-label="Filter by State"
            value={selectedState}
            onChange={(e) => setSelectedState(e.target.value)}
            className="bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-medium text-navy-900 cursor-pointer"
          >
            <option value="All">All States &amp; UTs</option>
            {(statesList || []).map((st) => (
              <option key={st.code} value={st.name}>{st.name}</option>
            ))}
          </select>

          {selectedYear === '2025-26' && (
            <select
              aria-label="Filter by District"
              value={selectedDistrict}
              onChange={(e) => setSelectedDistrict(e.target.value)}
              className="bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-medium text-navy-900 max-w-[200px] cursor-pointer"
            >
              <option value="All">All Districts ({rawDistricts.length})</option>
              {rawDistricts.map((d: any) => (
                <option key={d.udise_district_code} value={d.district_name}>
                  {d.district_name} ({d.state_name})
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="flex items-center gap-3">
          <div className="relative w-52">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
            <input
              type="text"
              placeholder="Search district or state..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded focus:outline-none focus:ring-1 focus:ring-blue-600"
            />
          </div>
          <span className="text-slate-500 font-medium">
            <strong className="text-navy-900">{selectedYear === '2025-26' ? filteredDistricts.length : stateRows.length}</strong> records
          </span>
        </div>
      </div>

      {/* Relevant Visualisation */}
      <ChartCard
        title={
          selectedYear === '2025-26'
            ? `School Infrastructure vs. Digital Readiness (${selectedDistrict !== 'All' ? selectedDistrict : selectedState === 'All' ? 'Top 15 Districts' : selectedState})`
            : `State Infrastructure Composite vs. Digital Readiness (${selectedYear})`
        }
        subtitle={`UDISE+ ${selectedYear} percentage of schools equipped`}
        loading={loading}
        heightClass="h-64"
      >
        {chartItems.length > 0 && (
          <Plot
            data={[
              {
                name: 'Infra Composite (%)',
                x: chartItems.map((i: any) => i.district_name || i.state_name),
                y: chartItems.map((i: any) => i.infrastructure_composite_pct),
                type: 'bar',
                marker: { color: '#0F2942' },
              },
              {
                name: 'Computers (%)',
                x: chartItems.map((i: any) => i.district_name || i.state_name),
                y: chartItems.map((i: any) => i.computer_pct),
                type: 'bar',
                marker: { color: '#2563EB' },
              },
              {
                name: 'Internet (%)',
                x: chartItems.map((i: any) => i.district_name || i.state_name),
                y: chartItems.map((i: any) => i.internet_pct),
                type: 'bar',
                marker: { color: '#0D9488' },
              },
            ]}
            layout={{
              barmode: 'group',
              autosize: true,
              height: 245,
              margin: { l: 42, r: 12, t: 8, b: 75 },
              paper_bgcolor: 'transparent',
              plot_bgcolor: 'transparent',
              xaxis: { tickangle: -30, tickfont: { size: 9.5 } },
              yaxis: { title: { text: 'Coverage (%)', font: { size: 10 } }, range: [0, 105], gridcolor: '#F1F5F9' },
              legend: { orientation: 'h', y: 1.15, font: { size: 10 } },
            }}
            useResizeHandler
            style={{ width: '100%', height: '245px' }}
            config={{ displayModeBar: false, responsive: true }}
          />
        )}
      </ChartCard>

      {/* Clean Preview Table */}
      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto max-h-[480px]">
        {selectedYear === '2025-26' ? (
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="py-2.5 px-3">District</th>
                <th className="py-2.5 px-3">State</th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('total_schools')}>
                  Schools <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('total_students')}>
                  Students <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('overall_ptr')}>
                  PTR <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('electricity_pct')}>
                  Elec % <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('computer_pct')}>
                  Comp % <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('internet_pct')}>
                  Internet % <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('dropout_secondary_pct')}>
                  Sec Drop % <ArrowUpDown className="w-3 h-3 inline" />
                </th>
                <th className="py-2.5 px-3 text-right cursor-pointer" onClick={() => handleSort('pgi_score')}>
                  PGI Score <ArrowUpDown className="w-3 h-3 inline" />
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {loading ? (
                <tr><td colSpan={10} className="py-10 text-center text-slate-400">Loading districts...</td></tr>
              ) : filteredDistricts.length === 0 ? (
                <tr><td colSpan={10} className="py-10 text-center text-slate-400">No matching districts found.</td></tr>
              ) : (
                filteredDistricts.slice(0, 200).map((d: any) => (
                  <tr key={d.udise_district_code} className="hover:bg-slate-50">
                    <td className="py-2 px-3 font-medium text-navy-900">{d.district_name}</td>
                    <td className="py-2 px-3 text-slate-500">{d.state_name}</td>
                    <td className="py-2 px-3 text-right">{(d.total_schools ?? 0).toLocaleString('en-IN')}</td>
                    <td className="py-2 px-3 text-right">{(d.total_students ?? 0).toLocaleString('en-IN')}</td>
                    <td className="py-2 px-3 text-right">{d.overall_ptr ?? '—'}</td>
                    <td className="py-2 px-3 text-right">{d.electricity_pct ?? '—'}%</td>
                    <td className="py-2 px-3 text-right">{d.computer_pct ?? '—'}%</td>
                    <td className="py-2 px-3 text-right">{d.internet_pct ?? '—'}%</td>
                    <td className="py-2 px-3 text-right">{d.dropout_secondary_pct ?? '—'}%</td>
                    <td className="py-2 px-3 text-right font-semibold text-navy-900">{d.pgi_score ?? '—'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="py-2.5 px-3">State / UT</th>
                <th className="py-2.5 px-3">Year</th>
                <th className="py-2.5 px-3 text-right">Schools</th>
                <th className="py-2.5 px-3 text-right">Students</th>
                <th className="py-2.5 px-3 text-right">Teachers</th>
                <th className="py-2.5 px-3 text-right">PTR</th>
                <th className="py-2.5 px-3 text-right">Elec %</th>
                <th className="py-2.5 px-3 text-right">Comp %</th>
                <th className="py-2.5 px-3 text-right">Internet %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {stateRows.map((s: any) => (
                <tr key={s.state_name} className="hover:bg-slate-50">
                  <td className="py-2 px-3 font-medium text-navy-900">{s.state_name}</td>
                  <td className="py-2 px-3 text-slate-500">{s.year}</td>
                  <td className="py-2 px-3 text-right">{(s.total_schools ?? 0).toLocaleString('en-IN')}</td>
                  <td className="py-2 px-3 text-right">{(s.total_students ?? 0).toLocaleString('en-IN')}</td>
                  <td className="py-2 px-3 text-right">{(s.total_teachers ?? 0).toLocaleString('en-IN')}</td>
                  <td className="py-2 px-3 text-right">{s.overall_ptr ?? '—'}</td>
                  <td className="py-2 px-3 text-right">{s.electricity_pct ?? '—'}%</td>
                  <td className="py-2 px-3 text-right">{s.computer_pct ?? '—'}%</td>
                  <td className="py-2 px-3 text-right">{s.internet_pct ?? '—'}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export const HigherEducationView: React.FC = () => {
  const { selectedState, setSelectedState, statesList } = useOutletContext<{
    selectedState: string;
    setSelectedState: (s: string) => void;
    statesList: Array<{ name: string; code: string }>;
  }>();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    setLoading(true);
    api.getModernHigherEducation(selectedState)
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [selectedState]);

  const states = (data?.states || []).filter((s: any) =>
    s.state_name.toLowerCase().includes(searchTerm.toLowerCase())
  );
  const gerSorted = [...states]
    .filter((s: any) => s.ger_total !== null)
    .sort((a: any, b: any) => (b.ger_total ?? 0) - (a.ger_total ?? 0));

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Filter Higher Ed by State"
            value={selectedState}
            onChange={(e) => setSelectedState(e.target.value)}
            className="bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-medium text-navy-900 cursor-pointer"
          >
            <option value="All">All States &amp; UTs</option>
            {(statesList || []).map((st) => (
              <option key={st.code} value={st.name}>{st.name}</option>
            ))}
          </select>
          <span className="text-slate-500">Reference Year: <strong className="text-navy-900">2023–24</strong></span>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative w-52">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
            <input
              type="text"
              placeholder="Search state..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded focus:outline-none focus:ring-1 focus:ring-blue-600"
            />
          </div>
          <span className="text-slate-500 font-medium"><strong className="text-navy-900">{states.length}</strong> regions</span>
        </div>
      </div>

      <ChartCard
        title="State-wise Higher Education GER (AISHE 2023–24)"
        subtitle="Male vs. Female Gross Enrolment Ratio (Ages 18–23, %)"
        loading={loading}
        heightClass="h-64"
      >
        {gerSorted.length > 0 && (
          <Plot
            data={[
              { name: 'Male GER %', x: gerSorted.slice(0, 18).map((s: any) => s.state_name), y: gerSorted.slice(0, 18).map((s: any) => s.ger_male), type: 'bar', marker: { color: '#0F2942' } },
              { name: 'Female GER %', x: gerSorted.slice(0, 18).map((s: any) => s.state_name), y: gerSorted.slice(0, 18).map((s: any) => s.ger_female), type: 'bar', marker: { color: '#2563EB' } },
            ]}
            layout={{
              barmode: 'group',
              autosize: true,
              height: 250,
              margin: { l: 45, r: 15, t: 10, b: 80 },
              paper_bgcolor: 'transparent',
              plot_bgcolor: 'transparent',
              xaxis: { tickangle: -35, tickfont: { size: 9.5 } },
              yaxis: { title: { text: 'GER (%)' }, gridcolor: '#F1F5F9' },
              legend: { orientation: 'h', y: 1.15, font: { size: 10 } },
            }}
            useResizeHandler
            style={{ width: '100%', height: '250px' }}
            config={{ displayModeBar: false, responsive: true }}
          />
        )}
      </ChartCard>

      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
            <tr>
              <th className="py-2.5 px-3">State / UT</th>
              <th className="py-2.5 px-3 text-right">Universities</th>
              <th className="py-2.5 px-3 text-right">Colleges</th>
              <th className="py-2.5 px-3 text-right">Total Enrolment</th>
              <th className="py-2.5 px-3 text-right">GER %</th>
              <th className="py-2.5 px-3 text-right">GPI</th>
              <th className="py-2.5 px-3 text-right">Colleges/Lakh</th>
              <th className="py-2.5 px-3 text-right">Teachers</th>
              <th className="py-2.5 px-3 text-right">PTR</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {states.map((s: any) => (
              <tr key={s.state_name} className="hover:bg-slate-50">
                <td className="py-2 px-3 font-medium text-navy-900">{s.state_name}</td>
                <td className="py-2 px-3 text-right">{s.universities_registered}</td>
                <td className="py-2 px-3 text-right">{(s.colleges_registered ?? 0).toLocaleString('en-IN')}</td>
                <td className="py-2 px-3 text-right">{(s.enrolment_total ?? 0).toLocaleString('en-IN')}</td>
                <td className="py-2 px-3 text-right font-semibold text-blue-700">{s.ger_total ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{s.gpi_all ?? '—'}</td>
                <td className="py-2 px-3 text-right">{s.colleges_per_lakh_pop_18_23 ?? '—'}</td>
                <td className="py-2 px-3 text-right">{(s.teachers_total ?? 0).toLocaleString('en-IN')}</td>
                <td className="py-2 px-3 text-right">{s.ptr_all_institutions ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const EducationEmploymentView: React.FC = () => {
  const [sector, setSector] = useState<'rural+urban' | 'rural' | 'urban'>('rural+urban');
  const [gender, setGender] = useState<'person' | 'male' | 'female'>('person');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getModernEducationEmployment({ state: 'All India', sector, gender })
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [sector, gender]);

  const curve = (data?.education_employment_curve || []).filter(
    (r: any) => r.education_level !== 'all_levels' && r.education_level !== 'secondary_and_above'
  );
  const litStates = (data?.literacy_states || [])
    .filter((s: any) => s.state_name !== 'All India' && s.person_literacy_7plus !== null)
    .sort((a: any, b: any) => (b.person_literacy_7plus ?? 0) - (a.person_literacy_7plus ?? 0));

  const lvlLabels: Record<string, string> = {
    not_literate: 'Not Literate',
    literate_upto_primary: 'Primary',
    middle: 'Middle',
    secondary: 'Secondary',
    higher_secondary: 'Higher Sec.',
    diploma_certificate: 'Diploma',
    graduate: 'Graduate',
    post_graduate_and_above: 'Post Grad+',
  };

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2.5">
          <select value={sector} onChange={(e) => setSector(e.target.value as any)} className="bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-medium cursor-pointer">
            <option value="rural+urban">Sector: Rural + Urban</option>
            <option value="rural">Sector: Rural</option>
            <option value="urban">Sector: Urban</option>
          </select>
          <select value={gender} onChange={(e) => setGender(e.target.value as any)} className="bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 font-medium cursor-pointer">
            <option value="person">Gender: All Persons</option>
            <option value="male">Gender: Male</option>
            <option value="female">Gender: Female</option>
          </select>
        </div>
        <span className="text-slate-500 font-medium">
          <strong className="text-navy-900">{litStates.length}</strong> state literacy records · Jan–Dec 2025
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard
          title="LFPR, WPR & Unemployment Rate by Education (PLFS 2025)"
          subtitle="Age 15+ Usual Status (%) across educational attainment"
          loading={loading}
          heightClass="h-64"
        >
          {curve.length > 0 && (
            <Plot
              data={[
                { name: 'LFPR (%)', x: curve.map((c: any) => lvlLabels[c.education_level] || c.education_level), y: curve.map((c: any) => c.lfpr), type: 'bar', marker: { color: '#0F2942' } },
                { name: 'WPR (%)', x: curve.map((c: any) => lvlLabels[c.education_level] || c.education_level), y: curve.map((c: any) => c.wpr), type: 'bar', marker: { color: '#2563EB' } },
                { name: 'UR (%)', x: curve.map((c: any) => lvlLabels[c.education_level] || c.education_level), y: curve.map((c: any) => c.ur), type: 'scatter', mode: 'lines+markers', yaxis: 'y2', line: { color: '#DC2626', width: 2 } },
              ]}
              layout={{
                barmode: 'group',
                autosize: true,
                height: 250,
                margin: { l: 42, r: 42, t: 10, b: 60 },
                paper_bgcolor: 'transparent',
                plot_bgcolor: 'transparent',
                xaxis: { tickangle: -25, tickfont: { size: 9.5 } },
                yaxis: { title: { text: 'LFPR / WPR (%)', font: { size: 10 } }, range: [0, 100], gridcolor: '#F1F5F9' },
                yaxis2: { title: { text: 'UR (%)', font: { size: 10 } }, overlaying: 'y', side: 'right', range: [0, 25] },
                legend: { orientation: 'h', y: 1.15, font: { size: 10 } },
              }}
              useResizeHandler
              style={{ width: '100%', height: '250px' }}
              config={{ displayModeBar: false, responsive: true }}
            />
          )}
        </ChartCard>

        <ChartCard
          title="State Literacy Rates by Gender (PLFS 2025)"
          subtitle="Age 7+ Literacy (%) across states"
          loading={loading}
          heightClass="h-64"
        >
          {litStates.length > 0 && (
            <Plot
              data={[
                { name: 'Male %', x: litStates.slice(0, 18).map((s: any) => s.state_name), y: litStates.slice(0, 18).map((s: any) => s.male_literacy_7plus), type: 'bar', marker: { color: '#0F2942' } },
                { name: 'Female %', x: litStates.slice(0, 18).map((s: any) => s.state_name), y: litStates.slice(0, 18).map((s: any) => s.female_literacy_7plus), type: 'bar', marker: { color: '#2563EB' } },
              ]}
              layout={{
                barmode: 'group',
                autosize: true,
                height: 250,
                margin: { l: 42, r: 15, t: 10, b: 80 },
                paper_bgcolor: 'transparent',
                plot_bgcolor: 'transparent',
                xaxis: { tickangle: -38, tickfont: { size: 9 } },
                yaxis: { title: { text: 'Literacy (%)', font: { size: 10 } }, range: [45, 102], gridcolor: '#F1F5F9' },
                legend: { orientation: 'h', y: 1.15, font: { size: 10 } },
              }}
              useResizeHandler
              style={{ width: '100%', height: '250px' }}
              config={{ displayModeBar: false, responsive: true }}
            />
          )}
        </ChartCard>
      </div>

      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto max-h-[380px]">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
            <tr>
              <th className="py-2.5 px-3">State / UT</th>
              <th className="py-2.5 px-3 text-right">Literacy 7+ (All)</th>
              <th className="py-2.5 px-3 text-right">Male Lit 7+</th>
              <th className="py-2.5 px-3 text-right">Female Lit 7+</th>
              <th className="py-2.5 px-3 text-right">Literacy 5+</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {litStates.map((s: any) => (
              <tr key={s.state_name} className="hover:bg-slate-50">
                <td className="py-2 px-3 font-medium text-navy-900">{s.state_name}</td>
                <td className="py-2 px-3 text-right font-semibold text-blue-700">{s.person_literacy_7plus ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{s.male_literacy_7plus ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{s.female_literacy_7plus ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{s.person_literacy_5plus ?? '—'}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const HistoricalComparisonView: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    api.getHistoricalComparison()
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const rows = (data?.rows || []).filter((r: any) =>
    r.state_name.toLowerCase().includes(searchTerm.toLowerCase())
  );
  const topGains = [...rows]
    .filter((r: any) => r.electricity_change_pp_2015_to_2025 !== null)
    .sort((a: any, b: any) => (b.electricity_change_pp_2015_to_2025 ?? 0) - (a.electricity_change_pp_2015_to_2025 ?? 0))
    .slice(0, 15);

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="relative w-56">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
          <input
            type="text"
            placeholder="Filter state..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded focus:outline-none focus:ring-1 focus:ring-blue-600"
          />
        </div>
        <span className="text-slate-500 font-medium">
          <strong className="text-navy-900">{rows.length}</strong> state comparisons
        </span>
      </div>

      <ChartCard
        title="10-Year School Electrification Gains (2015–16 vs. 2025–26)"
        subtitle="Top 15 states by percentage-point infrastructure expansion"
        loading={loading}
        heightClass="h-64"
      >
        {topGains.length > 0 && (
          <Plot
            data={[
              { name: 'U-DISE 2015–16 (%)', x: topGains.map((r: any) => r.state_name), y: topGains.map((r: any) => r.udise_2015_16_electricity_pct), type: 'bar', marker: { color: '#CBD5E1' } },
              { name: 'UDISE+ 2025–26 (%)', x: topGains.map((r: any) => r.state_name), y: topGains.map((r: any) => r.udise_2025_26_electricity_pct), type: 'bar', marker: { color: '#0F2942' } },
            ]}
            layout={{
              barmode: 'group',
              autosize: true,
              height: 250,
              margin: { l: 45, r: 15, t: 10, b: 80 },
              paper_bgcolor: 'transparent',
              plot_bgcolor: 'transparent',
              xaxis: { tickangle: -35, tickfont: { size: 9.5 } },
              yaxis: { title: { text: 'Electricity (%)' }, range: [0, 105], gridcolor: '#F1F5F9' },
              legend: { orientation: 'h', y: 1.15, font: { size: 10 } },
            }}
            useResizeHandler
            style={{ width: '100%', height: '250px' }}
            config={{ displayModeBar: false, responsive: true }}
          />
        )}
      </ChartCard>

      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto max-h-[420px]">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
            <tr>
              <th className="py-2.5 px-3">State / UT</th>
              <th className="py-2.5 px-3 text-right">Lit 2011 %</th>
              <th className="py-2.5 px-3 text-right">Lit 2025 %</th>
              <th className="py-2.5 px-3 text-right">Lit Shift</th>
              <th className="py-2.5 px-3 text-right">Elec 15–16</th>
              <th className="py-2.5 px-3 text-right">Elec 25–26</th>
              <th className="py-2.5 px-3 text-right">Comp 15–16</th>
              <th className="py-2.5 px-3 text-right">Comp 25–26</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {rows.map((r: any) => (
              <tr key={r.state_name} className="hover:bg-slate-50">
                <td className="py-2 px-3 font-medium text-navy-900">{r.state_name}</td>
                <td className="py-2 px-3 text-right">{r.census_2011_literacy_pct ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{r.plfs_2025_literacy_pct ?? '—'}%</td>
                <td className="py-2 px-3 text-right font-semibold text-teal-700">
                  {r.literacy_change_pp_2011_to_2025 !== null ? `+${r.literacy_change_pp_2011_to_2025} pp` : '—'}
                </td>
                <td className="py-2 px-3 text-right">{r.udise_2015_16_electricity_pct ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{r.udise_2025_26_electricity_pct ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{r.udise_2015_16_computer_pct ?? '—'}%</td>
                <td className="py-2 px-3 text-right">{r.udise_2025_26_computer_pct ?? '—'}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
