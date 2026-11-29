import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { WeeklyDataPoint, TrendInfo } from '../types';

interface TrendChartProps {
  data: WeeklyDataPoint[];
  trend: TrendInfo;
}

export const TrendChart: React.FC<TrendChartProps> = ({ data, trend }) => {
  const badgeColors: Record<string, string> = {
    growing: 'bg-emerald-100 text-emerald-800 border-emerald-300',
    declining: 'bg-rose-100 text-rose-800 border-rose-300',
    stable: 'bg-blue-100 text-blue-800 border-blue-300',
    insufficient_data: 'bg-slate-100 text-slate-700 border-slate-300',
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div>
          <h3 className="font-semibold text-slate-900 text-base">Weekly Engagement Trend</h3>
          <p className="text-xs text-slate-500">Weekly interactions over time</p>
        </div>
        <div className={`px-2.5 py-1 rounded-md text-xs font-semibold border ${badgeColors[trend.direction]}`}>
          Trend: {trend.direction.toUpperCase()} ({trend.slope > 0 ? `+${trend.slope}` : trend.slope}/wk)
        </div>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="interactionGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.4} />
                <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
            <XAxis dataKey="week_start" stroke="#94a3b8" fontSize={11} tickLine={false} />
            <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#fff', fontSize: '12px' }}
            />
            <Area
              type="monotone"
              dataKey="total_interactions"
              name="Interactions"
              stroke="#0284c7"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#interactionGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
