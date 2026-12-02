import React, { useEffect, useState } from 'react';
import { ArrowUpRight, Briefcase, ExternalLink } from 'lucide-react';
import { fetchJobPostings, fetchRoles } from '../api';

export default function MarketIntelligenceView({ onSelectRoleForRoadmap }) {
  const [jobFeed, setJobFeed] = useState(null);
  const [jobFeedError, setJobFeedError] = useState('');
  const [roles, setRoles] = useState(null);
  const [rolesError, setRolesError] = useState('');

  useEffect(() => {
    let active = true;
    fetchJobPostings()
      .then((result) => {
        if (active) setJobFeed(result);
      })
      .catch((error) => {
        if (active) setJobFeedError(error.message || 'Could not load job listings.');
      });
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

      <section className="glass-card" style={{ padding: '24px' }}>
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          gap: '16px',
          flexWrap: 'wrap'
        }}>
          <div>
            <h3 style={{ color: '#ffffff', fontSize: '17px', fontWeight: 800, margin: 0 }}>
              Remote engineering jobs · APAC
            </h3>
            <p style={{ color: '#94a3b8', fontSize: '12px', margin: '5px 0 0' }}>
              Jobicy listings are not India-specific or a comprehensive labor-market sample.
            </p>
          </div>
          <a
            href="https://jobicy.com"
            target="_blank"
            rel="noreferrer"
            style={{ color: '#38bdf8', display: 'inline-flex', alignItems: 'center', gap: '5px', fontSize: '12px' }}
          >
            Source: Jobicy <ExternalLink size={12} />
          </a>
        </div>

        {jobFeed?.source?.last_success_at && (
          <p style={{ color: '#94a3b8', fontSize: '11px', margin: '12px 0 0' }}>
            Last successful sync: {new Date(jobFeed.source.last_success_at * 1000).toLocaleString()}
          </p>
        )}
        {jobFeedError ? (
          <p role="alert" style={{ color: '#fca5a5', fontSize: '13px', marginTop: '18px' }}>
            Job listings unavailable: {jobFeedError}
          </p>
        ) : !jobFeed ? (
          <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '18px' }}>Loading source-attributed listings…</p>
        ) : (
          <>
            {jobFeed.data_status !== 'ready' && (
              <p role="status" style={{ color: '#fbbf24', fontSize: '12px', marginTop: '16px' }}>
                {jobFeed.data_status === 'not_ingested'
                  ? 'No listings have been ingested yet. Apply the database migrations and run the documented Jobicy ingestion command.'
                  : jobFeed.data_status === 'stale'
                    ? 'Listings are outside the 24-hour freshness window.'
                    : jobFeed.data_status === 'degraded'
                      ? `The latest sync failed; showing the last successful data. ${jobFeed.source.last_run_error || ''}`
                      : jobFeed.data_status === 'syncing'
                        ? 'A listing sync is currently in progress.'
                        : 'No successful listing sync is available.'}
              </p>
            )}
            {jobFeed.jobs.length === 0 ? (
              <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '18px' }}>
                No active listings are available from the latest sync.
              </p>
            ) : (
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
                gap: '12px',
                marginTop: '18px'
              }}>
                {jobFeed.jobs.map((job) => (
                  <article key={job.id} className="glass-panel" style={{ padding: '16px' }}>
                    <a href={job.url} target="_blank" rel="noreferrer" style={{
                      color: '#ffffff',
                      fontSize: '14px',
                      fontWeight: 700,
                      textDecoration: 'none'
                    }}>
                      {job.title} <ExternalLink size={12} style={{ verticalAlign: 'middle' }} />
                    </a>
                    <div style={{ color: '#38bdf8', fontSize: '12px', marginTop: '7px' }}>
                      {job.company_name}
                    </div>
                    <div style={{ color: '#94a3b8', fontSize: '11px', marginTop: '5px' }}>
                      {job.location}{job.employment_types.length ? ` · ${job.employment_types.join(', ')}` : ''}
                    </div>
                    {job.excerpt && (
                      <p style={{ color: '#cbd5e1', fontSize: '12px', lineHeight: 1.5, marginTop: '10px' }}>
                        {job.excerpt}
                      </p>
                    )}
                    <a href={job.url} target="_blank" rel="noreferrer" style={{
                      color: '#38bdf8',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      fontSize: '11px',
                      marginTop: '12px'
                    }}>
                      View original listing <ExternalLink size={11} />
                    </a>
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
