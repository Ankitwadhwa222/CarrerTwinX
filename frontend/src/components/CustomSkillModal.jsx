import React, { useState } from 'react';
import { 
  PlusCircle, X, AlertCircle, Check, 
  Sparkles, Layers, Clock, TrendingUp, BookOpen, Plus 
} from 'lucide-react';
import { createCustomSkill } from '../api';

export default function CustomSkillModal({ 
  isOpen, 
  onClose, 
  existingSkills, 
  onSkillCreated 
}) {
  const [id, setId] = useState('');
  const [label, setLabel] = useState('');
  const [category, setCategory] = useState('Backend');
  const [isCustomCategory, setIsCustomCategory] = useState(false);
  const [customCategoryName, setCustomCategoryName] = useState('');
  const [difficulty, setDifficulty] = useState(2);
  const [hours, setHours] = useState(35);
  const [demand, setDemand] = useState(0.85);
  const [tier1Weight, setTier1Weight] = useState(0.80);
  const [description, setDescription] = useState('');
  const [prerequisites, setPrerequisites] = useState([]);
  const [resourceTitle, setResourceTitle] = useState('');
  const [resourceUrl, setResourceUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  // Extract categories dynamically from active skills in DB
  const dynamicCategories = Array.from(
    new Set((existingSkills || []).map(s => s.category).filter(Boolean))
  );
  if (dynamicCategories.length === 0) {
    dynamicCategories.push('Languages', 'Backend', 'Frontend', 'DSA & Problem Solving', 'DevOps & Cloud', 'AI / ML');
  }

  const togglePrereq = (pId) => {
    if (prerequisites.includes(pId)) {
      setPrerequisites(prerequisites.filter(x => x !== pId));
    } else {
      setPrerequisites([...prerequisites, pId]);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const finalCategory = isCustomCategory ? customCategoryName.trim() : category;
    
    if (!id.trim() || !label.trim()) {
      setError('Skill Identifier and Title are required.');
      return;
    }
    if (isCustomCategory && !customCategoryName.trim()) {
      setError('Please provide a name for the custom category.');
      return;
    }

    setError('');
    setLoading(true);

    try {
      const resources = [];
      if (resourceTitle.trim() && resourceUrl.trim()) {
        resources.push({ title: resourceTitle.trim(), url: resourceUrl.trim(), type: 'docs' });
      }

      const res = await createCustomSkill({
        id: id.trim().toLowerCase().replace(/\s+/g, '_'),
        label: label.trim(),
        category: finalCategory,
        difficulty: parseInt(difficulty),
        hours: parseInt(hours),
        demand: parseFloat(demand),
        tier1_weight: parseFloat(tier1Weight),
        description: description.trim(),
        prerequisites,
        resources
      });

      if (res.status === 'success') {
        onSkillCreated && onSkillCreated(res.created_skill);
        onClose();
      }
    } catch (err) {
      setError(err.message || 'Failed to create custom skill.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      background: 'rgba(0, 0, 0, 0.85)',
      backdropFilter: 'blur(12px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1100,
      padding: '20px'
    }}>
      <div className="glass-card" style={{
        width: '100%',
        maxWidth: '560px',
        maxHeight: '90vh',
        overflowY: 'auto',
        background: 'rgba(15, 23, 42, 0.98)',
        border: '1px solid rgba(6, 182, 212, 0.35)',
        padding: '32px',
        position: 'relative',
        boxShadow: '0 25px 60px rgba(0, 0, 0, 0.9)'
      }}>
        {/* Close Button */}
        <button
          onClick={onClose}
          style={{
            position: 'absolute',
            top: '20px',
            right: '20px',
            background: 'none',
            border: 'none',
            color: '#94a3b8',
            cursor: 'pointer'
          }}
        >
          <X size={20} />
        </button>

        {/* Modal Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px' }}>
          <div style={{
            width: '40px',
            height: '40px',
            borderRadius: '10px',
            background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            <PlusCircle size={22} color="#ffffff" />
          </div>
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Add Custom Skill to Knowledge Graph
            </h2>
            <p style={{ fontSize: '12px', color: '#94a3b8' }}>
              Dynamically expand the CKG Directed Acyclic Graph with new tech stacks.
            </p>
          </div>
        </div>

        {error && (
          <div style={{
            background: 'rgba(244, 63, 94, 0.15)',
            border: '1px solid rgba(244, 63, 94, 0.3)',
            color: '#fb7185',
            padding: '10px 14px',
            borderRadius: '8px',
            fontSize: '12px',
            marginBottom: '16px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}>
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          
          {/* Skill Title & ID */}
          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '12px' }}>
            <div>
              <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
                Skill Name / Label *
              </label>
              <input
                type="text"
                required
                placeholder="e.g. GraphQL & Apollo"
                value={label}
                onChange={(e) => {
                  setLabel(e.target.value);
                  if (!id) setId(e.target.value.toLowerCase().replace(/[^a-z0-9]/g, '_'));
                }}
                style={{
                  width: '100%',
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  borderRadius: '8px',
                  color: '#ffffff',
                  padding: '10px 12px',
                  fontSize: '13px',
                  outline: 'none'
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
                Unique Identifier *
              </label>
              <input
                type="text"
                required
                placeholder="graphql"
                value={id}
                onChange={(e) => setId(e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, ''))}
                style={{
                  width: '100%',
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  borderRadius: '8px',
                  color: '#38bdf8',
                  fontFamily: 'JetBrains Mono',
                  padding: '10px 12px',
                  fontSize: '13px',
                  outline: 'none'
                }}
              />
            </div>
          </div>

          {/* Category & Hours */}
          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '12px' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600 }}>
                  Technical Category
                </label>
                <button
                  type="button"
                  onClick={() => setIsCustomCategory(!isCustomCategory)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: '#38bdf8',
                    fontSize: '11px',
                    cursor: 'pointer',
                    fontWeight: 600
                  }}
                >
                  {isCustomCategory ? 'Choose Existing' : '+ New Category'}
                </button>
              </div>

              {isCustomCategory ? (
                <input
                  type="text"
                  required
                  placeholder="e.g. Web3 & Smart Contracts"
                  value={customCategoryName}
                  onChange={(e) => setCustomCategoryName(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(15, 23, 42, 0.9)',
                    border: '1px solid #06b6d4',
                    borderRadius: '8px',
                    color: '#ffffff',
                    padding: '10px 12px',
                    fontSize: '13px',
                    outline: 'none'
                  }}
                />
              ) : (
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(15, 23, 42, 0.9)',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '8px',
                    color: '#ffffff',
                    padding: '10px 12px',
                    fontSize: '13px',
                    outline: 'none'
                  }}
                >
                  {dynamicCategories.map(c => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              )}
            </div>

            <div>
              <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
                Est. Prep Time (Hours)
              </label>
              <input
                type="number"
                min="10"
                max="200"
                value={hours}
                onChange={(e) => setHours(e.target.value)}
                style={{
                  width: '100%',
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  borderRadius: '8px',
                  color: '#ffffff',
                  padding: '10px 12px',
                  fontSize: '13px',
                  outline: 'none'
                }}
              />
            </div>
          </div>

          {/* Description */}
          <div>
            <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
              Skill Overview & Concepts
            </label>
            <textarea
              rows={3}
              placeholder="What core concepts does this skill entail? (e.g. Queries, Mutations, Resolvers, Caching)"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              style={{
                width: '100%',
                background: 'rgba(15, 23, 42, 0.8)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                borderRadius: '8px',
                color: '#ffffff',
                padding: '10px 12px',
                fontSize: '13px',
                outline: 'none',
                resize: 'none'
              }}
            />
          </div>

          {/* Direct Prerequisites Selector */}
          <div>
            <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '6px' }}>
              Direct Prerequisite Dependencies (Select from graph):
            </label>
            <div style={{
              maxHeight: '120px',
              overflowY: 'auto',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              borderRadius: '8px',
              padding: '8px',
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '6px',
              background: 'rgba(15, 23, 42, 0.5)'
            }}>
              {(existingSkills || []).map(s => {
                const isSelected = prerequisites.includes(s.id);
                return (
                  <div
                    key={s.id}
                    onClick={() => togglePrereq(s.id)}
                    style={{
                      padding: '6px 8px',
                      borderRadius: '6px',
                      background: isSelected ? 'rgba(6, 182, 212, 0.2)' : 'transparent',
                      border: `1px solid ${isSelected ? '#06b6d4' : 'transparent'}`,
                      fontSize: '11px',
                      color: isSelected ? '#ffffff' : '#94a3b8',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between'
                    }}
                  >
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.label}</span>
                    {isSelected && <Check size={12} color="#06b6d4" />}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Add resource links */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', gap: '10px' }}>
            <div>
              <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
                Resource Title
              </label>
              <input
                type="text"
                placeholder="Official Documentation"
                value={resourceTitle}
                onChange={(e) => setResourceTitle(e.target.value)}
                style={{
                  width: '100%',
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  borderRadius: '8px',
                  color: '#ffffff',
                  padding: '8px 10px',
                  fontSize: '12px',
                  outline: 'none'
                }}
              />
            </div>

            <div>
              <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
                Resource URL
              </label>
              <input
                type="url"
                placeholder="https://graphql.org/learn/"
                value={resourceUrl}
                onChange={(e) => setResourceUrl(e.target.value)}
                style={{
                  width: '100%',
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  borderRadius: '8px',
                  color: '#ffffff',
                  padding: '8px 10px',
                  fontSize: '12px',
                  outline: 'none'
                }}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            style={{
              width: '100%',
              background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
              border: 'none',
              color: '#ffffff',
              padding: '12px',
              borderRadius: '10px',
              fontSize: '13px',
              fontWeight: 700,
              marginTop: '6px',
              boxShadow: '0 0 20px rgba(6, 182, 212, 0.4)',
              cursor: loading ? 'not-allowed' : 'pointer'
            }}
          >
            {loading ? 'Adding Skill to Graph...' : 'Create & Inject into Knowledge Graph'}
          </button>
        </form>

      </div>
    </div>
  );
}
