import React from 'react';
import Plot from 'react-plotly.js';
import { ChartCard } from '@/components/ui/ChartCard';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { StateComparisonItem } from './StateComparisonBarChart';

interface GenderGapChartProps {
  states: StateComparisonItem[];
  districts?: any[];
  selectedState: string;
  loading?: boolean;
  controls?: React.ReactNode;
}

export const GenderGapChart: React.FC<GenderGapChartProps> = ({
  states,
  districts = [],
  selectedState,
  loading = false,
  controls,
}) => {
  const isSingleState = selectedState !== 'All' && districts.length > 0;

  let items: Array<{ name: string; male: number; female: number; gap: number }> = [];
  if (isSingleState) {
    items = districts
      .filter((d) => d.male_literacy > 0 && d.female_literacy > 0)
      .map((d) => ({
        name: d.name,
        male: Number(d.male_literacy),
        female: Number(d.female_literacy),
        gap: Number((d.male_literacy - d.female_literacy).toFixed(1)),
      }))
      .sort((a, b) => b.gap - a.gap)
      .slice(0, 15);
  } else {
    items = states
      .filter((s) => s.avg_male_literacy > 0 && s.avg_female_literacy > 0)
      .map((s) => ({
        name: s.name,
        male: s.avg_male_literacy,
        female: s.avg_female_literacy,
        gap: s.literacy_gap,
      }))
      .sort((a, b) => b.gap - a.gap)
      .slice(0, 14);
  }

  let insight: any = null;
  if (items.length > 0) {
    const widest = items[0];
    const avgGap = items.reduce((acc, i) => acc + i.gap, 0) / items.length;
    insight = {
      observation: `${widest.name} exhibits the widest gender literacy gap (${widest.gap.toFixed(1)} pts: Male ${widest.male.toFixed(1)}% vs Female ${widest.female.toFixed(1)}%).`,
      interpretation: `Average gender gap across displayed ${isSingleState ? 'districts' : 'states'} is ${avgGap.toFixed(1)} percentage points.`,
    };
  }

  return (
    <ChartCard
      title={`Gender Literacy Gap Analysis (${isSingleState ? selectedState : 'Top 14 States by Gap'})`}
      subtitle="Comparison of Male vs. Female Literacy Rates (%) sorted by widest gender disparity"
      controls={controls}
      loading={loading}
      empty={!loading && items.length === 0}
      insight={insight}
    >
      <Plot
        data={[
          {
            x: items.map((i) => i.name),
            y: items.map((i) => i.male),
            type: 'bar',
            name: 'Male Literacy (%)',
            marker: { color: '#0F2942' },
            hovertemplate: '<b>%{x}</b><br>Male Literacy: %{y:.1f}%<extra></extra>',
          },
          {
            x: items.map((i) => i.name),
            y: items.map((i) => i.female),
            type: 'bar',
            name: 'Female Literacy (%)',
            marker: { color: '#3B82F6' },
            hovertemplate: '<b>%{x}</b><br>Female Literacy: %{y:.1f}%<extra></extra>',
          },
        ]}
        layout={{
          autosize: true,
          height: 300,
          barmode: 'group',
          margin: { l: 45, r: 16, t: 10, b: 85 },
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          showlegend: true,
          legend: { orientation: 'h', y: 1.08, x: 0 },
          xaxis: {
            tickangle: -35,
            tickfont: { size: 9.5, color: '#475569' },
          },
          yaxis: {
            title: { text: 'Literacy Rate (%)', font: { size: 11, color: '#475569' } },
            range: [0, 105],
            tickfont: { size: 10, color: '#64748B' },
            gridcolor: '#F1F5F9',
          },
        }}
        useResizeHandler={true}
        style={{ width: '100%', height: '100%' }}
        config={PLOT_EXPORT_CONFIG}
      />
    </ChartCard>
  );
};

