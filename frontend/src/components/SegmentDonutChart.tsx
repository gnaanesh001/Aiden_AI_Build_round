import React from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';
import { SegmentBlock } from '../types';

interface SegmentDonutChartProps {
  segments: SegmentBlock;
}

const COLORS: Record<string, string> = {
  Champions: '#10b981',   // Emerald
  Regulars: '#0ea5e9',     // Sky
  'At-Risk': '#f59e0b',    // Amber
  Dormant: '#ef4444',      // Red
  'One-and-Done': '#94a3b8', // Slate
};

export const SegmentDonutChart: React.FC<SegmentDonutChartProps> = ({ segments }) => {
  const chartData = Object.entries(segments.counts).map(([name, count]) => ({
    name,
    value: count,
    percentage: ((segments.percentages[name] || 0) * 100).toFixed(1),
  }));

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="font-semibold text-slate-900 text-base">Member Segments (RFM)</h3>
          <p className="text-xs text-slate-500">{segments.total_members} total community members</p>
        </div>
        <div className="text-right">
          <span className="text-xs text-slate-400 font-medium">Gini Coeff</span>
          <p className="text-sm font-bold text-slate-800">{segments.concentration.gini}</p>
        </div>
      </div>

      <div className="h-64 w-full flex items-center justify-center">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={chartData}
              innerRadius={55}
              outerRadius={80}
              paddingAngle={3}
              dataKey="value"
            >
              {chartData.map((entry) => (
                <Cell key={entry.name} fill={COLORS[entry.name] || '#cbd5e1'} />
              ))}
            </Pie>
            <Tooltip
              formatter={(val, name, item) => [
                `${val} (${item.payload.percentage}%)`,
                name,
              ]}
              contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#fff', fontSize: '12px' }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="flex flex-wrap justify-center gap-3 mt-2 text-xs">
        {chartData.map((entry) => (
          <div key={entry.name} className="flex items-center gap-1.5">
            <span
              className="w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: COLORS[entry.name] || '#cbd5e1' }}
            />
            <span className="text-slate-600">{entry.name} ({entry.percentage}%)</span>
          </div>
        ))}
      </div>
    </div>
  );
};
