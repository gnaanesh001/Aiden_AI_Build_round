import { AnalysisResponse, DatasetSummary, DatasetUploadResponse } from '../types';

export async function fetchDatasets(): Promise<{ datasets: DatasetSummary[]; total: number }> {
  const res = await fetch('/api/datasets');
  if (!res.ok) throw new Error('Failed to fetch datasets');
  return res.json();
}

export async function uploadDataset(file: File, name?: string): Promise<DatasetUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  if (name) formData.append('name', name);

  const res = await fetch('/api/datasets', {
    method: 'POST',
    body: formData,
  });

  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error?.message || 'Upload failed');
  }
  return data;
}

export async function deleteDataset(id: string): Promise<void> {
  const res = await fetch(`/api/datasets/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete dataset');
}

export async function fetchAnalysis(datasetId: string): Promise<AnalysisResponse> {
  const res = await fetch(`/api/datasets/${datasetId}/analysis`);
  if (!res.ok) {
    const data = await res.json();
    throw new Error(data.error?.message || 'Failed to fetch analysis');
  }
  return res.json();
}
import { RecommendationsResponse } from '../types';

export async function fetchRecommendations(
  datasetId: string,
  engine: 'ai' | 'rules' = 'rules',
  refresh: boolean = false
): Promise<RecommendationsResponse> {
  const refreshQuery = refresh ? '&refresh=true' : '';
  const res = await fetch(`/api/datasets/${datasetId}/recommendations?engine=${engine}${refreshQuery}`);
  if (!res.ok) {
    const data = await res.json();
    throw new Error(data.error?.message || 'Failed to fetch recommendations');
  }
  return res.json();
}
