import React, { useState, useEffect } from 'react';
import { 
  Compass, Clock, Square,
  ArrowRight, Sparkles, TrendingUp, CheckCircle,
  ExternalLink, BookOpen, Code, Video 
} from 'lucide-react';
import {
  optimizePath,
  fetchRoles,
  fetchProgressEvents,
  recordProgressEvent,
  deleteProgressEvent,
  deleteAllProgressEvents
} from '../api';

const getMilestoneKey = (milestone) => `${milestone.type || 'skill'}:${milestone.milestone_id}`;

export default function RoadmapOptimizer({ 
  profile, 
  selectedTargetRole,
  user,
  csrfToken
}) {
  const [targetRole, setTargetRole] = useState(selectedTargetRole || 'Backend Systems Engineer');
  const [availableRoles, setAvailableRoles] = useState([]);
  const [timelineMonths, setTimelineMonths] = useState(4);
  const [dailyHours, setDailyHours] = useState(2.5);
  const [roadmapData, setRoadmapData] = useState(null);
  const [roadmapError, setRoadmapError] = useState('');
  const [loading, setLoading] = useState(false);
  const [completedMilestones, setCompletedMilestones] = useState(new Set());
  const [progressError, setProgressError] = useState('');
  const [savingMilestoneKey, setSavingMilestoneKey] = useState(null);
  const [evidenceDrafts, setEvidenceDrafts] = useState({});
  const [progressEvents, setProgressEvents] = useState([]);

  const loadProgressEvents = async (active = true) => {
    if (!user) {
      setProgressEvents([]);
      setCompletedMilestones(new Set());
      return;
    }
    try {
      const { events } = await fetchProgressEvents();
      if (!active) return;
      setProgressEvents(events);
      const latestByMilestone = new Map();
      events.forEach((event) => {
        const key = `${event.milestone_type}:${event.milestone_id}`;
        if (!latestByMilestone.has(key)) latestByMilestone.set(key, event.status);
      });
      setCompletedMilestones(new Set(
        [...latestByMilestone.entries()]
          .filter(([, status]) => status === 'user_reported')
          .map(([key]) => key)
      ));
      setProgressError('');
    } catch (error) {
      if (active) setProgressError(error.message || 'Could not load saved progress.');
    }
  };

  useEffect(() => {
    let active = true;
    if (!user) {
      setCompletedMilestones(new Set());
      setProgressEvents([]);
      setProgressError('');
      return () => { active = false; };
    }
    loadProgressEvents(active);

    return () => { active = false; };
  }, [user?.id]);

  // Sync selectedTargetRole prop if changed externally
  useEffect(() => {
    if (selectedTargetRole) {
      setTargetRole(selectedTargetRole);
    }
  }, [selectedTargetRole]);

  // Load dynamic roles from database
  useEffect(() => {
    async function loadRoles() {
      try {
        const res = await fetchRoles();
        if (res.roles && res.roles.length > 0) {
          setAvailableRoles(res.roles);
        }
      } catch (err) {
        console.error("Failed to load roles:", err);
      }
    }
    loadRoles();
  }, []);

  const fetchRoadmap = async () => {
    setLoading(true);
    setRoadmapError('');
    try {
      const completedSkillIds = [...completedMilestones]
        .filter((key) => key.startsWith('skill:'))
        .map((key) => key.slice('skill:'.length));
      const res = await optimizePath(
        profile,
        targetRole,
        timelineMonths,
        dailyHours,
        completedSkillIds
      );
      if (res.roadmap) {
        setRoadmapData(res.roadmap);
      }
    } catch (err) {
      console.error("Failed to optimize roadmap:", err);
      setRoadmapError(err.message || 'Could not build the learning plan.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRoadmap();
  }, [targetRole, timelineMonths, dailyHours, profile, completedMilestones]);

  const handleToggleMilestone = async (milestone, e) => {
    // Prevent toggling if clicked on a resource link
    if (e.target.closest('a, textarea, input') || savingMilestoneKey) return;

    const key = getMilestoneKey(milestone);
    const isCompleted = completedMilestones.has(key);
    const newSet = new Set(completedMilestones);
    if (isCompleted) newSet.delete(key);
    else newSet.add(key);

    setSavingMilestoneKey(key);
    setProgressError('');
    try {
      if (user) {
        await recordProgressEvent(csrfToken, {
          milestone_id: milestone.milestone_id,
          milestone_type: milestone.type || 'skill',
          status: isCompleted ? 'withdrawn' : 'user_reported',
          evidence_text: isCompleted ? null : evidenceDrafts[key]?.trim() || null
        });
      }
      setCompletedMilestones(newSet);
      if (user) await loadProgressEvents(true);
      if (!isCompleted) {
        setEvidenceDrafts((current) => {
          const next = { ...current };
          delete next[key];
          return next;
        });
      }

    } catch (err) {
      setProgressError(err.message || 'Could not save this progress report.');
    } finally {
      setSavingMilestoneKey(null);
    }
  };

  const handleDeleteProgressEvent = async (eventId) => {
    if (!csrfToken) return;
    setProgressError('');
    try {
      await deleteProgressEvent(csrfToken, eventId);
      await loadProgressEvents(true);
    } catch (error) {
      setProgressError(error.message || 'Could not delete progress event.');
    }
  };

  const handleDeleteAllProgressEvents = async () => {
    if (!csrfToken || progressEvents.length === 0) return;
    if (!window.confirm(
      'Delete all saved progress reports for this account? This cannot be undone.'
    )) return;
    setProgressError('');
    try {
      await deleteAllProgressEvents(csrfToken);
      await loadProgressEvents(true);
    } catch (error) {
      setProgressError(error.message || 'Could not delete progress history.');
    }
  };

  const totalBudget = Math.round(timelineMonths * 30 * dailyHours);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Constraints & Target Controls */}
      <div className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '20px' }}>
          <Compass size={22} color="#6366f1" />
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Prototype Study Roadmap Builder
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8' }}>
              Suggests prerequisite-aware skill milestones within your study-hour budget. Role requirements, effort estimates, and resource links are curated and have not been independently validated.
            </p>
          </div>
        </div>
        <p style={{ fontSize: '12px', color: '#fcd34d', margin: '14px 0 0', lineHeight: 1.5 }}>
          {user
            ? 'Signed-in checkmarks are saved as self-reported progress events; they are not independently verified.'
            : 'Milestone checkmarks are session-only until you sign in. They do not verify completion.'}
          {' '}Reports change the remaining learning plan, not your saved profile.
        </p>
        {progressError && (
          <p role="alert" style={{ fontSize: '12px', color: '#fca5a5', margin: '12px 0 0' }}>
            {progressError}
          </p>
        )}
        {roadmapError && (
          <p role="alert" style={{ fontSize: '12px', color: '#fca5a5', margin: '12px 0 0' }}>
            {roadmapError}
          </p>
        )}

        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
          gap: '20px'
        }}>
          {/* Dynamic Target Role Selector */}
          <div>
            <label style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'block', marginBottom: '6px' }}>
              Target Engineering Role
            </label>
            <select
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              style={{
                width: '100%',
                background: 'rgba(15, 23, 42, 0.8)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                color: '#ffffff',
                padding: '10px 14px',
                borderRadius: '10px',
                fontSize: '13px',
                fontWeight: 600,
                outline: 'none'
              }}
            >
              {availableRoles.length > 0 ? (
                availableRoles.map(r => (
                  <option key={r.id} value={r.title}>{r.title} (₹{r.base_salary_min}-{r.base_salary_max} LPA)</option>
                ))
              ) : (
                <>
                  <option value="Backend Systems Engineer">Backend Systems Engineer</option>
                  <option value="Modern Full-Stack Engineer">Modern Full-Stack Engineer</option>
                  <option value="AI / ML & GenAI Engineer">AI / ML & GenAI Engineer</option>
                  <option value="DevOps & Cloud Architect">DevOps & Cloud Architect</option>
                </>
              )}
            </select>
          </div>

          {/* Timeline Months Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Preparation Timeline</span>
              <span style={{ color: '#818cf8', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {timelineMonths} Months
              </span>
            </div>
            <input
              type="range"
              min="1"
              max="8"
              step="1"
              value={timelineMonths}
              onChange={(e) => setTimelineMonths(parseInt(e.target.value))}
            />
          </div>

          {/* Daily Study Hours Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '6px' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Daily Effort Budget</span>
              <span style={{ color: '#38bdf8', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                {dailyHours} Hours/Day
              </span>
            </div>
            <input
              type="range"
              min="1.0"
              max="6.0"
              step="0.5"
              value={dailyHours}
              onChange={(e) => setDailyHours(parseFloat(e.target.value))}
            />
          </div>

          {/* Calculated Budget Info Card */}
          <div className="glass-panel" style={{ padding: '10px 16px', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
            <span style={{ fontSize: '11px', color: '#64748b' }}>Total Available Study Hours</span>
            <div style={{ fontSize: '18px', fontWeight: 800, color: '#34d399', fontFamily: 'JetBrains Mono' }}>
              {totalBudget} Hours
            </div>
          </div>

        </div>
      </div>

      {user && (
        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', marginBottom: '14px' }}>
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 800, color: '#ffffff', margin: 0 }}>
                Saved Progress History
              </h3>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0 0' }}>
                Account-scoped self-reports. Deleting an event permanently removes it from this account.
              </p>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '11px', color: '#38bdf8', fontWeight: 700 }}>
                {progressEvents.length} event{progressEvents.length === 1 ? '' : 's'}
              </span>
              {progressEvents.length > 0 && (
                <button
                  type="button"
                  onClick={handleDeleteAllProgressEvents}
                  style={{
                    border: '1px solid rgba(244, 63, 94, 0.35)',
                    background: 'rgba(244, 63, 94, 0.08)',
                    color: '#fca5a5',
                    borderRadius: '7px',
                    padding: '6px 8px',
                    fontSize: '10px',
                    cursor: 'pointer'
                  }}
                >
                  Delete all
                </button>
              )}
            </div>
          </div>

          {progressEvents.length === 0 ? (
            <p style={{ fontSize: '12px', color: '#64748b', margin: 0 }}>
              No saved progress reports yet.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '280px', overflowY: 'auto' }}>
              {progressEvents.map((event) => (
                <div
                  key={event.id}
                  style={{
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    background: 'rgba(15, 23, 42, 0.55)',
                    borderRadius: '10px',
                    padding: '12px',
                    display: 'flex',
                    alignItems: 'flex-start',
                    justifyContent: 'space-between',
                    gap: '12px'
                  }}
                >
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
                      <strong style={{ color: event.status === 'user_reported' ? '#34d399' : '#fca5a5', fontSize: '12px' }}>
                        {event.status === 'user_reported' ? 'Self-reported complete' : 'Report withdrawn'}
                      </strong>
                      <span style={{ color: '#64748b', fontSize: '10px' }}>
                        {new Date(event.occurred_at * 1000).toLocaleString()}
                      </span>
                    </div>
                    <div style={{ color: '#cbd5e1', fontSize: '12px', marginTop: '5px', overflowWrap: 'anywhere' }}>
                      {event.milestone_id}
                    </div>
                    {event.evidence?.text && (
                      <p style={{ color: '#94a3b8', fontSize: '11px', margin: '6px 0 0', lineHeight: 1.45 }}>
                        Evidence: {event.evidence.text}
                      </p>
                    )}
                    {event.candidate_profile_id && (
                      <p style={{ color: '#64748b', fontSize: '10px', margin: '5px 0 0', overflowWrap: 'anywhere' }}>
                        Profile: {event.candidate_profile_id}
                      </p>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={(clickEvent) => {
                      clickEvent.stopPropagation();
                      handleDeleteProgressEvent(event.id);
                    }}
                    aria-label={`Delete progress event ${event.milestone_id}`}
                    style={{
                      border: '1px solid rgba(244, 63, 94, 0.35)',
                      background: 'rgba(244, 63, 94, 0.08)',
                      color: '#fca5a5',
                      borderRadius: '7px',
                      padding: '6px 8px',
                      fontSize: '10px',
                      cursor: 'pointer',
                      flexShrink: 0
                    }}
                  >
                    Delete
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {roadmapData && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px'
        }}>
          <div className="glass-card" style={{ padding: '16px 20px' }}>
            <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Skill coverage</span>
            <div style={{ fontSize: '24px', fontWeight: 800, color: '#38bdf8', fontFamily: 'Outfit' }}>
              {roadmapData.completed_skill_count} / {roadmapData.target_skill_count}
            </div>
          </div>

          <div className="glass-card" style={{ padding: '16px 20px' }}>
            <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Learning plan hours</span>
            <div style={{ fontSize: '24px', fontWeight: 800, color: '#38bdf8', fontFamily: 'Outfit' }}>
              {roadmapData.constraints.hours_utilized} / {roadmapData.constraints.total_budget_hours} hrs
            </div>
          </div>
        </div>
      )}

      {/* Sequential Phases & Milestones List */}
      {roadmapData && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {roadmapData.phases?.length === 0 && (
            <div className="glass-card" style={{ padding: '20px', color: '#cbd5e1' }}>
              {roadmapData.remaining_skill_count === 0
                ? 'Your profile and reported progress cover the current role skill requirements.'
                : 'No additional prerequisite chain fits the selected study-hour budget.'}
            </div>
          )}
          {(roadmapData.phases || []).map((phase, pIdx) => (
            <div key={phase.phase_number} className="glass-card" style={{ padding: '24px' }}>
              
              {/* Phase Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '8px',
                    background: 'linear-gradient(135deg, #6366f1, #06b6d4)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 800,
                    fontSize: '14px'
                  }}>
                    {phase.phase_number}
                  </div>
                  <div>
                    <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>
                      {phase.phase_title}
                    </h3>
                    <span style={{ fontSize: '12px', color: '#94a3b8' }}>
                      Planned effort: {phase.hours_budget} hours
                    </span>
                  </div>
                </div>

                <span style={{
                  fontSize: '11px',
                  fontWeight: 700,
                  color: '#06b6d4',
                  background: 'rgba(6, 182, 212, 0.15)',
                  padding: '4px 10px',
                  borderRadius: '20px'
                }}>
                  Sprint {pIdx + 1}
                </span>
              </div>

              {/* Milestones in this phase */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {phase.milestones.map((m) => {
                  const key = getMilestoneKey(m);
                  const isDone = completedMilestones.has(key);
                  const isSaving = savingMilestoneKey === key;

                  return (
                    <div
                      key={m.milestone_id}
                      onClick={(e) => handleToggleMilestone(m, e)}
                      style={{
                        background: isDone 
                          ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(15, 23, 42, 0.7))'
                          : 'rgba(15, 23, 42, 0.6)',
                        border: `1px solid ${isDone ? 'rgba(16, 185, 129, 0.4)' : 'rgba(255, 255, 255, 0.08)'}`,
                        padding: '16px',
                        borderRadius: '12px',
                        cursor: isSaving ? 'wait' : 'pointer',
                        opacity: isSaving ? 0.7 : 1,
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '10px',
                        transition: 'all 0.2s ease'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '16px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                          {isDone ? (
                            <CheckCircle size={22} color="#10b981" />
                          ) : (
                            <Square size={22} color="#64748b" />
                          )}
                          <div>
                            <div style={{
                              fontSize: '14px',
                              fontWeight: 700,
                              color: isDone ? '#34d399' : '#ffffff',
                              textDecoration: isDone ? 'line-through' : 'none'
                            }}>
                              {m.title}
                            </div>
                            <div style={{ display: 'flex', gap: '12px', fontSize: '11px', color: '#94a3b8', marginTop: '3px' }}>
                              <span>Category: {m.category}</span>
                              <span>•</span>
                              <span style={{ color: '#38bdf8' }}>Effort: {m.hours} Hours</span>
                              <span>•</span>
                              <span>Cumulative: {m.cumulative_hours} hrs</span>
                            </div>
                          </div>
                        </div>

                      </div>

                      {user && !isDone && (
                        <label
                          onClick={(event) => event.stopPropagation()}
                          style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}
                        >
                          <span style={{ fontSize: '10px', color: '#94a3b8' }}>
                            Optional self-report evidence (500 characters)
                          </span>
                          <textarea
                            rows={2}
                            maxLength={500}
                            value={evidenceDrafts[key] || ''}
                            onChange={(event) => setEvidenceDrafts((current) => ({
                              ...current,
                              [key]: event.target.value
                            }))}
                            placeholder="Example: Completed 20 practice problems on this topic"
                            style={{
                              width: '100%',
                              resize: 'vertical',
                              background: 'rgba(15, 23, 42, 0.8)',
                              border: '1px solid rgba(255, 255, 255, 0.12)',
                              borderRadius: '8px',
                              color: '#e2e8f0',
                              padding: '8px',
                              fontSize: '11px',
                              fontFamily: 'inherit'
                            }}
                          />
                        </label>
                      )}

                      {/* Curated Dynamic Learning Resources Links */}
                      {m.resources && m.resources.length > 0 && (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', paddingTop: '8px', borderTop: '1px solid rgba(255, 255, 255, 0.05)' }}>
                          <span style={{ fontSize: '10px', color: '#64748b', display: 'flex', alignItems: 'center', gap: '4px' }}>
                            <BookOpen size={11} color="#06b6d4" />
                            Study Material:
                          </span>
                          {m.resources.map((res, rIdx) => (
                            <a
                              key={rIdx}
                              href={res.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              style={{
                                fontSize: '11px',
                                color: '#38bdf8',
                                background: 'rgba(6, 182, 212, 0.08)',
                                border: '1px solid rgba(6, 182, 212, 0.25)',
                                padding: '2px 8px',
                                borderRadius: '4px',
                                textDecoration: 'none',
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px'
                              }}
                            >
                              <span>{res.title}</span>
                              <ExternalLink size={10} />
                            </a>
                          ))}
                        </div>
                      )}

                    </div>
                  );
                })}
              </div>

            </div>
          ))}
        </div>
      )}

    </div>
  );
}
