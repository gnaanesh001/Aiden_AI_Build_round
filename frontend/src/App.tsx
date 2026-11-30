import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Upload, Trash2, Database, AlertTriangle, Layers, Calendar, Sparkles, RefreshCw } from 'lucide-react';
import { fetchDatasets, fetchAnalysis, fetchRecommendations, deleteDataset } from './api';
import { KPICard } from './components/KPICard';
import { TrendChart } from './components/TrendChart';
import { AttendanceBarChart } from './components/AttendanceBarChart';
import { SegmentDonutChart } from './components/SegmentDonutChart';
import { RecommendationCard } from './components/RecommendationCard';
import { AIStatusBadge } from './components/AIStatusBadge';
import { UploadModal } from './components/UploadModal';

export function App() {
  const queryClient = useQueryClient();
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>(null);
  const [engineMode, setEngineMode] = useState<'ai' | 'rules'>('ai');
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  // 1. Fetch datasets
  const { data: datasetsData, isLoading: loadingDatasets } = useQuery({
    queryKey: ['datasets'],
    queryFn: fetchDatasets,
  });

  const datasets = datasetsData?.datasets || [];
  const currentDatasetId = selectedDatasetId || (datasets.length > 0 ? datasets[0].id : null);
  const currentDataset = datasets.find((d) => d.id === currentDatasetId);

  // 2. Fetch analysis for current dataset
  const {
    data: analysis,
    isLoading: loadingAnalysis,
    error: analysisError,
  } = useQuery({
    queryKey: ['analysis', currentDatasetId],
    queryFn: () => fetchAnalysis(currentDatasetId!),
    enabled: Boolean(currentDatasetId),
  });

  // 3. Fetch recommendations for current dataset
  const {
    data: recsData,
    isLoading: loadingRecs,
    refetch: refetchRecs,
  } = useQuery({
    queryKey: ['recommendations', currentDatasetId, engineMode],
    queryFn: () => fetchRecommendations(currentDatasetId!, engineMode),
    enabled: Boolean(currentDatasetId),
  });

  const handleDelete = async (id: string) => {
    if (confirm('Are you sure you want to delete this dataset?')) {
      await deleteDataset(id);
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
      if (selectedDatasetId === id) {
        setSelectedDatasetId(null);
      }
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navigation */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-brand-600 to-sky-400 flex items-center justify-center text-white shadow-sm font-bold text-lg">
              C
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900 leading-tight">CommunityConnect</h1>
              <p className="text-[11px] text-slate-500">AI Engagement Intelligence</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Dataset Selector */}
            {datasets.length > 0 && (
              <select
                value={currentDatasetId || ''}
                onChange={(e) => setSelectedDatasetId(e.target.value)}
                className="text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-1.5 font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-500"
              >
                {datasets.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.row_count} rows)
                  </option>
                ))}
              </select>
            )}

            <button
              onClick={() => setIsUploadOpen(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold shadow-sm transition-colors"
            >
              <Upload size={14} />
              Upload CSV
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex-1 w-full">
        {loadingDatasets ? (
          <div className="text-center py-24 text-slate-400 text-sm">Loading workspace...</div>
        ) : datasets.length === 0 ? (
          /* Empty State */
          <div className="text-center py-20 bg-white rounded-2xl border border-dashed border-slate-300 p-8 max-w-xl mx-auto mt-8">
            <Database className="mx-auto text-slate-300 mb-3" size={48} />
            <h3 className="text-base font-bold text-slate-800">No engagement datasets uploaded</h3>
            <p className="text-xs text-slate-500 mt-1 mb-6">
              Upload your community event and interaction CSV to view descriptive statistics and charts.
            </p>
            <button
              onClick={() => setIsUploadOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold rounded-lg shadow-sm"
            >
              <Upload size={15} />
              Upload your first dataset
            </button>
          </div>
        ) : (
          <div>
            {/* Dataset Metadata Bar */}
            {currentDataset && (
              <div className="bg-white rounded-xl border border-slate-200 px-5 py-3 mb-6 flex flex-wrap items-center justify-between gap-4 shadow-sm">
                <div className="flex items-center gap-4 text-xs text-slate-600">
                  <div className="flex items-center gap-1.5 font-semibold text-slate-900 text-sm">
                    <Layers size={16} className="text-brand-600" />
                    {currentDataset.name}
                  </div>
                  <span className="text-slate-300">|</span>
                  <div>{currentDataset.row_count.toLocaleString()} structured rows</div>
                  {currentDataset.rejected_row_count > 0 && (
                    <span className="text-amber-700 bg-amber-50 px-2 py-0.5 rounded-md font-medium border border-amber-200">
                      {currentDataset.rejected_row_count} quarantined
                    </span>
                  )}
                  {analysis?.meta.date_range.min && (
                    <div className="flex items-center gap-1 text-slate-500">
                      <Calendar size={13} />
                      {analysis.meta.date_range.min} to {analysis.meta.date_range.max}
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-3">
                  {analysis?.meta && (
                    <span className="text-[11px] bg-slate-100 text-slate-600 px-2.5 py-1 rounded-md font-mono">
                      Analyzed in {analysis.meta.duration_ms} ms
                    </span>
                  )}
                  <button
                    onClick={() => handleDelete(currentDataset.id)}
                    className="text-slate-400 hover:text-rose-600 p-1.5 rounded-lg hover:bg-rose-50 transition-colors"
                    title="Delete dataset"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>
            )}

            {/* Error banner */}
            {analysisError && (
              <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2 mb-6">
                <AlertTriangle size={16} className="shrink-0" />
                <span>{(analysisError as any).message || 'Failed to compute dataset analysis.'}</span>
              </div>
            )}

            {loadingAnalysis ? (
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 animate-pulse">
                {[1, 2, 3, 4].map((i) => (
                  <div key={i} className="h-28 bg-slate-200 rounded-xl" />
                ))}
              </div>
            ) : analysis ? (
              <div className="space-y-6">
                {/* 1. KPI Cards [MUST 2 & MUST 4] */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  <KPICard
                    title="Attendance Rate"
                    stats={analysis.statistics.attendance_rate}
                    isPercentage
                  />
                  <KPICard
                    title="Interactions / Member"
                    stats={analysis.statistics.interactions_per_member}
                    unit="actions"
                  />
                  <KPICard
                    title="Events Attended / Member"
                    stats={analysis.statistics.events_attended_per_member}
                    unit="events"
                  />
                  <KPICard
                    title="Interaction Count / Record"
                    stats={analysis.statistics.interaction_count}
                    unit="per row"
                  />
                </div>

                {/* 2. Visualizations Grid [MUST 4] */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                  <div className="lg:col-span-2">
                    <TrendChart
                      data={analysis.time_series.weekly}
                      trend={analysis.time_series.trend}
                    />
                  </div>
                  <div>
                    <SegmentDonutChart segments={analysis.segments} />
                  </div>
                </div>

                {/* 3. Event Type Breakdown */}
                {analysis.breakdowns.by_event_type && analysis.breakdowns.by_event_type.length > 0 && (
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <AttendanceBarChart data={analysis.breakdowns.by_event_type} />

                    {/* Weekday Breakdown Table */}
                    {analysis.breakdowns.by_weekday && (
                      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                        <div className="mb-4">
                          <h3 className="font-semibold text-slate-900 text-base">Engagement by Weekday</h3>
                          <p className="text-xs text-slate-500">Distribution of interactions and attendance across days</p>
                        </div>
                        <div className="overflow-x-auto">
                          <table className="w-full text-left text-xs">
                            <thead>
                              <tr className="border-b border-slate-100 text-slate-400 font-semibold uppercase tracking-wider">
                                <th className="pb-2">Day</th>
                                <th className="pb-2 text-right">Records</th>
                                <th className="pb-2 text-right">Attendance</th>
                                <th className="pb-2 text-right">Interactions</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100 text-slate-700">
                              {analysis.breakdowns.by_weekday.map((w) => (
                                <tr key={w.key} className="hover:bg-slate-50">
                                  <td className="py-2.5 font-medium">{w.key}</td>
                                  <td className="py-2.5 text-right">{w.records}</td>
                                  <td className="py-2.5 text-right">
                                    {w.attendance_rate != null ? `${(w.attendance_rate * 100).toFixed(0)}%` : '—'}
                                  </td>
                                  <td className="py-2.5 text-right font-semibold">{w.total_interactions}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* 4. Recommendations Section [SHOULD 3] */}
                <div className="pt-6 border-t border-slate-200">
                  <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
                    <div>
                      <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                        <Sparkles size={18} className="text-brand-600" />
                        Community Recommendations
                      </h2>
                      <p className="text-xs text-slate-500">
                        Targeted community optimization strategies derived from engagement statistics
                      </p>
                    </div>

                    <div className="flex items-center gap-3">
                      {recsData?.ai && <AIStatusBadge ai={recsData.ai} />}

                      {/* Engine Mode Toggle */}
                      <div className="bg-slate-100 p-0.5 rounded-lg border border-slate-200 flex text-xs font-semibold">
                        <button
                          onClick={() => setEngineMode('ai')}
                          className={`px-3 py-1 rounded-md transition-colors ${
                            engineMode === 'ai' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-900'
                          }`}
                        >
                          Gemini AI
                        </button>
                        <button
                          onClick={() => setEngineMode('rules')}
                          className={`px-3 py-1 rounded-md transition-colors ${
                            engineMode === 'rules' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-900'
                          }`}
                        >
                          Rules Only
                        </button>
                      </div>

                      <button
                        onClick={async () => {
                          if (currentDatasetId) {
                            await fetchRecommendations(currentDatasetId, engineMode, true);
                            refetchRecs();
                          }
                        }}
                        className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100 transition-colors"
                        title="Regenerate recommendations (bypasses cache)"
                      >
                        <RefreshCw size={14} className={loadingRecs ? 'animate-spin' : ''} />
                      </button>
                    </div>
                  </div>

                  {recsData?.executive_summary && (
                    <div className="bg-brand-50 border border-brand-100 rounded-xl p-4 mb-6 text-xs text-brand-900 leading-relaxed font-medium">
                      <span className="font-bold text-brand-700">Executive Summary: </span>
                      {recsData.executive_summary}
                    </div>
                  )}

                  {loadingRecs ? (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 animate-pulse">
                      {[1, 2, 3].map((i) => (
                        <div key={i} className="h-44 bg-slate-200 rounded-xl" />
                      ))}
                    </div>
                  ) : recsData?.recommendations ? (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                      {recsData.recommendations.map((item) => (
                        <RecommendationCard key={item.id} item={item} />
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
            ) : null}
          </div>
        )}
      </main>

      {/* Upload Modal */}
      <UploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onSuccess={(id) => {
          queryClient.invalidateQueries({ queryKey: ['datasets'] });
          setSelectedDatasetId(id);
        }}
      />
    </div>
  );
}
export default App;
