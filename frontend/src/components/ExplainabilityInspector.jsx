import React from 'react';
import { ArrowRight, Briefcase, CheckCircle2 } from 'lucide-react';

export default function ExplainabilityInspector({
  roleSkillCoverage,
  knowledgeGraph,
  onQuickAddSkill
}) {
  if (!roleSkillCoverage) {
    return (
      <div className="glass-card" style={{ padding: '40px', textAlign: 'center' }}>
        <p style={{ color: '#94a3b8' }}>Loading configured role requirements…</p>
      </div>
    );
  }

  const skillsById = new Map((knowledgeGraph?.skills || []).map((skill) => [skill.id, skill]));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <header className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <Briefcase size={22} color="#06b6d4" />
          <h2 style={{ color: '#ffffff', fontSize: '20px', fontWeight: 800, margin: 0 }}>
            Role skill gap analysis
          </h2>
        </div>
        <p style={{ color: '#94a3b8', fontSize: '13px', lineHeight: 1.55, margin: '8px 0 0' }}>
          Each comparison lists configured role skill IDs that do or do not appear in your profile. This is a
          transparent checklist, not an AI judgment, hiring score, or proof of proficiency.
        </p>
      </header>

      {roleSkillCoverage.length === 0 ? (
        <div className="glass-card" style={{ padding: '24px', color: '#cbd5e1' }}>
          No role requirements are configured yet.
        </div>
      ) : roleSkillCoverage.map((role) => (
        <section key={role.role_id} className="glass-card" style={{ padding: '24px' }}>
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: '12px',
            flexWrap: 'wrap'
          }}>
            <h3 style={{ color: '#ffffff', fontSize: '16px', margin: 0 }}>{role.title}</h3>
            <span style={{ color: '#38bdf8', fontSize: '12px', fontWeight: 700 }}>
              {role.matched_skill_count} of {role.required_skill_count} requirements listed
            </span>
          </div>
          <div style={{
            height: '7px',
            borderRadius: '4px',
            background: 'rgba(255,255,255,0.08)',
            margin: '14px 0 18px',
            overflow: 'hidden'
          }}>
            <div style={{
              width: `${role.coverage_percent || 0}%`,
              height: '100%',
              background: '#6366f1',
              borderRadius: '4px'
            }} />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '18px' }}>
            <div>
              <h4 style={{ color: '#34d399', fontSize: '12px', margin: '0 0 10px' }}>
                Listed in profile ({role.matched_skill_count})
              </h4>
              {role.matched_skill_ids.length ? (
                <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: '8px' }}>
                  {role.matched_skill_ids.map((skillId) => (
                    <li key={skillId} style={{ color: '#cbd5e1', fontSize: '12px', display: 'flex', gap: '7px' }}>
                      <CheckCircle2 size={14} color="#34d399" />
                      {skillsById.get(skillId)?.label || skillId}
                    </li>
                  ))}
                </ul>
              ) : (
                <p style={{ color: '#64748b', fontSize: '12px', margin: 0 }}>No configured requirements listed yet.</p>
              )}
            </div>

            <div>
              <h4 style={{ color: '#fbbf24', fontSize: '12px', margin: '0 0 10px' }}>
                Not listed in profile ({role.missing_skill_ids.length})
              </h4>
              {role.missing_skill_ids.length ? (
                <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: '8px' }}>
                  {role.missing_skill_ids.map((skillId) => (
                    <li key={skillId} style={{
                      color: '#cbd5e1',
                      fontSize: '12px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: '8px'
                    }}>
                      <span>{skillsById.get(skillId)?.label || skillId}</span>
                      {skillsById.has(skillId) && (
                        <button
                          type="button"
                          onClick={() => onQuickAddSkill(skillId)}
                          style={{
                            border: 0,
                            background: 'none',
                            color: '#38bdf8',
                            fontSize: '11px',
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px',
                            whiteSpace: 'nowrap'
                          }}
                        >
                          Add to profile <ArrowRight size={12} />
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <p style={{ color: '#34d399', fontSize: '12px', margin: 0 }}>
                  Every configured skill ID is listed in the profile.
                </p>
              )}
            </div>
          </div>
        </section>
      ))}
    </div>
  );
}
