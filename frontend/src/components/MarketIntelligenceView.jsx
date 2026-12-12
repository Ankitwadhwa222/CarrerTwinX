import React, { useEffect, useState } from 'react';
import { ArrowUpRight, Briefcase, Download, ExternalLink, Plus, Save, Trash2 } from 'lucide-react';
import JobsDiscoverySection from './JobsDiscoverySection';
import {
  APPLICATION_STATUSES,
  FOLLOW_UP_AFTER_DAYS,
  getApplicationInsights
} from '../utils/applicationInsights';
import {
  createJobApplication,
  deleteAccount,
  deleteJobApplication,
  fetchAccountDataExport,
  fetchJobApplications,
  fetchRoles,
  updateJobApplication
} from '../api';

const APPLICATION_STATUS_COLORS = {
  saved: '#94a3b8',
  applied: '#818cf8',
  interviewing: '#f59e0b',
  offer: '#10b981',
  rejected: '#f87171',
  withdrawn: '#64748b'
};

function ApplicationInsights({ applications }) {
  const insights = getApplicationInsights(applications);
  if (!insights.total) {
    return (
      <div className="application-insights-empty">
        <strong>Your pipeline insights will appear here.</strong>
        <span>Add or save applications to see your personal stage counts and follow-up suggestions.</span>
      </div>
    );
  }

  const metrics = [
    { label: 'Tracked jobs', value: insights.total },
    { label: 'In progress', value: insights.inProgressCount },
    {
      label: 'Response rate',
      value: insights.responseRate === null ? '—' : `${insights.responseRate}%`,
      note: `${insights.responseCount} responses / ${insights.submittedCount} submitted`
    },
    { label: 'Interviews', value: insights.interviewCount },
    { label: 'Offers', value: insights.offerCount }
  ];

  return (
    <section className="application-insights" aria-label="Application pipeline insights">
      <div>
        <h4>Application insights</h4>
        <p>Calculated from your tracker statuses; these are personal activity metrics, not market benchmarks.</p>
      </div>
      <div className="application-insights-metrics">
        {metrics.map((metric) => (
          <div className="application-insight-card" key={metric.label}>
            <span>{metric.label}</span>
            <strong>{metric.value}</strong>
            {metric.note && <small>{metric.note}</small>}
          </div>
        ))}
      </div>
      <div className="application-insights-details">
        <div className="application-stage-breakdown">
          <h5>Status breakdown</h5>
          {APPLICATION_STATUSES.map((status) => {
            const count = insights.statusCounts[status.value];
            const percentage = Math.round((count / insights.total) * 100);
            return (
              <div className="application-stage-row" key={status.value}>
                <span>{status.label}</span>
                <div
                  className="application-stage-track"
                  role="progressbar"
                  aria-label={`${status.label}: ${count}`}
                  aria-valuemin="0"
                  aria-valuemax={insights.total}
                  aria-valuenow={count}
                >
                  <span
                    style={{
                      width: `${percentage}%`,
                      background: APPLICATION_STATUS_COLORS[status.value]
                    }}
                  />
                </div>
                <strong>{count}</strong>
              </div>
            );
          })}
        </div>
        <div className="application-follow-ups">
          <h5>Follow-up suggestions</h5>
          <p>Applications still marked Applied after {FOLLOW_UP_AFTER_DAYS} days.</p>
          {insights.followUps.length === 0 ? (
            <span className="application-follow-up-empty">No follow-ups due right now.</span>
          ) : (
            <ul>
              {insights.followUps.slice(0, 5).map((application) => (
                <li key={application.id}>
                  <strong>{application.title}</strong>
                  <span>{application.company_name} · Applied {application.daysWaiting} days ago</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}

export default function MarketIntelligenceView({
  onSelectRoleForRoadmap,
  onAccountDeleted,
  user,
  csrfToken,
  onOpenAuthModal
}) {
  const [roles, setRoles] = useState(null);
  const [rolesError, setRolesError] = useState('');
  const [applications, setApplications] = useState([]);
  const [applicationsLoading, setApplicationsLoading] = useState(false);
  const [applicationsError, setApplicationsError] = useState('');
  const [applicationMessage, setApplicationMessage] = useState('');
  const [exportingData, setExportingData] = useState(false);
  const [exportError, setExportError] = useState('');
  const [exportMessage, setExportMessage] = useState('');
  const [accountConfirmation, setAccountConfirmation] = useState('');
  const [deletingAccount, setDeletingAccount] = useState(false);
  const [deleteAccountError, setDeleteAccountError] = useState('');
  const [savingApplication, setSavingApplication] = useState(false);
  const [newApplication, setNewApplication] = useState({
    title: '',
    company_name: '',
    location: '',
    source_url: ''
  });

  useEffect(() => {
    let active = true;
    fetchRoles()
      .then((result) => {
        if (active && result.status === 'success') setRoles(result.roles || []);
        else if (active) setRolesError('Role requirements are unavailable.');
      })
      .catch((error) => {
        if (active) setRolesError(error.message || 'Could not load role requirements.');
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
      let active = true;
      if (!user) {
        setApplications([]);
        setApplicationsLoading(false);
        setApplicationsError('');
        return () => { active = false; };
      }

      setApplications([]);
      setApplicationsLoading(true);
      setApplicationsError('');
      fetchJobApplications()
        .then((result) => {
          if (active) setApplications(result.applications || []);
        })
        .catch((error) => {
          if (active) setApplicationsError(error.message || 'Could not load your tracker.');
        })
        .finally(() => {
          if (active) setApplicationsLoading(false);
        });
      return () => { active = false; };
  }, [user?.id]);

  const trackJob = async (application) => {
      if (!user) {
        onOpenAuthModal();
        return false;
      }
      setSavingApplication(true);
      setApplicationsError('');
      setApplicationMessage('');
      try {
        const result = await createJobApplication(csrfToken, application);
        setApplications((current) => [
          result.application,
          ...current.filter((item) => item.id !== result.application.id)
        ]);
        setApplicationMessage('Job added to your application tracker.');
        return true;
      } catch (error) {
        setApplicationsError(error.message || 'Could not add job to your tracker.');
        return false;
      } finally {
        setSavingApplication(false);
      }
  };

  const handleCreateManualApplication = async (event) => {
      event.preventDefault();
      const created = await trackJob({
        ...newApplication,
        source_provider: 'manual',
        status: 'saved'
      });
      if (created) {
        setNewApplication({ title: '', company_name: '', location: '', source_url: '' });
      }
  };

  const handleUpdateApplication = async (applicationId, updates) => {
      setApplicationsError('');
      setApplicationMessage('');
      try {
        const result = await updateJobApplication(csrfToken, applicationId, updates);
        setApplications((current) => current.map((item) =>
          item.id === applicationId ? result.application : item
        ));
        setApplicationMessage('Tracker updated.');
      } catch (error) {
        setApplicationsError(error.message || 'Could not update tracked job.');
      }
  };

  const handleDeleteApplication = async (applicationId) => {
      setApplicationsError('');
      setApplicationMessage('');
      try {
        await deleteJobApplication(csrfToken, applicationId);
        setApplications((current) => current.filter((item) => item.id !== applicationId));
        setApplicationMessage('Job removed from your tracker.');
      } catch (error) {
        setApplicationsError(error.message || 'Could not remove tracked job.');
      }
  };

  const handleExportAccountData = async () => {
    setExportingData(true);
    setExportError('');
    setExportMessage('');
    let downloadUrl;
    try {
      const data = await fetchAccountDataExport();
      const blob = new Blob([JSON.stringify(data, null, 2)], {
        type: 'application/json'
      });
      downloadUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = `careertwinx-data-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setExportMessage('Your data export is ready. Keep the downloaded file private.');
    } catch (error) {
      setExportError(error.message || 'Could not export your account data.');
    } finally {
      if (downloadUrl) window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 0);
      setExportingData(false);
    }
  };

  const handleDeleteAccount = async (event) => {
    event.preventDefault();
    if (accountConfirmation !== 'DELETE' || !csrfToken) return;

    setDeletingAccount(true);
    setDeleteAccountError('');
    try {
      await deleteAccount(csrfToken);
      setAccountConfirmation('');
      onAccountDeleted();
    } catch (error) {
      setDeleteAccountError(error.message || 'Could not delete your account.');
    } finally {
      setDeletingAccount(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <header className="glass-card" style={{ padding: '24px' }}>
        <h2 style={{ color: '#ffffff', fontSize: '20px', fontWeight: 800, margin: 0 }}>
          Jobs and role requirements
        </h2>
        <p style={{ color: '#94a3b8', fontSize: '13px', lineHeight: 1.5, margin: '8px 0 0' }}>
          Job listings are attributed to their source. Role skill lists are curated planning templates; this page
          does not estimate salaries, hiring demand, or placement chances.
        </p>
      </header>

      <JobsDiscoverySection
        applications={applications}
        applicationsLoading={applicationsLoading}
        onTrackJob={trackJob}
        savingApplication={savingApplication}
        user={user}
        roleOptions={roles || []}
      />

      <section className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', flexWrap: 'wrap' }}>
          <div>
            <h3 style={{ color: '#ffffff', fontSize: '17px', fontWeight: 800, margin: 0 }}>
              Application tracker
            </h3>
            <p style={{ color: '#94a3b8', fontSize: '12px', margin: '5px 0 0' }}>
              Keep your job-search pipeline private to your account. Save a listing above to fill its details
              automatically; statuses and notes are self-managed.
            </p>
          </div>
          {user ? (
            <button type="button" onClick={handleExportAccountData} disabled={exportingData} style={{
              border: '1px solid rgba(99, 102, 241, 0.35)',
              borderRadius: '8px',
              background: 'rgba(99, 102, 241, 0.12)',
              color: '#6366f1',
              padding: '8px 12px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              fontWeight: 700,
              cursor: exportingData ? 'wait' : 'pointer',
              opacity: exportingData ? 0.7 : 1
            }}>
              <Download size={14} />
              {exportingData ? 'Preparing export…' : 'Download my data'}
            </button>
          ) : (
            <button type="button" onClick={onOpenAuthModal} style={{
              border: '1px solid rgba(99, 102, 241, 0.35)',
              borderRadius: '8px',
              background: 'rgba(99, 102, 241, 0.12)',
              color: '#6366f1',
              padding: '8px 12px',
              fontWeight: 700,
              cursor: 'pointer'
            }}>
              Sign in to use tracker
            </button>
          )}
        </div>

        {applicationsError && (
          <p role="alert" style={{ color: '#f87171', fontSize: '13px', marginTop: '14px' }}>
            {applicationsError}
          </p>
        )}
        {applicationMessage && (
          <p role="status" style={{ color: '#059669', fontSize: '13px', marginTop: '14px' }}>
            {applicationMessage}
          </p>
        )}
        {exportError && (
          <p role="alert" style={{ color: '#f87171', fontSize: '13px', marginTop: '14px' }}>
            {exportError}
          </p>
        )}
        {exportMessage && (
          <p role="status" style={{ color: '#059669', fontSize: '13px', marginTop: '14px' }}>
            {exportMessage}
          </p>
        )}
        {deleteAccountError && (
          <p role="alert" style={{ color: '#f87171', fontSize: '13px', marginTop: '14px' }}>
            {deleteAccountError}
          </p>
        )}

        {user && (
          <>
            <p style={{ color: 'var(--text-muted)', fontSize: '11px', margin: '12px 0 0' }}>
              The JSON export includes profile revisions, progress evidence, job applications, and private notes.
              Keep the downloaded file secure.
            </p>
            <details style={{ marginTop: '16px' }}>
              <summary style={{ color: '#f87171', cursor: 'pointer', fontSize: '12px', fontWeight: 700 }}>
                Delete my account
              </summary>
              <form onSubmit={handleDeleteAccount} style={{
                display: 'grid',
                gap: '10px',
                maxWidth: '520px',
                marginTop: '12px',
                padding: '14px',
                border: '1px solid rgba(248, 113, 113, 0.3)',
                borderRadius: '9px'
              }}>
                <p style={{ color: 'var(--text-muted)', fontSize: '12px', lineHeight: 1.5, margin: 0 }}>
                  This permanently deletes your account, saved profile revisions, progress history, and tracked
                  jobs. Download your data first if you need a copy. This cannot be undone.
                </p>
                <label style={{ display: 'grid', gap: '6px', color: 'var(--text-muted)', fontSize: '11px' }}>
                  Type DELETE to confirm
                  <input
                    aria-label="Type DELETE to confirm account deletion"
                    autoComplete="off"
                    required
                    value={accountConfirmation}
                    onChange={(event) => setAccountConfirmation(event.target.value)}
                  />
                </label>
                <button
                  type="submit"
                  disabled={deletingAccount || !csrfToken || accountConfirmation !== 'DELETE'}
                  style={{
                    justifySelf: 'start',
                    border: '1px solid rgba(248, 113, 113, 0.4)',
                    borderRadius: '8px',
                    background: 'rgba(248, 113, 113, 0.12)',
                    color: '#f87171',
                    padding: '8px 12px',
                    fontWeight: 700,
                    cursor: deletingAccount ? 'wait' : 'pointer',
                    opacity: deletingAccount || accountConfirmation !== 'DELETE' ? 0.6 : 1
                  }}
                >
                  {deletingAccount ? 'Deleting account…' : 'Permanently delete account'}
                </button>
              </form>
            </details>
            {!applicationsLoading && !applicationsError && (
              <ApplicationInsights applications={applications} />
            )}
            <details style={{ marginTop: '18px' }}>
              <summary style={{ color: 'var(--text-muted)', cursor: 'pointer', fontSize: '12px' }}>
                Add a job manually (optional)
              </summary>
              <form onSubmit={handleCreateManualApplication} style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
                gap: '10px',
                marginTop: '12px'
              }}>
                <input
                  aria-label="Job title"
                  required
                  maxLength={255}
                  placeholder="Job title"
                  value={newApplication.title}
                  onChange={(event) => setNewApplication((current) => ({ ...current, title: event.target.value }))}
                />
                <input
                  aria-label="Company"
                  required
                  maxLength={255}
                  placeholder="Company"
                  value={newApplication.company_name}
                  onChange={(event) => setNewApplication((current) => ({ ...current, company_name: event.target.value }))}
                />
                <input
                  aria-label="Location"
                  maxLength={255}
                  placeholder="Location (optional)"
                  value={newApplication.location}
                  onChange={(event) => setNewApplication((current) => ({ ...current, location: event.target.value }))}
                />
                <input
                  aria-label="Job link"
                  type="url"
                  maxLength={2048}
                  placeholder="Job link (optional)"
                  value={newApplication.source_url}
                  onChange={(event) => setNewApplication((current) => ({ ...current, source_url: event.target.value }))}
                />
                <button type="submit" disabled={savingApplication || !csrfToken} style={{
                  border: 0,
                  borderRadius: '8px',
                  background: '#4f46e5',
                  color: '#ffffff',
                  padding: '9px 12px',
                  display: 'inline-flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  gap: '6px',
                  fontWeight: 700,
                  cursor: savingApplication ? 'wait' : 'pointer'
                }}>
                  <Plus size={14} /> Add job
                </button>
              </form>
            </details>

            {applicationsLoading ? (
              <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '18px' }}>
                Loading your tracked jobs…
              </p>
            ) : applications.length === 0 ? (
              <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '18px' }}>
                Your tracker is empty. Add a job manually or save one from the listings above.
              </p>
            ) : (
              <div style={{ display: 'grid', gap: '10px', marginTop: '18px' }}>
                {applications.map((application) => (
                  <article key={application.id} className="glass-panel application-tracker-item" style={{
                    display: 'grid',
                    gap: '12px',
                    alignItems: 'center',
                    padding: '14px'
                  }}>
                    <div>
                      <div style={{ color: 'var(--text-main)', fontSize: '14px', fontWeight: 700 }}>
                        {application.source_url ? (
                          <a href={application.source_url} target="_blank" rel="noreferrer" style={{ color: 'inherit' }}>
                            {application.title} <ExternalLink size={11} />
                          </a>
                        ) : application.title}
                      </div>
                      <div style={{ color: 'var(--text-muted)', fontSize: '12px', marginTop: '3px' }}>
                        {application.company_name}{application.location ? ` · ${application.location}` : ''}
                      </div>
                    </div>
                    <select
                      aria-label={`Status for ${application.title} at ${application.company_name}`}
                      value={application.status}
                      onChange={(event) => handleUpdateApplication(application.id, { status: event.target.value })}
                    >
                      {APPLICATION_STATUSES.map((status) => (
                        <option key={status.value} value={status.value}>{status.label}</option>
                      ))}
                    </select>
                    <textarea
                      aria-label={`Notes for ${application.title} at ${application.company_name}`}
                      maxLength={2000}
                      rows={2}
                      placeholder="Private notes (optional)"
                      value={application.notes || ''}
                      onChange={(event) => setApplications((current) => current.map((item) =>
                        item.id === application.id ? { ...item, notes: event.target.value } : item
                      ))}
                    />
                    <div style={{ display: 'flex', gap: '6px' }}>
                      <button
                        type="button"
                        aria-label={`Save notes for ${application.title}`}
                        onClick={() => handleUpdateApplication(application.id, { notes: application.notes || '' })}
                        style={{
                          border: '1px solid rgba(99, 102, 241, 0.35)',
                          borderRadius: '7px',
                          background: 'transparent',
                          color: '#6366f1',
                          padding: '7px',
                          cursor: 'pointer'
                        }}
                      >
                        <Save size={14} />
                      </button>
                      <button
                        type="button"
                        aria-label={`Remove ${application.title} at ${application.company_name}`}
                        onClick={() => handleDeleteApplication(application.id)}
                        style={{
                          border: '1px solid rgba(244, 63, 94, 0.35)',
                          borderRadius: '7px',
                          background: 'transparent',
                          color: '#e11d48',
                          padding: '7px',
                          cursor: 'pointer'
                        }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </>
        )}
      </section>

      <section className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
          <Briefcase size={18} color="#818cf8" />
          <h3 style={{ color: '#ffffff', fontSize: '16px', margin: 0 }}>Curated role templates</h3>
        </div>
        {rolesError && <p role="alert" style={{ color: '#fca5a5', fontSize: '13px' }}>{rolesError}</p>}
        {!roles && !rolesError && <p style={{ color: '#94a3b8', fontSize: '13px' }}>Loading role requirements…</p>}
        {roles?.length === 0 && <p style={{ color: '#94a3b8', fontSize: '13px' }}>No roles are configured.</p>}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '12px' }}>
          {(roles || []).map((role) => (
            <article key={role.id} className="glass-panel" style={{ padding: '16px' }}>
              <div style={{ color: '#ffffff', fontSize: '14px', fontWeight: 700 }}>{role.title}</div>
              <div style={{ color: '#818cf8', fontSize: '11px', marginTop: '4px' }}>{role.category}</div>
              <p style={{ color: '#94a3b8', fontSize: '12px', lineHeight: 1.5, margin: '10px 0' }}>
                {role.description}
              </p>
              <div style={{ color: '#cbd5e1', fontSize: '11px', lineHeight: 1.6 }}>
                {(role.required_skills || []).length} configured skill requirements
              </div>
              <button
                type="button"
                onClick={() => onSelectRoleForRoadmap(role.title)}
                style={{
                  border: 0,
                  background: 'none',
                  color: '#38bdf8',
                  fontSize: '11px',
                  fontWeight: 700,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '5px',
                  padding: '10px 0 0',
                  cursor: 'pointer'
                }}
              >
                Build learning plan <ArrowUpRight size={12} />
              </button>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
