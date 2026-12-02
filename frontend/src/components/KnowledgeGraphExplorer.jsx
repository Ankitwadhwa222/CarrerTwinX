import React, { useState } from 'react';
import { 
  Network, Lock, CheckCircle2, ChevronRight, 
  Layers, Clock, TrendingUp, Info, Zap, ArrowRight, 
  Search, PlusCircle, ExternalLink, BookOpen 
} from 'lucide-react';
import CustomSkillModal from './CustomSkillModal';

export default function KnowledgeGraphExplorer({ 
  knowledgeGraph, 
  profile, 
  onQuickAddSkill,
  onSkillCreated 
}) {
  const [selectedSkillId, setSelectedSkillId] = useState('spring_boot');
  const [filterCategory, setFilterCategory] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [isCustomSkillModalOpen, setIsCustomSkillModalOpen] = useState(false);

  const skills = knowledgeGraph?.skills || [];
  const dependencies = knowledgeGraph?.dependencies || [];
  const userSkills = new Set(profile.skills || []);

  // Dynamically extract categories from all active skills in database
  const categories = ['All', ...Array.from(new Set(skills.map(s => s.category).filter(Boolean)))];

  // Helper to determine node state: acquired | unlocked | locked
  const getNodeState = (skillId) => {
    if (userSkills.has(skillId)) return 'acquired';
    const prereqs = dependencies.filter(d => d.target === skillId).map(d => d.source);
    const isUnlocked = prereqs.every(p => userSkills.has(p));
    return isUnlocked ? 'unlocked' : 'locked';
  };

  const selectedSkill = skills.find(s => s.id === selectedSkillId) || skills[0];
  const directPrereqs = dependencies
    .filter(d => d.target === selectedSkill?.id)
    .map(d => skills.find(s => s.id === d.source))
    .filter(Boolean);

  const downstreamUnlocks = dependencies
    .filter(d => d.source === selectedSkill?.id)
    .map(d => skills.find(s => s.id === d.target))
    .filter(Boolean);

  const filteredSkills = skills.filter(s => {
    const matchesCat = filterCategory === 'All' || s.category === filterCategory;
    const matchesSearch = !searchQuery.trim() || 
      s.label.toLowerCase().includes(searchQuery.toLowerCase()) || 
      s.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (s.description && s.description.toLowerCase().includes(searchQuery.toLowerCase()));
    return matchesCat && matchesSearch;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header & Dynamic Search / Add Controls */}
      <div className="glass-card" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Network size={22} color="#06b6d4" />
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Seeded Career Skill Graph
            </h2>
          </div>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '4px' }}>
            Explore the current prerequisite graph and add custom skills. Demand weights, preparation hours, and resource links are prototype data and have not been independently verified.
          </p>
        </div>

        {/* Action: Add Custom Skill Button */}
        <button
          onClick={() => setIsCustomSkillModalOpen(true)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'linear-gradient(135deg, rgba(6, 182, 212, 0.2), rgba(99, 102, 241, 0.2))',
            border: '1px solid rgba(6, 182, 212, 0.4)',
            color: '#38bdf8',
            padding: '10px 16px',
            borderRadius: '10px',
            fontSize: '13px',
            fontWeight: 700,
            cursor: 'pointer',
            boxShadow: '0 0 15px rgba(6, 182, 212, 0.25)'
          }}
        >
          <PlusCircle size={16} />
          <span>+ Add Custom Skill</span>
        </button>
      </div>

      {/* Search & Category Filter Bar */}
      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
        {/* Live Search Input */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          background: 'rgba(15, 23, 42, 0.8)',
          border: '1px solid rgba(255, 255, 255, 0.12)',
          borderRadius: '10px',
          padding: '0 14px',
          flex: 1,
          maxWidth: '380px'
        }}>
          <Search size={16} color="#64748b" />
          <input
            type="text"
            placeholder="Search skills, frameworks, or concepts..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              width: '100%',
              background: 'transparent',
              border: 'none',
              color: '#ffffff',
              padding: '10px 0',
              fontSize: '13px',
              outline: 'none'
            }}
          />
        </div>

        {/* Category Pills */}
        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
          {categories.map(cat => (
            <button
              key={cat}
              onClick={() => setFilterCategory(cat)}
              style={{
                background: filterCategory === cat ? '#06b6d4' : 'rgba(255, 255, 255, 0.05)',
                border: 'none',
                color: filterCategory === cat ? '#070a12' : '#94a3b8',
                padding: '8px 12px',
                borderRadius: '8px',
                fontSize: '12px',
                fontWeight: 700
              }}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Main Graph Grid: Node Map + Selected Node Inspector */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(380px, 1.5fr) minmax(300px, 1fr)',
        gap: '24px'
      }}>
        
        {/* Left Column: Interactive Knowledge Graph Nodes Grid */}
        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
            <span style={{ fontSize: '13px', fontWeight: 600, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Database Nodes ({filteredSkills.length})
            </span>
            <div style={{ display: 'flex', gap: '14px', fontSize: '11px', color: '#94a3b8' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981' }} />
                Acquired
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#6366f1' }} />
                Unlocked
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#64748b' }} />
                Locked
              </span>
            </div>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
            gap: '12px'
          }}>
            {filteredSkills.map(skill => {
              const state = getNodeState(skill.id);
              const isSelected = selectedSkill?.id === skill.id;

              return (
                <div
                  key={skill.id}
                  onClick={() => setSelectedSkillId(skill.id)}
                  style={{
                    background: state === 'acquired' 
                      ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(15, 23, 42, 0.8))'
                      : state === 'unlocked'
                      ? 'linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(15, 23, 42, 0.8))'
                      : 'rgba(15, 23, 42, 0.4)',
                    border: `1px solid ${
                      isSelected 
                        ? '#06b6d4' 
                        : state === 'acquired' 
                        ? 'rgba(16, 185, 129, 0.4)' 
                        : state === 'unlocked'
                        ? 'rgba(99, 102, 241, 0.35)'
                        : 'rgba(255, 255, 255, 0.06)'
                    }`,
                    padding: '14px',
                    borderRadius: '12px',
                    cursor: 'pointer',
                    position: 'relative',
                    transition: 'all 0.2s ease',
                    boxShadow: isSelected ? '0 0 15px rgba(6, 182, 212, 0.3)' : 'none'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <span style={{
                      fontSize: '10px',
                      fontWeight: 700,
                      textTransform: 'uppercase',
                      color: state === 'acquired' ? '#34d399' : state === 'unlocked' ? '#818cf8' : '#64748b'
                    }}>
                      {skill.category}
                    </span>
                    {state === 'acquired' ? (
                      <CheckCircle2 size={14} color="#10b981" />
                    ) : state === 'locked' ? (
                      <Lock size={12} color="#64748b" />
                    ) : (
                      <Zap size={14} color="#6366f1" />
                    )}
                  </div>

                  <div style={{ fontSize: '13px', fontWeight: 700, color: '#ffffff', marginTop: '6px' }}>
                    {skill.label}
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#94a3b8', marginTop: '8px' }}>
                    <span>{skill.hours} hrs</span>
                    <span style={{ color: '#38bdf8' }}>Seed demand score: {Math.round(skill.demand * 100)}%</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Node Inspector Drawer */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {selectedSkill && (
            <div className="glass-card" style={{ padding: '24px', position: 'sticky', top: '90px' }}>
              
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                <div>
                  <span style={{ fontSize: '11px', fontWeight: 700, color: '#38bdf8', textTransform: 'uppercase' }}>
                    {selectedSkill.category}
                  </span>
                  <h3 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff', marginTop: '2px' }}>
                    {selectedSkill.label}
                  </h3>
                </div>

                <div style={{
                  padding: '4px 10px',
                  borderRadius: '20px',
                  fontSize: '11px',
                  fontWeight: 700,
                  background: getNodeState(selectedSkill.id) === 'acquired' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(99, 102, 241, 0.2)',
                  color: getNodeState(selectedSkill.id) === 'acquired' ? '#34d399' : '#818cf8'
                }}>
                  {getNodeState(selectedSkill.id).toUpperCase()}
                </div>
              </div>

              <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: 1.6, marginBottom: '20px' }}>
                {selectedSkill.description || 'Core technical capability and architectural standard.'}
              </p>

              {/* Metrics Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '20px' }}>
                <div className="glass-panel" style={{ padding: '10px' }}>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>Estimated Prep Time</span>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: '#ffffff' }}>{selectedSkill.hours} Hours</div>
                </div>
                <div className="glass-panel" style={{ padding: '10px' }}>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>Seed Demand Score</span>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: '#38bdf8' }}>{Math.round(selectedSkill.demand * 100)}%</div>
                </div>
                <div className="glass-panel" style={{ padding: '10px' }}>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>Prototype Model Weight</span>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: '#34d399' }}>{Math.round(selectedSkill.tier1_weight * 100)}%</div>
                </div>
                <div className="glass-panel" style={{ padding: '10px' }}>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>Relative Difficulty</span>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: '#f59e0b' }}>Level {selectedSkill.difficulty} / 5</div>
                </div>
              </div>

              {/* Seeded resource links */}
              {selectedSkill.resources && selectedSkill.resources.length > 0 && (
                <div style={{ marginBottom: '18px' }}>
                  <span style={{ fontSize: '12px', fontWeight: 700, color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                    <BookOpen size={14} color="#06b6d4" />
                    <span>Resource Links (Not Independently Verified):</span>
                  </span>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {selectedSkill.resources.map((res, rIdx) => (
                      <a
                        key={rIdx}
                        href={res.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        style={{
                          padding: '8px 12px',
                          background: 'rgba(6, 182, 212, 0.08)',
                          border: '1px solid rgba(6, 182, 212, 0.2)',
                          borderRadius: '8px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          color: '#38bdf8',
                          fontSize: '12px',
                          textDecoration: 'none',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <span>{res.title}</span>
                        <ExternalLink size={12} />
                      </a>
                    ))}
                  </div>
                </div>
              )}

              {/* Direct Prerequisites Section */}
              <div style={{ marginBottom: '18px' }}>
                <span style={{ fontSize: '12px', fontWeight: 700, color: '#e2e8f0', display: 'block', marginBottom: '8px' }}>
                  Direct Prerequisites:
                </span>
                {directPrereqs.length > 0 ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {directPrereqs.map(p => (
                      <div key={p.id} style={{
                        padding: '8px 12px',
                        background: 'rgba(255, 255, 255, 0.03)',
                        borderRadius: '8px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        fontSize: '12px'
                      }}>
                        <span style={{ color: '#ffffff' }}>{p.label}</span>
                        {userSkills.has(p.id) ? (
                          <span style={{ color: '#34d399', fontSize: '11px', fontWeight: 600 }}>✓ Completed</span>
                        ) : (
                          <span style={{ color: '#f43f5e', fontSize: '11px', fontWeight: 600 }}>Missing Prereq</span>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>None (Foundational Entry Skill)</span>
                )}
              </div>

              {/* Downstream Unlocks Section */}
              <div style={{ marginBottom: '24px' }}>
                <span style={{ fontSize: '12px', fontWeight: 700, color: '#e2e8f0', display: 'block', marginBottom: '8px' }}>
                  Unlocks Downstream Skills:
                </span>
                {downstreamUnlocks.length > 0 ? (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                    {downstreamUnlocks.map(u => (
                      <span key={u.id} style={{
                        background: 'rgba(6, 182, 212, 0.1)',
                        border: '1px solid rgba(6, 182, 212, 0.3)',
                        color: '#38bdf8',
                        padding: '4px 8px',
                        borderRadius: '6px',
                        fontSize: '11px'
                      }}>
                        {u.label}
                      </span>
                    ))}
                  </div>
                ) : (
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>Terminal Specialization Node</span>
                )}
              </div>

              {/* Action Button */}
              {!userSkills.has(selectedSkill.id) && (
                <button
                  onClick={() => onQuickAddSkill(selectedSkill.id)}
                  style={{
                    width: '100%',
                    background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                    border: 'none',
                    color: '#ffffff',
                    padding: '12px',
                    borderRadius: '10px',
                    fontSize: '13px',
                    fontWeight: 700,
                    boxShadow: '0 0 15px rgba(6, 182, 212, 0.3)'
                  }}
                >
                  + Add {selectedSkill.label} to Digital Twin
                </button>
              )}

            </div>
          )}
        </div>

      </div>

      {/* Dynamic Custom Skill Modal */}
      <CustomSkillModal
        isOpen={isCustomSkillModalOpen}
        onClose={() => setIsCustomSkillModalOpen(false)}
        existingSkills={skills}
        onSkillCreated={onSkillCreated}
      />

    </div>
  );
}
