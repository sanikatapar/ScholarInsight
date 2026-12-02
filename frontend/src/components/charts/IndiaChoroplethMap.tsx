import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { ChartCard } from '@/components/ui/ChartCard';
import { getFeatureLabel, formatMetricValue } from '@/utils/featureLabels';

interface IndiaChoroplethMapProps {
  selectedMetric: string;
  selectedState: string;
  dataset?: 'udise_2025_26' | 'historical_2015_16';
  onDistrictSelect?: (districtData: any) => void;
  controls?: React.ReactNode;
  height?: number;
}

export const IndiaChoroplethMap: React.FC<IndiaChoroplethMapProps> = ({
  selectedMetric,
  selectedState,
  dataset = 'udise_2025_26',
  onDistrictSelect,
  controls,
  height = 420,
}) => {
  const [geoData, setGeoData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    setError(null);

    api.getDistrictGeoJSON(selectedMetric, selectedState, dataset)
      .then((res) => {
        if (isMounted) {
          setGeoData(res);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || 'Failed to load district geospatial boundaries.');
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [selectedMetric, selectedState, dataset]);

  const metricLabel = getFeatureLabel(selectedMetric);
  const features = geoData?.features || [];

  // Separate features with valid numeric metric vs missing (null) values
  const validLocations: string[] = [];
  const validZ: number[] = [];
  const validHover: string[] = [];
  const validProps: any[] = [];

  const missingLocations: string[] = [];
  const missingZ: number[] = [];
  const missingHover: string[] = [];
  const missingProps: any[] = [];

  features.forEach((feat: any) => {
    const props = feat.properties || {};
    const geoId = props.geo_id || `${props.NAME_1}::${props.NAME_2}`;
    const distName = props.district_name || props.NAME_2 || 'Unknown';
    const stateName = props.state_name || props.NAME_1 || 'India';
    const rawVal = props.metric_value;

    const isModern = dataset === 'udise_2025_26';
    const litStr = props.overall_literacy !== null && props.overall_literacy !== undefined ? `${props.overall_literacy}%` : 'N/A';
    const femStr = props.female_literacy !== null && props.female_literacy !== undefined ? `${props.female_literacy}%` : 'N/A';
    const elecStr = props.schools_with_electricity_pct !== undefined ? `${props.schools_with_electricity_pct}%` : 'N/A';
    const compStr = props.schools_with_computer_pct !== undefined ? `${props.schools_with_computer_pct}%` : 'N/A';
    const ptrStr = props.pupil_teacher_ratio !== undefined ? `${props.pupil_teacher_ratio}` : 'N/A';

    if (rawVal === null || rawVal === undefined) {
      missingLocations.push(geoId);
      missingZ.push(0);
      missingProps.push(props);
      missingHover.push(
        `<b>${distName}</b> (${stateName})<br>` +
        `<b>${metricLabel}:</b> Not recorded in baseline<br>` +
        `<b>School Electricity:</b> ${elecStr}<br>` +
        `<i>Click for district profile</i>`
      );
    } else {
      const numVal = Number(rawVal);
      validLocations.push(geoId);
      validZ.push(numVal);
      validProps.push(props);
      validHover.push(
        isModern
          ? `<b>${distName}</b> (${stateName}) — UDISE+ 2025-26<br>` +
            `<b>${metricLabel}:</b> ${formatMetricValue(selectedMetric, numVal)}<br>` +
            `<b>Electricity / Computers:</b> ${elecStr} / ${compStr}<br>` +
            `<b>PTR:</b> ${ptrStr} | <b>PGI Score:</b> ${props.pgi_score ?? 'N/A'}<br>` +
            `<i>Click for district profile</i>`
          : `<b>${distName}</b> (${stateName}) — Baseline<br>` +
            `<b>${metricLabel}:</b> ${formatMetricValue(selectedMetric, numVal)}<br>` +
            `<b>Overall / Female Literacy (2011):</b> ${litStr} / ${femStr}<br>` +
            `<b>School Electricity (2015-16):</b> ${elecStr}<br>` +
            `<i>Click for district profile</i>`
      );
    }
  });

  // Dynamic map observation
  let insightText: string | null = null;
  if (validZ.length > 0) {
    let minIdx = 0;
    let maxIdx = 0;
    for (let i = 1; i < validZ.length; i++) {
      if (validZ[i] < validZ[minIdx]) minIdx = i;
      if (validZ[i] > validZ[maxIdx]) maxIdx = i;
    }
    const maxP = validProps[maxIdx];
    const minP = validProps[minIdx];
    insightText =
      `Mapped ${features.length} district polygons (${validZ.length} with valid observations). ` +
      `Highest: ${maxP.district_name} (${maxP.state_name}) at ${formatMetricValue(selectedMetric, validZ[maxIdx])}; ` +
      `Lowest: ${minP.district_name} (${minP.state_name}) at ${formatMetricValue(selectedMetric, validZ[minIdx])}.`;
  }

  const isHigherWorse =
    selectedMetric === 'dropout_risk_index' ||
    selectedMetric === 'dropout_secondary_pct' ||
    selectedMetric === 'overall_ptr';
  const colorscale: any[] = isHigherWorse
    ? [
        [0.0, '#1E3A8A'],
        [0.4, '#60A5FA'],
        [0.7, '#F59E0B'],
        [1.0, '#DC2626'],
      ]
    : [
        [0.0, '#DC2626'],
        [0.35, '#F59E0B'],
        [0.68, '#3B82F6'],
        [1.0, '#0F2942'],
      ];

  const plotData: any[] = [];
  if (validLocations.length > 0) {
    plotData.push({
      type: 'choropleth',
      geojson: geoData,
      locations: validLocations,
      z: validZ,
      featureidkey: 'properties.geo_id',
      text: validHover,
      hoverinfo: 'text',
      customdata: validProps,
      colorscale,
      colorbar: {
        title: { text: getFeatureLabel(selectedMetric, true), font: { size: 10, color: '#334155' } },
        thickness: 11,
        len: 0.78,
        tickfont: { size: 9.5, color: '#64748B' },
      },
      marker: {
        line: { color: '#FFFFFF', width: 0.5 },
      },
    });
  }

  if (missingLocations.length > 0) {
    plotData.push({
      type: 'choropleth',
      geojson: geoData,
      locations: missingLocations,
      z: missingZ,
      featureidkey: 'properties.geo_id',
      text: missingHover,
      hoverinfo: 'text',
      customdata: missingProps,
      showscale: false,
      colorscale: [
        [0, '#E2E8F0'],
        [1, '#E2E8F0'],
      ],
      marker: {
        line: { color: '#FFFFFF', width: 0.5 },
      },
    });
  }

  const isAll = selectedState === 'All' || !selectedState;

  return (
    <ChartCard
      title="India District Choropleth Map"
      subtitle={`Spatial distribution of ${metricLabel} across ${selectedState === 'All' ? 'India' : selectedState}. Click any district to inspect.`}
      controls={controls}
      loading={loading}
      error={error}
      empty={!loading && !error && features.length === 0}
      emptyMessage={`No mapped geographic boundaries found for ${selectedState}.`}
      insight={insightText}
      heightClass="h-[420px]"
    >
      <div className="w-full rounded overflow-hidden" style={{ height }}>
        <Plot
          data={plotData}
          layout={{
            autosize: true,
            height,
            margin: { l: 0, r: 0, t: 4, b: 4 },
            paper_bgcolor: 'transparent',
            geo: {
              scope: 'asia',
              fitbounds: isAll ? undefined : 'locations',
              visible: false,
              showcountries: false,
              showcoastlines: false,
              showland: false,
              projection: { type: 'mercator' },
              ...(isAll
                ? {
                    lonaxis: { range: [67.5, 97.5] },
                    lataxis: { range: [6.5, 37.2] },
                  }
                : {}),
            },
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={{ displayModeBar: true, modeBarButtonsToRemove: ['lasso2d', 'select2d'], responsive: true, scrollZoom: true }}
          onClick={(event: any) => {
            if (event.points && event.points[0] && onDistrictSelect) {
              const featProps = event.points[0].customdata;
              if (featProps) onDistrictSelect(featProps);
            }
          }}
        />
      </div>
    </ChartCard>
  );
};
