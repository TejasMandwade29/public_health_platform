import { apiClient } from './client';

let cachedGeoJSON = null;

export function getGeoJSON(year) {
  if (cachedGeoJSON) return Promise.resolve(cachedGeoJSON);
  const query = year ? `?year=${year}` : '';
  return apiClient(`/geojson${query}`).then(data => {
    cachedGeoJSON = data;
    return data;
  });
}
