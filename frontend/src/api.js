const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/+$/, '');

export async function fetchHealth() {
  const res = await fetch(`${API_BASE_URL}/health`);
  return res.json();
}

export async function fetchArchetypes() {
  const res = await fetch(`${API_BASE_URL}/archetypes`);
  return res.json();
}

export async function fetchKnowledgeGraph() {
  const res = await fetch(`${API_BASE_URL}/knowledge-graph`);
  return res.json();
}

export async function fetchSkills(q = '', category = '') {
  let url = `${API_BASE_URL}/skills?`;
  if (q) url += `q=${encodeURIComponent(q)}&`;
  if (category && category !== 'All') url += `category=${encodeURIComponent(category)}`;
  const res = await fetch(url);
  return res.json();
}

export async function fetchLearningResources({ query = '', skillId = '', type = '', limit = 50 } = {}) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (query.trim()) params.set('q', query.trim());
  if (skillId) params.set('skill_id', skillId);
  if (type) params.set('resource_type', type);
  const res = await fetch(`${API_BASE_URL}/learning-resources?${params}`);
  const data = await res.json();
  if (!res.ok) {
    const error = new Error(data.detail || 'Failed to load learning resources');
    error.status = res.status;
    throw error;
  }
  return data;
}

export async function createCustomSkill(skillData) {
  const res = await fetch(`${API_BASE_URL}/skills`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(skillData)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to create skill');
  return data;
}

export async function fetchRoles() {
  const res = await fetch(`${API_BASE_URL}/roles`);
  return res.json();
}

export async function createCustomRole(roleData) {
  const res = await fetch(`${API_BASE_URL}/roles`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(roleData)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to create role');
  return data;
}

export async function fetchJobPostings(limit = 20) {
  const res = await fetch(`${API_BASE_URL}/analytics/job-postings?limit=${limit}`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to load job postings');
  return data;
}

export async function fetchJobSearch(filters = {}) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== '' && value !== null && value !== undefined) params.set(key, String(value));
  }
  const res = await fetch(`${API_BASE_URL}/jobs/search?${params.toString()}`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to search connected job sources');
  return data;
}

export async function fetchGitHubPortfolio(username) {
  const params = new URLSearchParams({ username });
  const res = await fetch(`${API_BASE_URL}/portfolio/github?${params}`);
  const data = await res.json();
  if (!res.ok) {
    const error = new Error(data.detail || 'Failed to load public GitHub repositories');
    error.status = res.status;
    throw error;
  }
  return data;
}

export async function searchIndianLocations(query) {
  const params = new URLSearchParams({ q: query });
  const res = await fetch(`${API_BASE_URL}/locations/search?${params}`);
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || 'Failed to search Indian locations');
  }
  return data;
}

