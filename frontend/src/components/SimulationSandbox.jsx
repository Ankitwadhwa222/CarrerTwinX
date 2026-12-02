import React, { useState, useEffect } from 'react';
import { 
  Sliders, Check,
  RotateCcw, Save
} from 'lucide-react';
import { fetchProfileOverview } from '../api';

export default function SimulationSandbox({ 
  profile, 
  onUpdateProfile, 
  knowledgeGraph 
}) {
  // Local state for sandbox adjustments
  const [sandboxProfile, setSandboxProfile] = useState({ ...profile });
  const [simResult, setSimResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [overviewError, setOverviewError] = useState('');
  const [activeCategory, setActiveCategory] = useState('All');

  useEffect(() => {
    setSandboxProfile({ ...profile });
  }, [profile]);

  // Preview role-skill coverage whenever the draft changes.
  useEffect(() => {
    let isMounted = true;
    const runSimulation = async () => {
      setLoading(true);
      try {
        const res = await fetchProfileOverview(sandboxProfile);
        if (isMounted && res.status === 'success') {
          setSimResult(res);
          setOverviewError('');
        }
      } catch (err) {
        if (isMounted) {
          setSimResult(null);
          setOverviewError(err.message || 'Could not load the profile preview.');
        }
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    const timeout = setTimeout(runSimulation, 150);
    return () => {
      isMounted = false;
      clearTimeout(timeout);
    };
  }, [sandboxProfile]);

  const handleSliderChange = (field, val) => {
    setSandboxProfile(prev => ({
      ...prev,
      [field]: val
    }));
  };

  const toggleSkill = (skillId) => {
    setSandboxProfile(prev => {
      const skills = prev.skills.includes(skillId)
        ? prev.skills.filter(s => s !== skillId)
        : [...prev.skills, skillId];
      return { ...prev, skills };
    });
  };

  const resetToCurrent = () => {
    setSandboxProfile({ ...profile });
  };

  const applyChangesToTwin = () => {
    onUpdateProfile(sandboxProfile);
  };

  // Dynamically extract categories from active knowledge graph
  const allSkills = knowledgeGraph?.skills || [];
  const categories = ['All', ...Array.from(new Set(allSkills.map(s => s.category).filter(Boolean)))];

  const filteredSkills = allSkills.filter(s => 
    activeCategory === 'All' || s.category === activeCategory
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Sandbox Header / Explainer */}
      <div className="glass-card" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sliders size={20} color="#818cf8" />
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Profile Draft Sandbox
            </h2>
          </div>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '4px' }}>
            Edit a draft of your profile. The preview shows only how listed skills compare with configured role requirements; other fields do not produce hiring or salary predictions.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={resetToCurrent}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              color: '#94a3b8',
              padding: '8px 14px',
              borderRadius: '8px',
              fontSize: '12px',
              fontWeight: 600
            }}
          >
            <RotateCcw size={14} />
            <span>Reset</span>
          </button>

          <button
            onClick={applyChangesToTwin}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'linear-gradient(135deg, #10b981, #06b6d4)',
              border: 'none',
              color: '#ffffff',
              padding: '8px 16px',
              borderRadius: '8px',
              fontSize: '12px',
              fontWeight: 700,
              boxShadow: '0 0 15px rgba(16, 185, 129, 0.4)'
            }}
          >
            <Save size={14} />
            <span>Apply draft to profile</span>
          </button>
        </div>
      </div>

      {overviewError && (
        <p role="alert" style={{ color: '#fca5a5', fontSize: '13px', margin: 0 }}>
          {overviewError}
        </p>
      )}

      {/* Descriptive profile preview */}
      {simResult && (
        <div className="glass-card" style={{
          padding: '20px 24px',
          borderColor: 'rgba(99, 102, 241, 0.3)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', flexWrap: 'wrap' }}>
            <div>
              <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Skills in draft</span>
              <div style={{ color: '#38bdf8', fontSize: '28px', fontWeight: 800 }}>
                {sandboxProfile.skills.length}
                <span style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500 }}>
                  {' '}({sandboxProfile.skills.length - profile.skills.length >= 0 ? '+' : ''}
                  {sandboxProfile.skills.length - profile.skills.length} vs active profile)
                </span>
              </div>
            </div>
            {loading && <span style={{ color: '#94a3b8', fontSize: '12px' }}>Updating preview…</span>}
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '10px', marginTop: '16px' }}>
            {(simResult.role_skill_coverage || []).map((role) => (
              <div key={role.role_id} className="glass-panel" style={{ padding: '12px' }}>
                <div style={{ color: '#ffffff', fontSize: '12px', fontWeight: 700 }}>{role.title}</div>
                <div style={{ color: '#38bdf8', fontSize: '11px', marginTop: '5px' }}>
                  {role.matched_skill_count} / {role.required_skill_count} requirements listed
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Sandbox Grid: Sliders + Skill Toggles */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(320px, 1fr) minmax(360px, 1.4fr)',
        gap: '24px'
      }}>
        
        {/* Left Column: Metric Sliders */}
        <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>Self-reported profile fields</h3>

          {/* College Tier */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>College Tier</span>
              <span style={{ color: '#38bdf8', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                Tier-{sandboxProfile.college_tier}
              </span>
            </div>
            <input
              type="range"
              min="1"
              max="3"
              step="1"
              value={sandboxProfile.college_tier}
              onChange={(e) => handleSliderChange('college_tier', parseInt(e.target.value))}
            />
          </div>

          {/* Academic CGPA */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Cumulative CGPA</span>
              <span style={{ color: '#34d399', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {sandboxProfile.cgpa} / 10.0
              </span>
            </div>
            <input
              type="range"
              min="5.0"
              max="9.9"
              step="0.1"
              value={sandboxProfile.cgpa}
              onChange={(e) => handleSliderChange('cgpa', parseFloat(e.target.value))}
            />
          </div>

          {/* DSA Solved Problems */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>DSA Problems (LeetCode/GFG)</span>
              <span style={{ color: '#818cf8', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {sandboxProfile.dsa_problems} Problems
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="600"
              step="10"
              value={sandboxProfile.dsa_problems}
              onChange={(e) => handleSliderChange('dsa_problems', parseInt(e.target.value))}
            />
          </div>

          {/* Internships Count */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Completed Tech Internships</span>
              <span style={{ color: '#f59e0b', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {sandboxProfile.internships} Internships
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="4"
              step="1"
              value={sandboxProfile.internships}
              onChange={(e) => handleSliderChange('internships', parseInt(e.target.value))}
            />
          </div>

          {/* GitHub Repositories */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Active GitHub Repositories</span>
              <span style={{ color: '#38bdf8', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {sandboxProfile.github_repos} Repos
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="25"
              step="1"
              value={sandboxProfile.github_repos}
              onChange={(e) => handleSliderChange('github_repos', parseInt(e.target.value))}
            />
          </div>

          {/* Project Complexity Rating */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Project Complexity Level</span>
              <span style={{ color: '#a5b4fc', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {sandboxProfile.project_complexity} / 10.0
              </span>
            </div>
            <input
              type="range"
              min="1.0"
              max="10.0"
              step="0.5"
              value={sandboxProfile.project_complexity}
              onChange={(e) => handleSliderChange('project_complexity', parseFloat(e.target.value))}
            />
          </div>

        </div>

        {/* Right Column: Dynamic Skill Grid Toggles */}
        <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>
              Skill Acquisition Matrix ({sandboxProfile.skills.length} active)
            </h3>
          </div>

          {/* Category Filter Pills */}
          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginBottom: '16px' }}>
            {categories.map(cat => (
              <button
                key={cat}
                onClick={() => setActiveCategory(cat)}
                style={{
                  background: activeCategory === cat ? '#6366f1' : 'rgba(255, 255, 255, 0.05)',
                  border: 'none',
                  color: activeCategory === cat ? '#ffffff' : '#94a3b8',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  fontSize: '11px',
                  fontWeight: 600
                }}
              >
                {cat}
              </button>
            ))}
          </div>

          {/* Skill Checkbox Tiles */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
            gap: '8px',
            maxHeight: '440px',
            overflowY: 'auto',
            paddingRight: '6px'
          }}>
            {filteredSkills.map(skill => {
              const isChecked = sandboxProfile.skills.includes(skill.id);

              return (
                <div
                  key={skill.id}
                  onClick={() => toggleSkill(skill.id)}
                  style={{
                    background: isChecked 
                      ? 'linear-gradient(135deg, rgba(99, 102, 241, 0.25), rgba(6, 182, 212, 0.15))'
                      : 'rgba(15, 23, 42, 0.5)',
                    border: `1px solid ${isChecked ? '#6366f1' : 'rgba(255, 255, 255, 0.08)'}`,
                    padding: '10px 12px',
                    borderRadius: '10px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '8px',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <div style={{ overflow: 'hidden' }}>
                    <div style={{
                      fontSize: '12px',
                      fontWeight: 600,
                      color: isChecked ? '#ffffff' : '#94a3b8',
                      whiteSpace: 'nowrap',
                      textOverflow: 'ellipsis',
                      overflow: 'hidden'
                    }}>
                      {skill.label}
                    </div>
                    <span style={{ fontSize: '10px', color: '#64748b' }}>
                      {skill.category}
                    </span>
                  </div>

                  <div style={{
                    width: '18px',
                    height: '18px',
                    borderRadius: '5px',
                    background: isChecked ? '#6366f1' : 'rgba(255, 255, 255, 0.08)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    {isChecked && <Check size={12} color="#ffffff" />}
                  </div>
                </div>
              );
            })}
          </div>

        </div>

      </div>

    </div>
  );
}
