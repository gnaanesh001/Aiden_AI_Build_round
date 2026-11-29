import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { BreakdownItem } from '../types';

interface AttendanceBarChartProps {
  data: BreakdownItem[];
}

export const AttendanceBarChart: React.FC<AttendanceBarChartProps> = ({ data }) => {
  const chartData = data.map((d) => ({
    name: d.key,
    attendanceRate: d.attendance_rate != null ? Number((d.attendance_rate * 100).toFixed(1)) : 0,
    records: d.records,
  }));

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="mb-4">
        <h3 className="font-semibold text-slate-900 text-base">Attendance Rate by Event Type</h3>
        <p className="text-xs text-slate-500">Percentage of registered attendees who attended</p>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
            <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
            <YAxis stroke="#94a3b8" fontSize={11} unit="%" domain={[0, 100]} tickLine={false} />
            <Tooltip
              formatter={(val) => [`${val}%`, 'Attendance Rate']}
              contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#fff', fontSize: '12px' }}
            />
            <Bar dataKey="attendanceRate" fill="#38bdf8" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