export async function fetchJobApplications() {
  const res = await fetch(`${API_BASE_URL}/auth/job-applications`, {
    credentials: 'include'
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to load your job tracker');
  return data;
}

export async function fetchAccountDataExport() {
  const res = await fetch(`${API_BASE_URL}/auth/data-export`, {
    credentials: 'include',
    cache: 'no-store'
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to export your account data');
  return data;
}

export async function deleteAccount(csrfToken) {
  const res = await fetch(`${API_BASE_URL}/auth/account`, {
    method: 'DELETE',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify({ confirmation: 'DELETE' })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to delete your account');
  return data;
}

export async function createJobApplication(csrfToken, application) {
  const res = await fetch(`${API_BASE_URL}/auth/job-applications`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify(application)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to add job to your tracker');
  return data;
}

export async function updateJobApplication(csrfToken, applicationId, updates) {
  const res = await fetch(`${API_BASE_URL}/auth/job-applications/${encodeURIComponent(applicationId)}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify(updates)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to update tracked job');
  return data;
}

export async function deleteJobApplication(csrfToken, applicationId) {
  const res = await fetch(`${API_BASE_URL}/auth/job-applications/${encodeURIComponent(applicationId)}`, {
    method: 'DELETE',
    credentials: 'include',
    headers: { 'X-CSRF-Token': csrfToken }
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to remove tracked job');
  return data;
}

export async function fetchProfileOverview(profile) {
  const res = await fetch(`${API_BASE_URL}/twin/profile-overview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(profile)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to load profile coverage.');
  return data;
}

export async function optimizePath(
  profile,
  targetRole,
  timelineMonths,
  dailyHours,
  completedMilestoneIds = []
) {
  const res = await fetch(`${API_BASE_URL}/twin/optimize-path`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      profile,
      target_role: targetRole,
      timeline_months: timelineMonths,
      daily_hours: dailyHours,
      completed_milestone_ids: completedMilestoneIds
    })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Could not build the learning plan.');
  return data;
}

export async function parseResumeText(text) {
  const res = await fetch(`${API_BASE_URL}/twin/parse-resume-text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text })
  });
  return res.json();
}

export async function fetchAIStatus() {
  const res = await fetch(`${API_BASE_URL}/ai/status`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to check AI provider configuration');
  return data;
}

export async function extractResumeSkillsWithAI(text, consentToExternalProcessing, csrfToken) {
  const res = await fetch(`${API_BASE_URL}/twin/ai/extract-resume-skills`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify({
      text,
      consent_to_external_processing: consentToExternalProcessing
    })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'AI resume extraction failed');
  return data;
}

export async function uploadResumePdf(file) {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE_URL}/twin/upload-resume-pdf`, {
    method: 'POST',
    body: formData
  });
  return res.json();
}

export async function signupUser(email, name, password) {
  const res = await fetch(`${API_BASE_URL}/auth/signup`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, name, password })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Signup failed');
  return data;
}

export async function loginUser(email, password) {
  const res = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Login failed');
  return data;
}

export async function fetchOAuthConfig() {
  const res = await fetch(`${API_BASE_URL}/auth/oauth-config`);
  return res.json();
}

export function getGoogleOAuthUrl() {
  return `${API_BASE_URL}/auth/google`;
}

export function getGitHubOAuthUrl() {
  return `${API_BASE_URL}/auth/github`;
}

export async function fetchMe() {
  const res = await fetch(`${API_BASE_URL}/auth/me`, {
    credentials: 'include'
  });
  const data = await res.json();
  if (!res.ok) {
    const error = new Error(data.detail || 'Failed to fetch user');
    error.status = res.status;
    throw error;
  }
  return data;
}

export async function saveUserTwinState(csrfToken, twinState) {
  const res = await fetch(`${API_BASE_URL}/auth/save-twin`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify({ twin_state: twinState })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to save twin');
  return data;
}

export async function fetchProgressEvents() {
  const res = await fetch(`${API_BASE_URL}/auth/progress-events`, {
    credentials: 'include'
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to load saved progress');
  return data;
}

export async function recordProgressEvent(csrfToken, event) {
  const res = await fetch(`${API_BASE_URL}/auth/progress-events`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify(event)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to save progress');
  return data;
}

export async function deleteProgressEvent(csrfToken, eventId) {
  const res = await fetch(`${API_BASE_URL}/auth/progress-events/${encodeURIComponent(eventId)}`, {
    method: 'DELETE',
    credentials: 'include',
    headers: { 'X-CSRF-Token': csrfToken }
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to delete progress event');
  return data;
}

export async function deleteAllProgressEvents(csrfToken) {
  const res = await fetch(`${API_BASE_URL}/auth/progress-events`, {
    method: 'DELETE',
    credentials: 'include',
    headers: { 'X-CSRF-Token': csrfToken }
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to delete progress history');
  return data;
}

export async function logoutUser(csrfToken) {
  const res = await fetch(`${API_BASE_URL}/auth/logout`, {
    method: 'POST',
    credentials: 'include',
    headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {}
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Failed to sign out');
  return data;
}

