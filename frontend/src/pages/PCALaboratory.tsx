import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { ChartCard } from '@/components/ui/ChartCard';
import { getFeatureLabel } from '@/utils/featureLabels';

const CLUSTER_COLORS = ['#DC2626', '#D97706', '#2563EB', '#0F2942', '#0D9488', '#64748B'];

interface PCALaboratoryProps {
  mode?: 'clustering' | 'pca';
  defaultDataset?: 'udise_2025_26' | 'historical_2015_16';
}

export const PCALaboratory: React.FC<PCALaboratoryProps> = ({ mode = 'clustering', defaultDataset }) => {
  const { selectedState } = useOutletContext<{ selectedState: string }>();
  const [dataset, setDataset] = useState<'udise_2025_26' | 'historical_2015_16'>(defaultDataset || 'udise_2025_26');

  useEffect(() => {
    if (defaultDataset) setDataset(defaultDataset);
  }, [defaultDataset]);
  const [pcaData, setPcaData] = useState<any>(null);
  const [kmeansData, setKmeansData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'2D' | '3D'>('2D');
  const [kClusters, setKClusters] = useState<number>(4);

  useEffect(() => {
    setLoading(true);
    setError(null);
    Promise.all([api.getPCA(3, selectedState, dataset), api.getKMeans(kClusters, selectedState, dataset)])
      .then(([pcaRes, kmRes]) => {
        setPcaData(pcaRes);
        setKmeansData(kmRes);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Insufficient districts in current scope.');
        setLoading(false);
      });
  }, [selectedState, kClusters, dataset]);

  const scatter2DTraces: any[] = [];
  if (kmeansData?.scatter_points && kmeansData?.cluster_summaries) {
    const labelMap: Record<number, string> = {};
    kmeansData.cluster_summaries.forEach((c: any) => {
      labelMap[c.cluster_id] = `C${c.cluster_id + 1}: ${c.cluster_label.split(':')[0]}`;
    });

    const grouped: Record<number, any[]> = {};
    kmeansData.scatter_points.forEach((pt: any) => {
      if (!grouped[pt.cluster_id]) grouped[pt.cluster_id] = [];
      grouped[pt.cluster_id].push(pt);
    });

    Object.entries(grouped).forEach(([cidStr, pts]) => {
      const cid = Number(cidStr);
      scatter2DTraces.push({
        x: pts.map((p) => p.x),
        y: pts.map((p) => p.y),
        text: pts.map(
          (p) =>
            `<b>${p.name}</b> (${p.state})<br>${dataset === 'udise_2025_26' ? 'Infra' : 'Literacy'}: ${p.metric_val ?? p.literacy}%`
        ),
        mode: 'markers',
        type: 'scatter',
        name: labelMap[cid] || `Cluster ${cid + 1}`,
        marker: { size: 6, color: CLUSTER_COLORS[cid % CLUSTER_COLORS.length], opacity: 0.8 },
        hovertemplate: '%{text}<extra></extra>',
      });
    });
  }

  const scatter3DTraces: any[] = pcaData?.projections
    ? [
        {
          x: pcaData.projections.map((p: any) => p.pc1),
          y: pcaData.projections.map((p: any) => p.pc2),
          z: pcaData.projections.map((p: any) => p.pc3),
          text: pcaData.projections.map((p: any) => `<b>${p.district_name}</b> (${p.state_name})`),
          mode: 'markers',
          type: 'scatter3d',
          marker: {
            size: 3.5,
            color: pcaData.projections.map((p: any) => p.pc1),
            colorscale: [[0, '#DC2626'], [0.5, '#2563EB'], [1, '#0F2942']],
            opacity: 0.85,
          },
          hovertemplate: '%{text}<extra></extra>',
        },
      ]
    : [];

  const screeData: any[] = pcaData?.explained_variance_ratio
    ? [
        {
          x: pcaData.explained_variance_ratio.map((_: number, i: number) => `PC${i + 1}`),
          y: pcaData.explained_variance_ratio.map((v: number) => +(v * 100).toFixed(1)),
          name: 'Individual %',
          type: 'bar',
          marker: { color: '#0F2942' },
        },
        {
          x: pcaData.cumulative_variance.map((_: number, i: number) => `PC${i + 1}`),
          y: pcaData.cumulative_variance.map((v: number) => +(v * 100).toFixed(1)),
          name: 'Cumulative %',
          type: 'scatter',
          mode: 'lines+markers',
          line: { color: '#2563EB', width: 2 },
        },
      ]
    : [];

  const pc1Loadings: Array<[string, number]> = pcaData?.loadings?.PC1
    ? (Object.entries(pcaData.loadings.PC1) as Array<[string, number]>).sort(
        (a, b) => Math.abs(b[1]) - Math.abs(a[1])
      )
    : [];

  const isModern = dataset === 'udise_2025_26';

  return (
    <div className="space-y-4">
      {/* Compact Controls Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          {!defaultDataset && (
            <select
              aria-label="Dataset"
              value={dataset}
              onChange={(e) => setDataset(e.target.value as any)}
              className="font-semibold bg-white border border-slate-200 rounded-md px-2.5 py-1.5 text-navy-900 cursor-pointer"
            >
              <option value="udise_2025_26">UDISE+ 2025–26 (784 Districts)</option>
              <option value="historical_2015_16">Baseline 2011 / 2015–16 (680 Districts)</option>
            </select>
          )}

          {mode === 'clustering' && (
            <>
              <select
                aria-label="Number of Clusters"
                value={kClusters}
                onChange={(e) => setKClusters(Number(e.target.value))}
                className="font-medium bg-white border border-slate-200 rounded-md px-2.5 py-1.5 cursor-pointer"
              >
                {[2, 3, 4, 5, 6].map((num) => (
                  <option key={num} value={num}>
                    k = {num} clusters
                  </option>
                ))}
              </select>
              {kmeansData && (
                <span className="text-xs font-medium text-blue-700 bg-blue-50 px-2.5 py-1 rounded border border-blue-100">
                  Silhouette {kmeansData.silhouette_score}
                </span>
              )}
            </>
          )}
        </div>
      </div>

      {mode === 'clustering' ? (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7">
              <ChartCard
                title={`K-Means Cluster Projection (k = ${kClusters})`}
                subtitle="Districts grouped by infrastructure, connectivity, PTR & outcome profile"
                loading={loading}
                error={error}
                heightClass="h-80"
              >
                <Plot
                  data={scatter2DTraces}
                  layout={{
                    autosize: true,
                    height: 300,
                    margin: { l: 45, r: 16, t: 10, b: 54 },
                    paper_bgcolor: 'transparent',
                    plot_bgcolor: 'transparent',
                    legend: { orientation: 'h', y: -0.2, x: 0, font: { size: 9.5 } },
                    xaxis: { title: { text: 'PC1', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                    yaxis: { title: { text: 'PC2', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                  }}
                  useResizeHandler
                  style={{ width: '100%', height: '300px' }}
                  config={{ displayModeBar: false, responsive: true }}
                />
              </ChartCard>
            </div>

            <div className="lg:col-span-5">
              <ChartCard
                title="Cluster Distribution"
                subtitle="Number of districts per tier"
                loading={loading}
                error={error}
                heightClass="h-80"
              >
                {kmeansData?.cluster_summaries && (
                  <Plot
                    data={[
                      {
                        x: kmeansData.cluster_summaries.map((c: any) => `C${c.cluster_id + 1}: ${c.cluster_label.split(':')[0]}`),
                        y: kmeansData.cluster_summaries.map((c: any) => c.district_count),
                        type: 'bar',
                        marker: {
                          color: kmeansData.cluster_summaries.map((_: any, i: number) => CLUSTER_COLORS[i % CLUSTER_COLORS.length]),
                        },
                      },
                    ]}
                    layout={{
                      autosize: true,
                      height: 300,
                      margin: { l: 42, r: 16, t: 10, b: 70 },
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      xaxis: { tickangle: -20, tickfont: { size: 9.5 } },
                      yaxis: { title: { text: 'Districts', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                    }}
                    useResizeHandler
                    style={{ width: '100%', height: '300px' }}
                    config={{ displayModeBar: false, responsive: true }}
                  />
                )}
              </ChartCard>
            </div>
          </div>

          {kmeansData?.elbow_curve && Array.isArray(kmeansData.elbow_curve) && (
            <ChartCard
              title="K-Means Elbow Method (Inertia vs K)"
              subtitle={`Within-cluster sum of squares across k = 2..7 (selected k = ${kClusters})`}
              loading={loading}
              error={error}
              heightClass="h-60"
            >
              <Plot
                data={[
                  {
                    x: kmeansData.elbow_curve.map((pt: any) => pt.k),
                    y: kmeansData.elbow_curve.map((pt: any) => pt.inertia),
                    type: 'scatter',
                    mode: 'lines+markers',
                    name: 'Inertia',
                    line: { color: '#1E40AF', width: 2 },
                    marker: {
                      color: kmeansData.elbow_curve.map((pt: any) => (pt.k === kClusters ? '#0D9488' : '#1E40AF')),
                      size: kmeansData.elbow_curve.map((pt: any) => (pt.k === kClusters ? 11 : 7)),
                    },
                  },
                ]}
                layout={{
                  autosize: true,
                  height: 220,
                  margin: { l: 55, r: 20, t: 10, b: 36 },
                  paper_bgcolor: 'transparent',
                  plot_bgcolor: 'transparent',
                  xaxis: { title: { text: 'Number of Clusters (K)', font: { size: 10 } }, dtick: 1, gridcolor: '#F1F5F9' },
                  yaxis: { title: { text: 'Inertia (WCSS)', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                }}
                useResizeHandler
                style={{ width: '100%', height: '220px' }}
                config={{ displayModeBar: false, responsive: true }}
              />
            </ChartCard>
          )}

          {kmeansData?.cluster_summaries && (
            <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                  <tr>
                    <th className="py-2.5 px-3">Cluster Tier</th>
                    <th className="py-2.5 px-3 text-right">Districts</th>
                    <th className="py-2.5 px-3 text-right">Share</th>
                    {isModern ? (
                      <>
                        <th className="py-2.5 px-3 text-right">Infra Composite</th>
                        <th className="py-2.5 px-3 text-right">Computers</th>
                        <th className="py-2.5 px-3 text-right">Internet</th>
                        <th className="py-2.5 px-3 text-right">PTR</th>
                      </>
                    ) : (
                      <>
                        <th className="py-2.5 px-3 text-right">Literacy</th>
                        <th className="py-2.5 px-3 text-right">Electricity</th>
                        <th className="py-2.5 px-3 text-right">Computers</th>
                      </>
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {kmeansData.cluster_summaries.map((c: any) => (
                    <tr key={c.cluster_id} className="hover:bg-slate-50">
                      <td className="py-2 px-3 font-medium text-navy-900">{c.cluster_label}</td>
                      <td className="py-2 px-3 text-right font-semibold">{c.district_count}</td>
                      <td className="py-2 px-3 text-right">{c.percentage}%</td>
                      {isModern ? (
                        <>
                          <td className="py-2 px-3 text-right">{c.metrics.infrastructure_composite_pct}%</td>
                          <td className="py-2 px-3 text-right">{c.metrics.computer_pct}%</td>
                          <td className="py-2 px-3 text-right">{c.metrics.internet_pct}%</td>
                          <td className="py-2 px-3 text-right">{c.metrics.overall_ptr}</td>
                        </>
                      ) : (
                        <>
                          <td className="py-2 px-3 text-right">{c.metrics.overall_literacy}%</td>
                          <td className="py-2 px-3 text-right">{c.metrics.schools_with_electricity_pct}%</td>
                          <td className="py-2 px-3 text-right">{c.metrics.schools_with_computer_pct}%</td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-7">
            <ChartCard
              title="PCA Feature Space Projection"
              subtitle={`First 2 components capture ${pcaData?.cumulative_variance?.[1] ? (pcaData.cumulative_variance[1] * 100).toFixed(1) : '—'}% of variance`}
              loading={loading}
              error={error}
              heightClass="h-80"
              controls={
                <div className="flex items-center gap-1 bg-slate-100 p-0.5 rounded">
                  <button
                    onClick={() => setViewMode('2D')}
                    className={`px-2 py-1 text-[11px] font-semibold rounded cursor-pointer ${
                      viewMode === '2D' ? 'bg-white text-navy-900' : 'text-slate-500'
                    }`}
                  >
                    2D
                  </button>
                  <button
                    onClick={() => setViewMode('3D')}
                    className={`px-2 py-1 text-[11px] font-semibold rounded cursor-pointer ${
                      viewMode === '3D' ? 'bg-white text-navy-900' : 'text-slate-500'
                    }`}
                  >
                    3D
                  </button>
                </div>
              }
            >
              <Plot
                data={viewMode === '2D' ? scatter2DTraces : scatter3DTraces}
                layout={{
                  autosize: true,
                  height: 300,
                  margin: { l: 45, r: 16, t: 10, b: 50 },
                  paper_bgcolor: 'transparent',
                  plot_bgcolor: 'transparent',
                  showlegend: viewMode === '2D',
                  legend: { orientation: 'h', y: -0.2, x: 0, font: { size: 9.5 } },
                  xaxis: { title: { text: 'PC1', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                  yaxis: { title: { text: 'PC2', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                }}
                useResizeHandler
                style={{ width: '100%', height: '300px' }}
                config={{ displayModeBar: false, responsive: true }}
              />
            </ChartCard>
          </div>

          <div className="lg:col-span-5 space-y-5">
            <ChartCard
              title="Scree Plot: Variance Explained"
              subtitle="Variance captured per principal component"
              loading={loading}
              error={error}
              heightClass="h-56"
            >
              <Plot
                data={screeData}
                layout={{
                  autosize: true,
                  height: 200,
                  margin: { l: 42, r: 16, t: 8, b: 36 },
                  paper_bgcolor: 'transparent',
                  plot_bgcolor: 'transparent',
                  legend: { orientation: 'h', y: 1.15, font: { size: 9.5 } },
                  yaxis: { range: [0, 105], gridcolor: '#F1F5F9' },
                }}
                useResizeHandler
                style={{ width: '100%', height: '200px' }}
                config={{ displayModeBar: false, responsive: true }}
              />
            </ChartCard>

            <ChartCard
              title="PC1 Feature Loadings"
              subtitle="Primary axis feature weights"
              loading={loading}
              error={error}
              heightClass="h-56"
            >
              <Plot
                data={[
                  {
                    type: 'bar',
                    orientation: 'h',
                    y: [...pc1Loadings].reverse().map(([f]) => getFeatureLabel(f, true)),
                    x: [...pc1Loadings].reverse().map(([, v]) => v),
                    marker: {
                      color: [...pc1Loadings].reverse().map(([, v]) => (v >= 0 ? '#0F2942' : '#DC2626')),
                    },
                  },
                ]}
                layout={{
                  autosize: true,
                  height: 200,
                  margin: { l: 110, r: 12, t: 6, b: 28 },
                  paper_bgcolor: 'transparent',
                  plot_bgcolor: 'transparent',
                  xaxis: { gridcolor: '#F1F5F9', tickfont: { size: 9.5 } },
                  yaxis: { tickfont: { size: 9.5 } },
                }}
                useResizeHandler
                style={{ width: '100%', height: '200px' }}
                config={{ displayModeBar: false, responsive: true }}
              />
            </ChartCard>
          </div>
        </div>
      )}
    </div>
  );
};
