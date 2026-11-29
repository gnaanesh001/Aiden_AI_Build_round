import React from 'react';
import { MetricStats } from '../types';

interface KPICardProps {
  title: string;
  stats?: MetricStats | null;
  unit?: string;
  isPercentage?: boolean;
}

export const KPICard: React.FC<KPICardProps> = ({ title, stats, unit = '', isPercentage = false }) => {
  if (!stats) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">{title}</h4>
        <div className="text-slate-400 text-sm">No data available</div>
      </div>
    );
  }

  const formatVal = (v: number) => {
    if (isPercentage) {
      return `${(v * 100).toFixed(1)}%`;
    }
    return v.toLocaleString(undefined, { maximumFractionDigits: 2 });
  };

  const modeText = stats.mode.length > 0 
    ? stats.mode.map(formatVal).join(', ')
    : 'None';

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex justify-between items-center mb-1">
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</h4>
        <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full font-medium">
          n = {stats.count}
        </span>
      </div>
      <div className="flex items-baseline gap-2 mb-3">
        <span className="text-2xl font-bold text-slate-900">
          {formatVal(stats.mean)}
        </span>
        {unit && <span className="text-xs text-slate-500">{unit}</span>}
        <span className="text-xs text-slate-400 font-medium ml-auto">Mean</span>
      </div>

      <div className="grid grid-cols-2 gap-2 pt-3 border-t border-slate-100 text-xs">
        <div>
          <span className="text-slate-500">Median:</span>{' '}
          <span className="font-semibold text-slate-700">{formatVal(stats.median)}</span>
        </div>
        <div>
          <span className="text-slate-500">Std Dev:</span>{' '}
          <span className="font-semibold text-slate-700">{stats.std != null ? formatVal(stats.std) : 'N/A'}</span>
        </div>
        <div className="col-span-2 truncate" title={modeText}>
          <span className="text-slate-500">Mode:</span>{' '}
          <span className="font-semibold text-slate-700">{modeText}</span>
        </div>
      </div>
    </div>
  );
};
