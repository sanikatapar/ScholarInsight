export const PLOT_EXPORT_CONFIG: Partial<Plotly.Config> = {
  displayModeBar: 'hover',
  displaylogo: false,
  modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d'],
  toImageButtonOptions: {
    format: 'png',
    filename: 'scholarinsight_chart',
    scale: 2,
  },
  responsive: true,
};
