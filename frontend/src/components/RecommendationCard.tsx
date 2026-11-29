import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Target } from 'lucide-react';
import { RecommendationItem } from '../types';

interface RecommendationCardProps {
  item: RecommendationItem;
}

export const RecommendationCard: React.FC<RecommendationCardProps> = ({ item }) => {
  const [expanded, setExpanded] = useState(false);

  const priorityStyles = {
    high: 'bg-rose-50 text-rose-700 border-rose-200',
    medium: 'bg-amber-50 text-amber-700 border-amber-200',
    low: 'bg-blue-50 text-blue-700 border-blue-200',
  };

  const sourceLabels = {
    rule: 'Rule-based',
    baseline: 'Baseline Strategy',
    llm: 'Gemini AI',
    llm_repaired: 'Gemini AI (Repaired)',
    rule_fallback: 'Rule Fallback',
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center gap-2">
          <span className={`px-2.5 py-0.5 rounded-md text-[11px] font-bold uppercase tracking-wider border ${priorityStyles[item.priority]}`}>
            {item.priority} Priority
          </span>
          <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md font-medium">
            {item.category}
          </span>
          <span className="text-[11px] text-slate-400 font-medium">
            {sourceLabels[item.source] || item.source}
          </span>
        </div>

        <div className="flex items-center gap-1.5 text-xs">
          <span className="text-slate-400 font-medium">Confidence:</span>
          <span className="font-bold text-slate-800">{(item.confidence * 100).toFixed(0)}%</span>
        </div>
      </div>

      <h3 className="text-base font-bold text-slate-900 mb-2 leading-snug">
        {item.title}
      </h3>

      <p className="text-xs text-slate-600 leading-relaxed mb-3">
        {item.rationale}
      </p>

      {/* Evidence Chips */}
      {item.evidence && item.evidence.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 mb-3">
          <span className="text-[11px] text-slate-400 font-medium">Evidence:</span>
          {item.evidence.map((ev, i) => (
            <span
              key={i}
              className="text-[11px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-mono font-medium border border-slate-200"
            >
              {ev.signal_id}: {String(ev.value_as_cited)}
            </span>
          ))}
        </div>
      )}

      {/* Action Steps Toggle */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between pt-2.5 border-t border-slate-100 text-xs font-semibold text-brand-600 hover:text-brand-700 transition-colors"
      >
        <span className="flex items-center gap-1">
          <Target size={14} />
          {item.action_steps.length} Concrete Action Steps
        </span>
        {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>

      {expanded && (
        <div className="mt-3 pt-2 text-xs space-y-2 bg-slate-50 p-3 rounded-lg border border-slate-100">
          <ol className="list-decimal list-inside space-y-1.5 text-slate-700">
            {item.action_steps.map((step, idx) => (
              <li key={idx} className="leading-relaxed">
                <span className="font-normal">{step}</span>
              </li>
            ))}
          </ol>

          <div className="pt-2 border-t border-slate-200/60 mt-2 grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px]">
            <div>
              <span className="font-semibold text-slate-700">Expected Impact:</span>{' '}
              <span className="text-slate-600">{item.expected_impact}</span>
            </div>
            <div>
              <span className="font-semibold text-slate-700">Success Metric:</span>{' '}
              <span className="text-slate-600">{item.success_metric}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
