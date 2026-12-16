// Base URL for API calls. Empty string uses Vite's dev proxy (/api -> http://127.0.0.1:8000).
const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

// Shared Fetch API helper that sends JSON and turns HTTP errors into readable Error messages.
async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const message =
      (data && (data.detail || data.message)) ||
      `Request failed with status ${response.status}`;
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message));
  }

  return data;
}

export function fetchHealth() {
  return request('/api/health');
}

export function fetchDashboard(projectName) {
  const query = projectName ? `?project_name=${encodeURIComponent(projectName)}` : '';
  return request(`/api/dashboard${query}`);
}

export function submitCodeReview(payload) {
  return request('/api/reviews', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function fetchReviewHistory(projectName) {
  const query = projectName ? `?project_name=${encodeURIComponent(projectName)}` : '';
  return request(`/api/reviews${query}`);
}

export function fetchReviewDetail(reviewId) {
  return request(`/api/reviews/${reviewId}`);
}

export function submitIssueFeedback(reviewId, payload) {
  return request(`/api/reviews/${reviewId}/feedback`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function fetchStandards(projectName) {
  const query = `?project_name=${encodeURIComponent(projectName || 'default')}`;
  return request(`/api/standards${query}`);
}

export function createStandard(payload) {
  return request('/api/standards', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function updateStandard(standardId, payload) {
  return request(`/api/standards/${standardId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export function fetchMemories({ projectName, searchQuery, memoryType, includeReflection = true }) {
  const params = new URLSearchParams();
  params.set('project_name', projectName || 'default');
  if (searchQuery) {
    params.set('search_query', searchQuery);
  }
  if (memoryType) {
    params.set('memory_type', memoryType);
  }
  params.set('include_reflection', includeReflection ? 'true' : 'false');
  return request(`/api/memories?${params.toString()}`);
}

export function searchMemoriesSemantic(payload) {
  return request('/api/memories/search', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
