import React from 'react';
import { ArrowUpRight, Briefcase, Layers, Zap } from 'lucide-react';
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer
} from 'recharts';

export default function DigitalTwinHero({
  profile,
  simulationData,
  overviewError,
  knowledgeGraph,
  onSelectRoleForRoadmap,
  onQuickAddSkill
}) {
  if (!simulationData?.role_skill_coverage) {
    return (
      <div className="glass-card" style={{ padding: '40px', textAlign: 'center' }}>
        <p role={overviewError ? 'alert' : 'status'} style={{ color: overviewError ? '#fca5a5' : '#94a3b8' }}>
          {overviewError || 'Loading profile skill coverage…'}
        </p>
      </div>
    );
  }

  const skillsById = new Map((knowledgeGraph?.skills || []).map((skill) => [skill.id, skill]));
  const radarData = Object.entries(simulationData.domain_coverage || {}).map(([domain, score]) => ({
    subject: domain,
    score,
    fullMark: 100
  }));
  const eligibleSkills = simulationData.eligible_next_skills || [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="glass-card" style={{ padding: '24px' }}>
        <h2 style={{ color: '#ffffff', fontSize: '20px', fontWeight: 800, margin: 0 }}>
          Candidate profile overview
        </h2>
        <p style={{ color: '#94a3b8', fontSize: '13px', lineHeight: 1.5, margin: '8px 0 0' }}>
          Role coverage counts which curated skill requirements appear in your profile. It is not a hiring
          prediction, job-fit score, or verification of skill proficiency.
        </p>
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
        gap: '24px'
      }}>
        <section className="glass-card" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <Briefcase size={18} color="#818cf8" />
            <h3 style={{ color: '#ffffff', fontSize: '16px', margin: 0 }}>Role skill requirements</h3>
          </div>
          <p style={{ color: '#94a3b8', fontSize: '12px', margin: '0 0 16px' }}>
            Matched skills / configured role requirements
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {simulationData.role_skill_coverage.map((role) => {
              const missingSkills = role.missing_skill_ids || [];
              const matched = role.matched_skill_count || 0;
              const required = role.required_skill_count || 0;
              const coverage = role.coverage_percent || 0;

              return (
                <div key={role.role_id} className="glass-panel" style={{ padding: '14px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px' }}>
                    <strong style={{ color: '#ffffff', fontSize: '13px' }}>{role.title}</strong>
                    <span style={{ color: '#38bdf8', fontSize: '12px', whiteSpace: 'nowrap' }}>
                      {matched} / {required}
                    </span>
                  </div>
                  <div style={{
                    height: '6px',
                    borderRadius: '4px',
                    background: 'rgba(255,255,255,0.08)',
                    marginTop: '10px',
                    overflow: 'hidden'
                  }}>
                    <div style={{
                      width: `${coverage}%`,
                      height: '100%',
                      background: '#6366f1',
                      borderRadius: '4px'
                    }} />
                  </div>
                  {missingSkills.length > 0 && (
                    <p style={{ color: '#94a3b8', fontSize: '11px', lineHeight: 1.5, margin: '8px 0 0' }}>
                      Missing from profile: {missingSkills.slice(0, 4)
                        .map((id) => skillsById.get(id)?.label || id)
                        .join(', ')}
                      {missingSkills.length > 4 ? `, +${missingSkills.length - 4} more` : ''}
                    </p>
                  )}
                  {missingSkills.length === 0 && required > 0 && (
                    <p style={{ color: '#34d399', fontSize: '11px', margin: '8px 0 0' }}>
                      All configured skill IDs are listed in your profile.
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={() => onSelectRoleForRoadmap(role.title)}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      marginTop: '10px',
                      border: 0,
                      background: 'none',
                      color: '#38bdf8',
                      fontSize: '11px',
                      fontWeight: 700,
                      cursor: 'pointer',
                      padding: 0
                    }}
                  >
                    Build a learning plan <ArrowUpRight size={13} />
                  </button>
                </div>
              );
            })}
          </div>
        </section>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <section className="glass-card" style={{ padding: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Layers size={18} color="#06b6d4" />
              <h3 style={{ color: '#ffffff', fontSize: '16px', margin: 0 }}>Skills listed in profile</h3>
            </div>
            <div style={{ color: '#38bdf8', fontSize: '34px', fontWeight: 800, marginTop: '10px' }}>
              {(profile.skills || []).length}
              <span style={{ color: '#64748b', fontSize: '14px', fontWeight: 500 }}>
                {' '}/ {knowledgeGraph?.skills?.length || 0} graph skills
              </span>
            </div>
            <p style={{ color: '#94a3b8', fontSize: '12px', lineHeight: 1.5, margin: '8px 0 0' }}>
              Skills are user-provided or reviewed resume-extraction suggestions; the app does not independently
              verify proficiency.
            </p>
          </section>

          <section className="glass-card" style={{ padding: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
              <Zap size={18} color="#f59e0b" />
              <h3 style={{ color: '#ffffff', fontSize: '16px', margin: 0 }}>Prerequisite-eligible skills</h3>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {eligibleSkills.slice(0, 5).map((skill) => (
                <div key={skill.id} className="glass-panel" style={{
                  padding: '11px 13px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px'
                }}>
                  <div>
                    <strong style={{ color: '#ffffff', fontSize: '12px' }}>{skill.label}</strong>
                    <div style={{ color: '#94a3b8', fontSize: '10px', marginTop: '3px' }}>
                      {skill.category} · curated effort estimate: {skill.hours} hrs
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onQuickAddSkill(skill.id)}
                    style={{
                      border: '1px solid rgba(99, 102, 241, 0.4)',
                      background: 'rgba(99, 102, 241, 0.15)',
                      color: '#a5b4fc',
                      padding: '6px 9px',
                      borderRadius: '7px',
                      fontSize: '10px',
                      whiteSpace: 'nowrap',
                      cursor: 'pointer'
                    }}
                  >
                    Add to profile
                  </button>
                </div>
              ))}
              {eligibleSkills.length === 0 && (
                <p style={{ color: '#94a3b8', fontSize: '12px', margin: 0 }}>
                  No next skills are available from the current prerequisite graph.
                </p>
              )}
            </div>
          </section>
        </div>
      </div>

      <section className="glass-card" style={{ padding: '24px' }}>
        <h3 style={{ color: '#ffffff', fontSize: '16px', margin: '0 0 4px' }}>Coverage across skill categories</h3>
        <p style={{ color: '#94a3b8', fontSize: '12px', margin: '0 0 12px' }}>
          Share of skills in each curated graph category that are listed in your profile.
        </p>
        {radarData.length > 0 ? (
          <div style={{ height: '270px', width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                <PolarGrid stroke="rgba(255, 255, 255, 0.1)" />
                <PolarAngleAxis dataKey="subject" stroke="#94a3b8" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="rgba(255, 255, 255, 0.2)" tick={{ fontSize: 9 }} />
                <Radar name="Listed skills" dataKey="score" stroke="#6366f1" fill="#6366f1" fillOpacity={0.35} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <p style={{ color: '#94a3b8', fontSize: '12px' }}>No skill categories are available.</p>
        )}
      </section>
    </div>
  );
}
