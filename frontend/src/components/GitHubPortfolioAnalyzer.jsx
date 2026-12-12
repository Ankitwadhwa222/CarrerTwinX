import React, { useMemo, useState } from 'react';
import { ExternalLink, Github, Search } from 'lucide-react';
import { fetchGitHubPortfolio } from '../api';
import { getGitHubSkillEvidence } from '../utils/githubSkillEvidence';

function getSkillLabel(skillId, skillsById) {
  const skill = skillsById.get(skillId);
  if (skill?.label) return skill.label;
  return skillId
    .split(/[_-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}

export default function GitHubPortfolioAnalyzer({ profile, knowledgeGraph }) {
  const [username, setUsername] = useState('');
  const [portfolio, setPortfolio] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const skillsById = useMemo(
    () => new Map((knowledgeGraph?.skills || []).map((skill) => [skill.id, skill])),
    [knowledgeGraph?.skills]
  );
  const claimedSkills = useMemo(
    () => [...new Set((profile?.skills || []).filter((skillId) => typeof skillId === 'string'))]
      .map((id) => ({ id, label: getSkillLabel(id, skillsById) })),
    [profile?.skills, skillsById]
  );
  const skillEvidence = useMemo(
    () => getGitHubSkillEvidence(claimedSkills, portfolio?.repositories),
    [claimedSkills, portfolio?.repositories]
  );
  const evidencedSkillCount = skillEvidence.filter(({ evidence }) => evidence.length > 0).length;
  const signalCount = skillEvidence.reduce(
    (total, item) => total + item.evidence.reduce(
      (itemTotal, match) => itemTotal + match.signals.length,
      0
    ),
    0
  );

  const handleAnalyze = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');
    setPortfolio(null);
    try {
      const result = await fetchGitHubPortfolio(username.trim());
      setPortfolio(result);
      setUsername(result.username);
    } catch (requestError) {
      setError(requestError.message || 'Could not load public GitHub repositories.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="github-portfolio-page">
      <header className="glass-card github-portfolio-header">
        <div className="github-portfolio-title">
          <span className="github-portfolio-icon" aria-hidden="true"><Github size={21} /></span>
          <div>
            <h2>Portfolio proof map</h2>
            <p>Connect the skills in your profile to evidence visible in your public GitHub projects.</p>
          </div>
        </div>
        <form className="github-portfolio-search" onSubmit={handleAnalyze}>
          <label htmlFor="github-username">Public GitHub username</label>
          <div className="github-portfolio-search-row">
            <input
              id="github-username"
              autoComplete="username"
              maxLength={39}
              pattern="[A-Za-z0-9]+(-[A-Za-z0-9]+)*"
              placeholder="e.g. octocat"
              required
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
            <button type="submit" disabled={loading || !username.trim()}>
              <Search size={15} />
              {loading ? 'Checking public projects…' : 'Analyze portfolio'}
            </button>
          </div>
          <span>
            Uses GitHub’s free public API without a token. Only public repository metadata is read;
            no repositories are cloned or saved here. GitHub rate limits apply.
          </span>
        </form>
      </header>

      <section className="glass-card github-portfolio-explainer">
        <strong>Evidence, not endorsement</strong>
        <p>
          A repository language, topic, name, or description can support a skill claim, but it does not
          prove proficiency. Missing signals do not mean you lack the skill. Review each match before
          using it in a resume or interview.
        </p>
      </section>

      {error && <p className="github-portfolio-error" role="alert">{error}</p>}

      {!portfolio && !loading && !error && (
        <section className="glass-card github-portfolio-empty">
          <strong>Turn projects into a clearer skills story.</strong>
          <p>Enter a GitHub username to see which of your profile skills have public project signals.</p>
        </section>
      )}

      {portfolio && (
        <>
          <section className="glass-card github-portfolio-summary" aria-label="Portfolio analysis summary">
            <div className="github-portfolio-profile">
              <div>
                <strong>{portfolio.username}</strong>
                <span>Public portfolio scan</span>
              </div>
              <a href={portfolio.profile_url} target="_blank" rel="noopener noreferrer">
                Open GitHub profile <ExternalLink size={13} />
              </a>
            </div>
            <div className="github-portfolio-metrics">
              <div><strong>{portfolio.repositories_returned}</strong><span>public repositories scanned</span></div>
              <div><strong>{evidencedSkillCount} / {claimedSkills.length}</strong><span>profile skills with metadata signals</span></div>
              <div><strong>{signalCount}</strong><span>observable signals to review</span></div>
            </div>
            {portfolio.repositories_returned === portfolio.repository_limit && (
              <p className="github-portfolio-limit-note">
                GitHub returned the {portfolio.repository_limit} most recently pushed repositories; older
                projects may not be included.
              </p>
            )}
          </section>

          {!claimedSkills.length ? (
            <section className="glass-card github-portfolio-empty">
              <strong>Add skills to your profile to create a proof map.</strong>
              <p>Only skills you currently list in CareerTwinX are compared in this report.</p>
            </section>
          ) : (
            <section className="github-skill-evidence-list" aria-label="Skill evidence results">
              {skillEvidence.map(({ skill, evidence }) => (
                <details
                  className="glass-card github-skill-evidence"
                  key={skill.id}
                  open={evidence.length > 0}
                >
                  <summary>
                    <span>
                      <strong>{skill.label}</strong>
                      <small>{evidence.length ? `${evidence.length} matching project${evidence.length === 1 ? '' : 's'}` : 'No public metadata signal found'}</small>
                    </span>
                    <span className={`github-skill-evidence-status${evidence.length ? ' has-evidence' : ''}`}>
                      {evidence.length ? 'Review evidence' : 'No metadata match'}
                    </span>
                  </summary>
                  {evidence.length ? (
                    <div className="github-skill-projects">
                      {evidence.map(({ repository, signals }) => (
                        <article className="github-skill-project" key={repository.id}>
                          <div className="github-skill-project-title">
                            <a href={repository.url} target="_blank" rel="noopener noreferrer">
                              {repository.full_name} <ExternalLink size={12} />
                            </a>
                            <span>
                              {repository.fork && 'Fork'}
                              {repository.fork && repository.archived && ' · '}
                              {repository.archived && 'Archived'}
                            </span>
                          </div>
                          {repository.description && <p>{repository.description}</p>}
                          <ul>
                            {signals.map((signal) => (
                              <li key={`${signal.type}:${signal.value}`}>
                                <span>{signal.type}</span>
                                <code>{signal.value}</code>
                              </li>
                            ))}
                          </ul>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <p className="github-skill-no-evidence">
                      No matching language, topic, repository name, or description was found in the
                      returned public projects. If a project demonstrates this skill, add accurate
                      topics or a clear description on GitHub and analyze again. This says nothing
                      about your actual ability.
                    </p>
                  )}
                </details>
              ))}
            </section>
          )}
        </>
      )}
    </div>
  );
}
