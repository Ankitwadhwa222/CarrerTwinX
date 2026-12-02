import React from 'react';
import { 
  Award, TrendingUp, DollarSign, Layers, CheckCircle2, 
  ArrowUpRight, AlertCircle, Briefcase, Zap, ShieldCheck 
} from 'lucide-react';
import { 
  ResponsiveContainer, RadarChart, PolarGrid, 
  PolarAngleAxis, PolarRadiusAxis, Radar 
} from 'recharts';

export default function DigitalTwinHero({ 
  profile, 
  simulationData, 
  knowledgeGraph,
  onNavigateTab, 
  onQuickAddSkill 
}) {
  if (!simulationData || !simulationData.predictions) {
    return (
      <div className="glass-card" style={{ padding: '40px', textAlign: 'center' }}>
        <p style={{ color: '#94a3b8' }}>Loading Digital Twin State...</p>
      </div>
    );
  }

  const { predictions, domain_coverage, eligible_next_skills } = simulationData;
  const prob = predictions.tier1_placement_probability;
  const salary = predictions.salary_range;
  const roles = predictions.role_suitability || {};

  // Formulate radar data for domain mastery dynamically
  const radarData = Object.entries(domain_coverage || {}).map(([domain, score]) => ({
    subject: domain,
    score: score,
    fullMark: 100
  }));

  // Determine badge status dynamically
  const getStatusBadge = (p) => {
    if (p >= 70) return { label: "Higher model score", color: "#10b981", bg: "rgba(16, 185, 129, 0.15)" };
    if (p >= 45) return { label: "Mid-range model score", color: "#6366f1", bg: "rgba(99, 102, 241, 0.15)" };
    return { label: "Lower model score", color: "#f59e0b", bg: "rgba(245, 158, 11, 0.15)" };
  };

  const status = getStatusBadge(prob);
  const totalGraphSkillsCount = knowledgeGraph?.skills?.length || 36;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div
        className="glass-panel"
        role="note"
        style={{ padding: '12px 16px', color: '#fcd34d', fontSize: '12px', lineHeight: 1.5 }}
      >
        Prototype only: scores come from a model trained on generated synthetic data.
        They are not calibrated or validated estimates of hiring outcomes or compensation.
      </div>
      
      {/* Top Banner & High-Level Metrics */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
        gap: '24px'
      }}>
        
        {/* Card 1: Experimental model score */}
        <div className="glass-card" style={{
          padding: '28px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          position: 'relative',
          overflow: 'hidden'
        }}>
          {/* Background Ambient Glow */}
          <div style={{
            position: 'absolute',
            top: '-20px',
            right: '-20px',
            width: '140px',
            height: '140px',
            borderRadius: '50%',
            background: prob >= 60 ? 'rgba(16, 185, 129, 0.15)' : 'rgba(99, 102, 241, 0.2)',
            filter: 'blur(30px)'
          }} />

          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                Experimental Placement Score
              </span>
              <span style={{
                fontSize: '11px',
                fontWeight: 700,
                color: status.color,
                background: status.bg,
                border: `1px solid ${status.color}40`,
                padding: '3px 10px',
                borderRadius: '20px'
              }}>
                {status.label}
              </span>
            </div>

            <div style={{ display: 'flex', alignItems: 'baseline', gap: '12px', margin: '12px 0' }}>
              <span
                className="placement-score-value"
                style={{
                  fontSize: '56px',
                  fontWeight: 800,
                  fontFamily: 'Outfit, sans-serif',
                  lineHeight: 1,
                  background: 'linear-gradient(135deg, #ffffff, #a5b4fc)',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent'
                }}
              >
                {prob}%
              </span>
              <span style={{ fontSize: '13px', color: '#94a3b8' }}>
                generated-data model score; not real-world odds
              </span>
            </div>

            {/* Visual Probability Bar */}
            <div style={{
              width: '100%',
              height: '8px',
              borderRadius: '6px',
              background: 'rgba(255, 255, 255, 0.08)',
              overflow: 'hidden',
              marginTop: '16px'
            }}>
              <div style={{
                width: `${prob}%`,
                height: '100%',
                borderRadius: '6px',
                background: prob >= 60 
                  ? 'linear-gradient(90deg, #10b981, #06b6d4)' 
                  : 'linear-gradient(90deg, #6366f1, #818cf8)',
                transition: 'width 0.8s cubic-bezier(0.4, 0, 0.2, 1)'
              }} />
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '24px', paddingTop: '16px', borderTop: '1px solid rgba(255, 255, 255, 0.06)' }}>
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981' }} />
              <span style={{ fontSize: '12px', color: '#94a3b8' }}>Prototype model output</span>
            </div>
            <button
              onClick={() => onNavigateTab('explainability')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                background: 'none',
                border: 'none',
                color: '#818cf8',
                fontSize: '12px',
                fontWeight: 600
              }}
            >
              <span>Inspect model factors</span>
              <ArrowUpRight size={14} />
            </button>
          </div>
        </div>

        {/* Card 2: Compensation Package Range */}
        <div className="glass-card" style={{
          padding: '28px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          position: 'relative'
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                Illustrative Salary Estimate
              </span>
              <DollarSign size={18} color="#34d399" />
            </div>

            <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', margin: '12px 0' }}>
              <span style={{
                fontSize: '44px',
                fontWeight: 800,
                fontFamily: 'Outfit, sans-serif',
                color: '#34d399',
                lineHeight: 1
              }}>
                ₹{salary.expected_lpa}
              </span>
              <span style={{ fontSize: '18px', fontWeight: 700, color: '#94a3b8' }}>LPA</span>
            </div>

            {/* Bounds Indicator */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1.2fr 1fr',
              gap: '8px',
              marginTop: '16px'
            }}>
              <div className="glass-panel" style={{ padding: '8px 12px', textAlign: 'center' }}>
                <span style={{ fontSize: '11px', color: '#64748b' }}>Lower scenario</span>
                <div style={{ fontSize: '14px', fontWeight: 700, color: '#94a3b8' }}>₹{salary.min_lpa} LPA</div>
              </div>
              <div className="glass-panel" style={{ padding: '8px 12px', textAlign: 'center', borderColor: 'rgba(99, 102, 241, 0.3)' }}>
                <span style={{ fontSize: '11px', color: '#818cf8' }}>Model value</span>
                <div style={{ fontSize: '14px', fontWeight: 700, color: '#ffffff' }}>₹{salary.expected_lpa} LPA</div>
              </div>
              <div className="glass-panel" style={{ padding: '8px 12px', textAlign: 'center' }}>
                <span style={{ fontSize: '11px', color: '#10b981' }}>Upper scenario</span>
                <div style={{ fontSize: '14px', fontWeight: 700, color: '#34d399' }}>₹{salary.max_lpa} LPA</div>
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '24px', paddingTop: '16px', borderTop: '1px solid rgba(255, 255, 255, 0.06)' }}>
            <div style={{ fontSize: '12px', color: '#94a3b8' }}>
              College Tier: Tier-{profile.college_tier} | CGPA: {profile.cgpa}
            </div>
            <button
              onClick={() => onNavigateTab('sandbox')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                background: 'none',
                border: 'none',
                color: '#38bdf8',
                fontSize: '12px',
                fontWeight: 600
              }}
            >
              <span>Simulate Upside</span>
              <ArrowUpRight size={14} />
            </button>
          </div>
        </div>

        {/* Card 3: Role Readiness Stacks */}
        <div className="glass-card" style={{
          padding: '24px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
            <span style={{ fontSize: '13px', fontWeight: 600, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Heuristic Role-Match Scores
            </span>
            <Briefcase size={16} color="#818cf8" />
          </div>

          {/* Role Progress Stack */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', margin: '8px 0' }}>
            {Object.entries(roles).map(([roleName, score]) => (
              <div key={roleName}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                  <span style={{ fontWeight: 600, color: '#e2e8f0' }}>{roleName}</span>
                  <span style={{ fontWeight: 700, color: score >= 70 ? '#34d399' : score >= 45 ? '#818cf8' : '#94a3b8' }}>
                    {score}%
                  </span>
                </div>
                <div style={{
                  width: '100%',
                  height: '6px',
                  borderRadius: '4px',
                  background: 'rgba(255, 255, 255, 0.08)',
                  overflow: 'hidden'
                }}>
                  <div style={{
                    width: `${score}%`,
                    height: '100%',
                    borderRadius: '4px',
                    background: score >= 70 ? '#10b981' : score >= 45 ? '#6366f1' : '#64748b',
                    transition: 'width 0.6s ease'
                  }} />
                </div>
              </div>
            ))}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '16px', paddingTop: '14px', borderTop: '1px solid rgba(255, 255, 255, 0.06)' }}>
            <div style={{ fontSize: '12px', color: '#94a3b8' }}>
              Optimize for a specific track
            </div>
            <button
              onClick={() => onNavigateTab('roadmap')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                background: 'none',
                border: 'none',
                color: '#818cf8',
                fontSize: '12px',
                fontWeight: 600
              }}
            >
              <span>Build Roadmap</span>
              <ArrowUpRight size={14} />
            </button>
          </div>
        </div>

      </div>

      {/* Domain Mastery & Next Actionable Recommendations */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
        gap: '24px'
      }}>
        
        {/* Domain Coverage Radar Chart */}
        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>Profile Skill Coverage</h3>
              <p style={{ fontSize: '12px', color: '#94a3b8' }}>Share of seeded graph skills listed in your profile</p>
            </div>
            <Layers size={18} color="#06b6d4" />
          </div>

          <div style={{ height: '230px', width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                <PolarGrid stroke="rgba(255, 255, 255, 0.1)" />
                <PolarAngleAxis dataKey="subject" stroke="#94a3b8" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="rgba(255, 255, 255, 0.2)" tick={{ fontSize: 9 }} />
                <Radar name="Coverage" dataKey="score" stroke="#6366f1" fill="#6366f1" fillOpacity={0.35} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Suggested prerequisite-eligible skills */}
        <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
              <div>
                <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>Prerequisite-Eligible Next Skills</h3>
                <p style={{ fontSize: '12px', color: '#94a3b8' }}>Skills unlocked by your current foundation</p>
              </div>
              <Zap size={18} color="#f59e0b" />
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {(eligible_next_skills || []).slice(0, 4).map(skill => (
                <div key={skill.id} className="glass-panel" style={{
                  padding: '12px 16px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px'
                }}>
                  <div>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#ffffff' }}>{skill.label}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', gap: '10px', marginTop: '2px' }}>
                      <span>Seed estimate: {skill.hours} hrs</span>
                      <span>•</span>
                      <span style={{ color: '#38bdf8' }}>Seed demand weight: {Math.round(skill.demand * 100)}%</span>
                      <span>•</span>
                      <span style={{ color: '#a5b4fc' }}>{skill.category}</span>
                    </div>
                  </div>
                  <button
                    onClick={() => onQuickAddSkill(skill.id)}
                    style={{
                      background: 'rgba(99, 102, 241, 0.2)',
                      border: '1px solid rgba(99, 102, 241, 0.4)',
                      color: '#818cf8',
                      padding: '6px 12px',
                      borderRadius: '8px',
                      fontSize: '12px',
                      fontWeight: 600,
                      whiteSpace: 'nowrap'
                    }}
                  >
                    + Add to Twin
                  </button>
                </div>
              ))}

              {(!eligible_next_skills || eligible_next_skills.length === 0) && (
                <p style={{ fontSize: '13px', color: '#94a3b8', padding: '20px 0', textAlign: 'center' }}>
                  All primary prerequisite skills unlocked!
                </p>
              )}
            </div>
          </div>

          <div style={{ marginTop: '16px', paddingTop: '12px', borderTop: '1px solid rgba(255, 255, 255, 0.06)' }}>
            <button
              onClick={() => onNavigateTab('knowledge-graph')}
              style={{
                width: '100%',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                color: '#e2e8f0',
                padding: '10px',
                borderRadius: '10px',
                fontSize: '13px',
                fontWeight: 600
              }}
            >
              Explore Full {totalGraphSkillsCount}-Skill Knowledge Graph
            </button>
          </div>
        </div>

      </div>

    </div>
  );
}
