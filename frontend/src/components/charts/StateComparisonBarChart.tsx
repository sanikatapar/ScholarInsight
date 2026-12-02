import React from 'react';
import Plot from 'react-plotly.js';
import { ChartCard } from '@/components/ui/ChartCard';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';

export interface StateComparisonItem {
  name: string;
  code: string;
  category?: string;
  districts_count: number;
  avg_literacy: number;
  avg_male_literacy: number;
  avg_female_literacy: number;
  literacy_gap: number;
  avg_electricity_pct: number;
  avg_computer_pct: number;
  avg_water_pct: number;
  avg_composite_index: number;
  [key: string]: any;
}

interface StateComparisonBarChartProps {
  states: StateComparisonItem[];
  metric: string;
  selectedState?: string;
  loading?: boolean;
  controls?: React.ReactNode;
  maxItems?: number;
  height?: number;
}

const METRIC_INFO: Record<string, { label: string; unit: string }> = {
  avg_literacy: { label: 'Mean Overall Literacy (%)', unit: '%' },
  avg_female_literacy: { label: 'Mean Female Literacy (%)', unit: '%' },
  avg_male_literacy: { label: 'Mean Male Literacy (%)', unit: '%' },
  avg_electricity_pct: { label: 'Schools with Electricity (%)', unit: '%' },
  avg_computer_pct: { label: 'Schools with Computers (%)', unit: '%' },
  avg_water_pct: { label: 'Schools with Drinking Water (%)', unit: '%' },
  avg_composite_index: { label: 'Composite Educational Index (/100)', unit: '' },
  plfs_literacy_7plus: { label: 'PLFS 2025 Literacy Rate (Age 7+ %)', unit: '%' },
  aishe_ger_total: { label: 'AISHE 2023–24 Higher Ed GER (18–23 yrs %)', unit: '%' },
  infrastructure_composite_pct: { label: 'UDISE+ 2025–26 Infrastructure Composite (%)', unit: '%' },
  digital_readiness_pct: { label: 'UDISE+ 2025–26 Digital Readiness (%)', unit: '%' },
  computer_pct: { label: 'UDISE+ 2025–26 Schools with Computers (%)', unit: '%' },
  internet_pct: { label: 'UDISE+ 2025–26 Schools with Internet (%)', unit: '%' },
  smart_classroom_func_pct: { label: 'UDISE+ 2025–26 Smart Classrooms (%)', unit: '%' },
  dropout_secondary_pct: { label: 'UDISE+ 2025–26 Secondary Dropout Rate (%)', unit: '%' },
};

export const StateComparisonBarChart: React.FC<StateComparisonBarChartProps> = ({
  states,
  metric,
  selectedState = 'All',
  loading = false,
  controls,
  maxItems,
  height = 420,
}) => {
  const info = METRIC_INFO[metric] || { label: metric, unit: '%' };

  const validStates = states
    .filter((s) => Number((s as any)[metric] ?? 0) > 0)
    .sort((a, b) => Number((b as any)[metric]) - Number((a as any)[metric]));

  const displayList = maxItems && validStates.length > maxItems
    ? [...validStates.slice(0, Math.ceil(maxItems / 2)), ...validStates.slice(-Math.floor(maxItems / 2))]
    : validStates;

  // Reverse for Plotly horizontal bar so highest sits at the top
  const ordered = [...displayList].reverse();
  const yLabels = ordered.map((s) => s.name);
  const xValues = ordered.map((s) => Number((s as any)[metric] ?? 0));

  const colors = ordered.map((s) => {
    if (selectedState !== 'All' && s.name === selectedState) return '#D97706';
    const val = Number((s as any)[metric] ?? 0);
    return val >= 80 ? '#0F2942' : val >= 65 ? '#2563EB' : '#64748B';
  });

  let insight: any = null;
  if (validStates.length >= 2) {
    const top = validStates[0];
    const bottom = validStates[validStates.length - 1];
    const topVal = Number((top as any)[metric]);
    const botVal = Number((bottom as any)[metric]);
    insight = {
      observation: `${top.name} ranks highest at ${topVal.toFixed(1)}${info.unit}, compared to ${bottom.name} at ${botVal.toFixed(1)}${info.unit}.`,
      interpretation: `A ${(topVal - botVal).toFixed(1)}${info.unit ? ' percentage-point' : '-point'} gap separates the highest and lowest performing states/UTs.`,
    };
  }

  return (
    <ChartCard
      title={`State-Wise Comparison: ${info.label}`}
      subtitle={maxItems ? `Top ${Math.ceil(maxItems / 2)} and bottom ${Math.floor(maxItems / 2)} States/UTs sorted by ${info.label}` : `All ${validStates.length} States & Union Territories sorted descending`}
      controls={controls}
      loading={loading}
      empty={!loading && validStates.length === 0}
      insight={insight}
      heightClass="h-[420px]"
    >
      <div className="w-full overflow-hidden" style={{ height }}>
        <Plot
          data={[
            {
              type: 'bar',
              orientation: 'h',
              y: yLabels,
              x: xValues,
              marker: { color: colors },
              text: xValues.map((v) => `${v.toFixed(1)}${info.unit}`),
              textposition: 'outside',
              textfont: { size: 9.5, color: '#334155' },
              hovertemplate: `<b>%{y}</b><br>${info.label}: %{x:.2f}${info.unit}<extra></extra>`,
            },
          ]}
          layout={{
            autosize: true,
            height,
            margin: { l: 135, r: 42, t: 8, b: 36 },
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent',
            xaxis: {
              title: { text: info.label, font: { size: 11, color: '#475569' } },
              range: [0, Math.min(112, Math.max(...xValues, 100) * 1.12)],
              tickfont: { size: 10, color: '#64748B' },
              gridcolor: '#F1F5F9',
            },
            yaxis: {
              tickfont: { size: 9.5, color: '#334155' },
              automargin: true,
            },
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={PLOT_EXPORT_CONFIG}
        />
      </div>
    </ChartCard>
  );
};
