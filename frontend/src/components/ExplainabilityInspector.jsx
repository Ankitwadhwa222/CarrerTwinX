import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, HelpCircle, TrendingUp, TrendingDown, 
  Sparkles, CheckCircle, ArrowRight, Zap, Target 
} from 'lucide-react';
import { explainTwin } from '../api';

export default function ExplainabilityInspector({ profile, onQuickAddSkill }) {
  const [explanation, setExplanation] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    const fetchExplanation = async () => {
      setLoading(true);
      try {
        const res = await explainTwin(profile);
        if (isMounted && res.explanation) {
          setExplanation(res.explanation);
        }
      } catch (err) {
        console.error("Failed to fetch model sensitivity:", err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchExplanation();
    return () => { isMounted = false; };
  }, [profile]);

  if (loading || !explanation) {
    return (
      <div className="glass-card" style={{ padding: '40px', textAlign: 'center' }}>
        <p style={{ color: '#94a3b8' }}>Calculating prototype model sensitivity estimates...</p>
      </div>
    );
  }

  const { input_sensitivities, sensitive_skills, what_if_scenarios } = explanation;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header Info */}
      <div className="glass-card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <ShieldCheck size={24} color="#10b981" />
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Model Sensitivity Explorer
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '2px' }}>
              One-feature-at-a-time comparisons show how this experimental model score changes when profile inputs are varied. These are not SHAP values, causal effects, or validated placement probabilities.
            </p>
          </div>
        </div>
      </div>

      {/* Feature Contributions Visual Waterfall Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(340px, 1.4fr) minmax(300px, 1fr)',
        gap: '24px'
      }}>
        
        {/* Left Column: Model Sensitivity Bars */}
        <div className="glass-card" style={{ padding: '24px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff', marginBottom: '20px' }}>
            Input Sensitivity (score points)
          </h3>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
            {input_sensitivities.map((feat, idx) => {
              const isPositive = feat.score_delta_points >= 0;
              const absVal = Math.min(40, Math.abs(feat.score_delta_points));
              const barWidth = `${(absVal / 40) * 100}%`;

              return (
                <div key={idx} className="glass-panel" style={{ padding: '14px 16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <div>
                      <span style={{ fontSize: '13px', fontWeight: 700, color: '#ffffff' }}>{feat.feature}</span>
                      <span style={{ fontSize: '11px', color: '#818cf8', marginLeft: '8px', fontFamily: 'JetBrains Mono' }}>
                        [{feat.value}]
                      </span>
                    </div>
                    <span style={{
                      fontSize: '13px',
                      fontWeight: 800,
                      fontFamily: 'JetBrains Mono',
                      color: isPositive ? '#34d399' : '#f43f5e'
                    }}>
                      {isPositive ? `+${feat.score_delta_points}` : feat.score_delta_points} pts
                    </span>
                  </div>

                  {/* Diverging Bar */}
                  <div style={{
                    width: '100%',
                    height: '8px',
                    borderRadius: '4px',
                    background: 'rgba(255, 255, 255, 0.06)',
                    position: 'relative',
                    overflow: 'hidden',
                    margin: '8px 0'
                  }}>
                    <div style={{
                      width: barWidth,
                      height: '100%',
                      borderRadius: '4px',
                      background: isPositive 
                        ? 'linear-gradient(90deg, #10b981, #34d399)' 
                        : 'linear-gradient(90deg, #f43f5e, #fb7185)',
                      transition: 'width 0.6s ease'
                    }} />
                  </div>

                  <p style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                    {feat.insight}
                  </p>
                </div>
              );
            })}
          </div>

          {/* Top Skill Value Drivers */}
          {sensitive_skills && sensitive_skills.length > 0 && (
            <div style={{ marginTop: '24px', paddingTop: '20px', borderTop: '1px solid rgba(255, 255, 255, 0.08)' }}>
              <h4 style={{ fontSize: '14px', fontWeight: 700, color: '#ffffff', marginBottom: '12px' }}>
                Skills with Visible Score Sensitivity
              </h4>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {sensitive_skills.map(s => (
                  <div key={s.skill_id} style={{
                    background: 'rgba(99, 102, 241, 0.15)',
                    border: '1px solid rgba(99, 102, 241, 0.3)',
                    padding: '6px 12px',
                    borderRadius: '8px',
                    fontSize: '12px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}>
                    <span style={{ color: '#ffffff', fontWeight: 600 }}>{s.skill_name}</span>
                    <span style={{ color: '#34d399', fontWeight: 700, fontFamily: 'JetBrains Mono' }}>
                      {s.score_delta_points >= 0 ? '+' : ''}{s.score_delta_points} pts
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: What-if scenarios */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          
          <div className="glass-card" style={{ padding: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
              <Zap size={18} color="#f59e0b" />
              <h3 style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff' }}>
                What-If Scenarios
              </h3>
            </div>
            <p style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
              Ranked by change in the prototype model score. Effort estimates are rough heuristics, not measured ROI.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {what_if_scenarios.map((action, idx) => (
                <div key={idx} className="glass-panel" style={{
                  padding: '14px',
                  borderLeft: '4px solid #6366f1'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#ffffff', maxWidth: '75%' }}>
                      {action.action}
                    </div>
                    <span style={{
                      fontSize: '13px',
                      fontWeight: 800,
                      color: '#34d399',
                      fontFamily: 'JetBrains Mono'
                    }}>
                      +{action.model_score_delta_points} model-score points
                    </span>
                  </div>
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    fontSize: '11px',
                    color: '#94a3b8',
                    marginTop: '8px'
                  }}>
                    <span>Rough effort: {action.effort_hours} hours</span>
                    <span>•</span>
                    <span style={{ color: '#818cf8', fontWeight: 600 }}>Heuristic score gain/hour: {action.score_gain_per_hour}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Interpretation note */}
          <div className="glass-card" style={{ padding: '24px', background: 'rgba(6, 182, 212, 0.05)', borderColor: 'rgba(6, 182, 212, 0.2)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
              <Target size={16} color="#06b6d4" />
              <span style={{ fontSize: '13px', fontWeight: 700, color: '#38bdf8' }}>
                How to Read These Results
              </span>
            </div>
            <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: 1.6 }}>
              These comparisons come from a model trained on synthetic generated records. Changing a profile input does not establish that the real-world outcome would change by the same amount.
            </p>
          </div>

        </div>

      </div>

    </div>
  );
}
