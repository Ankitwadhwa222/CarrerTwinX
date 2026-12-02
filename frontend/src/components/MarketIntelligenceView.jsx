import React, { useState, useEffect } from 'react';
import { 
  TrendingUp, DollarSign, Building2, Briefcase, 
  Flame, BarChart3, Zap, ArrowUpRight, ShieldCheck, Search, ExternalLink
} from 'lucide-react';
import { 
  ResponsiveContainer, AreaChart, Area, XAxis, 
  YAxis, Tooltip, CartesianGrid 
} from 'recharts';
import { fetchJobPostings, fetchMarketIntelligence } from '../api';

export default function MarketIntelligenceView({ onSelectRoleForRoadmap }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedTrackFilter, setSelectedTrackFilter] = useState('All');
  const [jobFeed, setJobFeed] = useState(null);
  const [jobFeedError, setJobFeedError] = useState('');

  useEffect(() => {
    let isMounted = true;
    async function loadData() {
      setLoading(true);
      try {
        const res = await fetchMarketIntelligence();
        if (isMounted && res.status === 'success') {
          setData(res);
        }
      } catch (err) {
        console.error("Failed to load market intelligence:", err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    loadData();
    return () => { isMounted = false; };
  }, []);

  useEffect(() => {
    let isMounted = true;
    fetchJobPostings()
      .then((result) => {
        if (isMounted) setJobFeed(result);
      })
      .catch((error) => {
        if (isMounted) setJobFeedError(error.message);
      });
    return () => { isMounted = false; };
  }, []);

  if (loading || !data) {
    return (
      <div className="glass-card" style={{ padding: '50px', textAlign: 'center' }}>
        <p style={{ color: '#94a3b8' }}>Loading the prototype market-data view...</p>
      </div>
    );
  }

  const { macro_metrics, salary_distribution_curve, trending_skills, roles_overview } = data;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header Info */}
      <div className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <TrendingUp size={24} color="#06b6d4" />
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Market Data (Prototype)
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '2px' }}>
              The market statistics and salary curve below remain seeded and illustrative. Job listings are a separate, source-attributed Jobicy APAC feed and are not representative labor-market statistics.
            </p>
          </div>
        </div>
      </div>

      <div className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '16px', flexWrap: 'wrap' }}>
          <div>
            <h3 style={{ fontSize: '17px', fontWeight: 800, color: '#ffffff' }}>
              Remote engineering jobs · APAC
            </h3>
            <p style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
              Listings are supplied by Jobicy. APAC is not India-specific, and this feed is not a comprehensive job market.
            </p>
          </div>
          <div style={{ fontSize: '12px', color: '#94a3b8', textAlign: 'right' }}>
            <a href="https://jobicy.com" target="_blank" rel="noreferrer" style={{ color: '#38bdf8', display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
              Source: Jobicy <ExternalLink size={12} />
            </a>
            {jobFeed?.source?.last_success_at && (
              <div style={{ marginTop: '5px' }}>
                Last synced: {new Date(jobFeed.source.last_success_at * 1000).toLocaleString()}
              </div>
            )}
          </div>
        </div>

        {jobFeedError ? (
          <p role="status" style={{ color: '#fca5a5', fontSize: '13px', marginTop: '18px' }}>
            Job listings unavailable: {jobFeedError}
          </p>
        ) : !jobFeed ? (
          <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '18px' }}>
            Loading source-attributed listings…
          </p>
        ) : (
          <>
            {jobFeed.data_status !== 'ready' && (
              <p role="status" style={{ color: jobFeed.data_status === 'stale' || jobFeed.data_status === 'degraded' ? '#fbbf24' : '#94a3b8', fontSize: '13px', marginTop: '18px' }}>
                {jobFeed.data_status === 'not_ingested'
                  ? 'No listings have been ingested yet. Apply database migrations and run the documented Jobicy ingestion command.'
                  : jobFeed.data_status === 'stale'
                    ? 'These listings have not been refreshed within the 24-hour freshness window.'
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
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '12px', marginTop: '18px' }}>
                {jobFeed.jobs.map((job) => (
                  <article key={job.id} className="glass-panel" style={{ padding: '16px' }}>
                    <a href={job.url} target="_blank" rel="noreferrer" style={{ color: '#ffffff', fontSize: '14px', fontWeight: 700, textDecoration: 'none' }}>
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
                    <a href={job.url} target="_blank" rel="noreferrer" style={{ color: '#38bdf8', display: 'inline-flex', alignItems: 'center', gap: '5px', fontSize: '11px', marginTop: '12px' }}>
                      View original listing on Jobicy <ExternalLink size={11} />
                    </a>
                  </article>
                ))}
              </div>
            )}
          </>
        )}
      </div>

      {/* Macro Metrics 4-Card Bar */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
        gap: '16px'
      }}>
        <div className="glass-card" style={{ padding: '20px' }}>
          <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 700 }}>Seeded Posting Count</span>
          <div style={{ fontSize: '28px', fontWeight: 800, color: '#38bdf8', fontFamily: 'Outfit' }}>
            {macro_metrics.total_tracked_postings.toLocaleString()}+
          </div>
          <span style={{ fontSize: '11px', color: '#10b981' }}>Illustrative value; not live openings</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', borderColor: 'rgba(16, 185, 129, 0.3)' }}>
          <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 700 }}>Illustrative CTC Mean</span>
          <div style={{ fontSize: '28px', fontWeight: 800, color: '#34d399', fontFamily: 'Outfit' }}>
            ₹{macro_metrics.average_industry_ctc} LPA
          </div>
          <span style={{ fontSize: '11px', color: '#94a3b8' }}>Mean of seeded salary fields</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', borderColor: 'rgba(99, 102, 241, 0.3)' }}>
          <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 700 }}>Seeded Growth Label</span>
          <div style={{ fontSize: '18px', fontWeight: 800, color: '#818cf8', fontFamily: 'Outfit', marginTop: '4px' }}>
            {macro_metrics.highest_growth_domain}
          </div>
          <span style={{ fontSize: '11px', color: '#38bdf8' }}>Not a current hiring signal</span>
        </div>

        <div className="glass-card" style={{ padding: '20px' }}>
          <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', fontWeight: 700 }}>Top Seeded Growth Skill</span>
          <div style={{ fontSize: '16px', fontWeight: 800, color: '#ffffff', fontFamily: 'Outfit', marginTop: '4px' }}>
            {macro_metrics.top_in_demand_skill}
          </div>
          <span style={{ fontSize: '11px', color: '#f59e0b' }}>Sorted by seeded growth value</span>
        </div>
      </div>

      {/* Salary Distribution Bell Curve Chart */}
      <div className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>
              Illustrative Salary Curve (LPA)
            </h3>
            <p style={{ fontSize: '12px', color: '#94a3b8' }}>
              Generated from assumed salary bands; not fitted to observed compensation data.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '16px', fontSize: '12px' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#818cf8' }}>
              <span style={{ width: '10px', height: '10px', borderRadius: '3px', background: '#6366f1' }} />
              Illustrative mixture
            </span>
            <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#34d399' }}>
              <span style={{ width: '10px', height: '10px', borderRadius: '3px', background: '#10b981' }} />
              Higher-salary component
            </span>
          </div>
        </div>

        <div style={{ height: '300px', width: '100%', marginTop: '10px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={salary_distribution_curve} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
              <defs>
                <linearGradient id="colorOverall" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4}/>
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0}/>
                </linearGradient>
                <linearGradient id="colorTier1" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.5}/>
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
              <XAxis dataKey="salary_lpa" stroke="#64748b" tick={{ fontSize: 11 }} tickFormatter={(v) => `₹${v}L`} />
              <YAxis stroke="#64748b" tick={{ fontSize: 11 }} />
              <Tooltip 
                contentStyle={{ background: 'rgba(15, 23, 42, 0.95)', border: '1px solid rgba(99, 102, 241, 0.3)', borderRadius: '10px', color: '#fff' }}
                labelFormatter={(v) => `CTC: ₹${v} LPA`}
              />
              <Area type="monotone" dataKey="density" name="Illustrative density" stroke="#6366f1" fillOpacity={1} fill="url(#colorOverall)" />
              <Area type="monotone" dataKey="tier1_product_density" name="Higher-salary component" stroke="#10b981" fillOpacity={1} fill="url(#colorTier1)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Grid: Trending Skills Leaderboard + Career Role Salary Bands */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(350px, 1.4fr) minmax(300px, 1fr)',
        gap: '24px'
      }}>
        
        {/* Left Column: Skill Momentum & Company Matrix */}
        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
            <Flame size={20} color="#f43f5e" />
            <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>
              Seeded Skill Trend Values
            </h3>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {trending_skills.map((item, idx) => (
              <div key={item.skill_id} className="glass-panel" style={{ padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontSize: '14px', fontWeight: 700, color: '#ffffff' }}>{item.label}</span>
                      <span style={{
                        fontSize: '10px',
                        fontWeight: 700,
                        color: '#34d399',
                        background: 'rgba(16, 185, 129, 0.15)',
                        padding: '2px 6px',
                        borderRadius: '4px'
                      }}>
                        +{item.growth_rate_pct}% seeded growth field
                      </span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '3px' }}>
                      Category: {item.category} • Seeded salary value: <strong style={{ color: '#38bdf8' }}>₹{item.avg_salary_lpa} LPA</strong>
                    </div>
                  </div>

                  <div style={{ textAlign: 'right' }}>
                    <span style={{ fontSize: '13px', fontWeight: 800, color: '#818cf8', fontFamily: 'JetBrains Mono' }}>
                      {item.postings_count.toLocaleString()}
                    </span>
                    <div style={{ fontSize: '10px', color: '#64748b' }}>Seeded count</div>
                  </div>
                </div>

                {/* Example company labels from seed data */}
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '10px', flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '10px', color: '#64748b' }}>Example labels:</span>
                  {item.top_companies.map(c => (
                    <span key={c} style={{
                      fontSize: '10px',
                      background: 'rgba(255, 255, 255, 0.05)',
                      color: '#cbd5e1',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      border: '1px solid rgba(255, 255, 255, 0.08)'
                    }}>
                      {c}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Dynamic Career Roles & CTC Bands */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <div className="glass-card" style={{ padding: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
              <Briefcase size={20} color="#818cf8" />
              <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>
                Role Profiles & Illustrative Salary Ranges
              </h3>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {roles_overview.map(role => (
                <div key={role.id} className="glass-panel" style={{ padding: '16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <h4 style={{ fontSize: '14px', fontWeight: 700, color: '#ffffff' }}>{role.title}</h4>
                      <span style={{ fontSize: '11px', color: '#818cf8' }}>{role.category} Track</span>
                    </div>
                    <span style={{ fontSize: '13px', fontWeight: 800, color: '#34d399', fontFamily: 'Outfit' }}>
                      ₹{role.base_salary_min} - ₹{role.base_salary_max} LPA
                    </span>
                  </div>

                  <p style={{ fontSize: '11px', color: '#94a3b8', margin: '8px 0', lineHeight: 1.5 }}>
                    {role.description}
                  </p>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '8px', paddingTop: '8px', borderTop: '1px solid rgba(255, 255, 255, 0.05)' }}>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>
                      {role.skills_count} Core Required Skills
                    </span>
                    <button
                      onClick={() => onSelectRoleForRoadmap && onSelectRoleForRoadmap(role.title)}
                      style={{
                        background: 'none',
                        border: 'none',
                        color: '#38bdf8',
                        fontSize: '11px',
                        fontWeight: 700,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px'
                      }}
                    >
                      <span>Optimize Roadmap</span>
                      <ArrowUpRight size={12} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>

    </div>
  );
}
