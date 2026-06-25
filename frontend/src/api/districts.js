import { apiClient } from './client';

export function getDistrictProfile(id, year) {
  const query = year ? `?year=${year}` : '';
  const isNumber = /^\d+$/.test(id);
  
  if (isNumber) {
    return apiClient(`/districts/${id}${query}`);
  } else {
    // If id is not a number (e.g. name or alias), fetch by name endpoint
    return apiClient(`/districts/name/${id}${query}`);
  }
}
