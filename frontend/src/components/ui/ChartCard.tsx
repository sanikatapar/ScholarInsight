import React from 'react';

interface ChartCardProps {
  title: string;
  subtitle?: string;
  controls?: React.ReactNode;
  insight?: {
    observation?: string;
    interpretation?: string;
    keyFinding?: string;
  } | string | null;
  loading?: boolean;
  error?: string | null;
  empty?: boolean;
  emptyMessage?: string;
  heightClass?: string;
  children: React.ReactNode;
}

export const ChartCard: React.FC<ChartCardProps> = ({
  title,
  subtitle,
  controls,
  insight,
  loading = false,
  error = null,
  empty = false,
  emptyMessage = 'No data available for the selected filter.',
  heightClass = 'h-80',
  children,
}) => {
  const compactInsight =
    typeof insight === 'string'
      ? insight
      : insight?.observation || insight?.keyFinding || insight?.interpretation || null;

  return (
    <div className="bg-white rounded-lg border border-slate-200 p-4 sm:p-5 flex flex-col">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-slate-100 mb-3">
        <div className="min-w-0">
          <h3 className="text-[13px] font-semibold text-navy-900 tracking-tight truncate">{title}</h3>
          {subtitle && <p className="text-[11px] text-slate-400 truncate mt-0.5">{subtitle}</p>}
        </div>
        {controls && <div className="flex flex-wrap items-center gap-2">{controls}</div>}
      </div>

      <div className="flex-1 min-h-0">
        {loading ? (
          <div className={`${heightClass} flex flex-col items-center justify-center bg-slate-50/50 rounded`}>
            <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin mb-2" />
            <span className="text-[11px] text-slate-400">Loading chart...</span>
          </div>
        ) : error ? (
          <div className={`${heightClass} flex items-center justify-center bg-red-50/40 rounded border border-red-100 p-4 text-center text-xs text-red-600`}>
            {error}
          </div>
        ) : empty ? (
          <div className={`${heightClass} flex items-center justify-center bg-slate-50/50 rounded text-xs text-slate-400`}>
            {emptyMessage}
          </div>
        ) : (
          children
        )}
      </div>

      {!loading && !error && !empty && compactInsight && (
        <p className="mt-2.5 pt-2.5 border-t border-slate-100 text-[11px] text-slate-500 leading-relaxed">
          {compactInsight}
        </p>
      )}
    </div>
  );
};
