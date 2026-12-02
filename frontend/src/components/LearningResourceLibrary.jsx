import React, { useEffect, useState } from 'react';
import { BookOpen, ExternalLink, Search } from 'lucide-react';
import { fetchKnowledgeGraph, fetchLearningResources } from '../api';

const cardStyle = {
  background: 'rgba(15, 23, 42, 0.72)',
  border: '1px solid rgba(148, 163, 184, 0.16)',
  borderRadius: '14px',
  padding: '18px'
};

export default function LearningResourceLibrary() {
  const [query, setQuery] = useState('');
  const [skillId, setSkillId] = useState('');
  const [resourceType, setResourceType] = useState('');
  const [skills, setSkills] = useState([]);
  const [resources, setResources] = useState([]);
  const [catalogNote, setCatalogNote] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    fetchKnowledgeGraph()
      .then((result) => {
        if (active) setSkills(result.skills || []);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message || 'Could not load skills.');
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    const timeout = setTimeout(async () => {
      setLoading(true);
      setError('');
      try {
        const result = await fetchLearningResources({
          query,
          skillId,
          type: resourceType
        });
        if (active) {
          setResources(result.resources || []);
          setCatalogNote(result.catalog_note || '');
        }
      } catch (loadError) {
        if (active) {
          setResources([]);
          setError(loadError.message || 'Could not load learning resources.');
        }
      } finally {
        if (active) setLoading(false);
      }
    }, 200);
    return () => {
      active = false;
      clearTimeout(timeout);
    };
  }, [query, skillId, resourceType]);

  return (
    <section style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <header className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <BookOpen size={24} color="#38bdf8" />
          <div>
            <h2 style={{ color: '#fff', fontSize: '20px', fontWeight: 800, margin: 0 }}>
              Learning Resource Library
            </h2>
            <p style={{ color: '#94a3b8', fontSize: '13px', margin: '5px 0 0' }}>
              Search curated links associated with the seeded skill graph. CareerTwinX links to sources; it does not copy their content.
            </p>
          </div>
        </div>
      </header>

      <div className="glass-card" style={{ ...cardStyle, display: 'grid', gridTemplateColumns: 'minmax(220px, 2fr) minmax(180px, 1fr) minmax(150px, 1fr)', gap: '12px' }}>
        <label style={{ position: 'relative' }}>
          <Search size={16} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
          <input
            aria-label="Search learning resources"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search title, skill, or source"
            maxLength={100}
            style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px 10px 36px', borderRadius: '9px', border: '1px solid rgba(148,163,184,.25)', background: '#0f172a', color: '#e2e8f0' }}
          />
        </label>
        <select
          aria-label="Filter by skill"
          value={skillId}
          onChange={(event) => setSkillId(event.target.value)}
          style={{ padding: '10px', borderRadius: '9px', border: '1px solid rgba(148,163,184,.25)', background: '#0f172a', color: '#e2e8f0' }}
        >
          <option value="">All skills</option>
          {skills.map((skill) => <option key={skill.id} value={skill.id}>{skill.label}</option>)}
        </select>
        <select
          aria-label="Filter by resource type"
          value={resourceType}
          onChange={(event) => setResourceType(event.target.value)}
          style={{ padding: '10px', borderRadius: '9px', border: '1px solid rgba(148,163,184,.25)', background: '#0f172a', color: '#e2e8f0' }}
        >
          <option value="">All resource types</option>
          {['docs', 'course', 'practice', 'tutorial', 'articles'].map((type) => (
            <option key={type} value={type}>{type[0].toUpperCase() + type.slice(1)}</option>
          ))}
        </select>
      </div>

      {catalogNote && (
        <p role="note" style={{ color: '#94a3b8', fontSize: '12px', margin: 0 }}>{catalogNote}</p>
      )}
      {error && (
        <p role="alert" style={{ ...cardStyle, color: '#fca5a5', margin: 0 }}>
          Learning resources unavailable: {error}
        </p>
      )}
      {loading && <p role="status" style={{ color: '#94a3b8' }}>Searching the catalog…</p>}
      {!loading && !error && resources.length === 0 && (
        <p role="status" style={{ ...cardStyle, color: '#94a3b8' }}>No matching learning links were found.</p>
      )}
      {!loading && resources.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '12px' }}>
          {resources.map((resource) => (
            <article key={`${resource.id}:${resource.skill.id}`} className="glass-card" style={cardStyle}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', alignItems: 'flex-start' }}>
                <h3 style={{ color: '#f8fafc', fontSize: '15px', margin: 0 }}>{resource.title}</h3>
                <span style={{ color: '#67e8f9', fontSize: '11px', whiteSpace: 'nowrap' }}>{resource.type}</span>
              </div>
              <p style={{ color: '#94a3b8', fontSize: '12px', margin: '10px 0' }}>
                {resource.skill.label} · {resource.source_domain}
              </p>
              <a href={resource.url} target="_blank" rel="noopener noreferrer" style={{ color: '#38bdf8', fontSize: '12px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                Open source resource <ExternalLink size={13} />
              </a>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
