const BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Cannot reach the server. It may be starting up; please try again.');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const detail = data.detail;
    if (Array.isArray(detail)) {
      throw new Error(detail.map((item) => `${item.loc?.at(-1) || 'Field'}: ${item.msg}`).join(' · '));
    }
    throw new Error(typeof detail === 'string' ? detail : 'Something went wrong. Please try again.');
  }
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  options: ({ signal } = {}) => request('/api/options', { signal }),
  patients: (filters = {}, { signal } = {}) => {
    const entries =
      filters instanceof URLSearchParams
        ? [...filters.entries()]
        : Object.entries(filters).filter(([, value]) => value !== '' && value !== null && value !== undefined);
    const params = new URLSearchParams(entries);
    return request(`/api/patients${params.size ? `?${params}` : ''}`, { signal });
  },
  create: (data) => request('/api/patients', { method: 'POST', body: JSON.stringify(data) }),
  update: (id, data) => request(`/api/patients/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  discharge: (id) => request(`/api/patients/${id}/discharge`, { method: 'PATCH' }),
  remove: (id) => request(`/api/patients/${id}`, { method: 'DELETE' }),
  analytics: ({ signal } = {}) => request('/api/analytics', { signal }),
  patientActivities: (id, { signal } = {}) => request(`/api/patients/${id}/activities`, { signal }),
  activities: (limit = 50, { signal } = {}) => request(`/api/activities?limit=${limit}`, { signal }),
};
