import { apiClient } from './client';

let cachedScores = null;
let cachedOutliers = null;

export function getScores(year) {
  if (cachedScores) return Promise.resolve(cachedScores);
  const query = year ? `?year=${year}` : '';
  return apiClient(`/scores${query}`).then(data => {
    cachedScores = data;
    return data;
  });
}

export function getOutliers(year) {
  if (cachedOutliers) return Promise.resolve(cachedOutliers);
  const query = year ? `?year=${year}` : '';
  return apiClient(`/outliers${query}`).then(data => {
    cachedOutliers = data;
    return data;
  });
}
