import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import DigitalTwinHero from './components/DigitalTwinHero';
import SimulationSandbox from './components/SimulationSandbox';
import ExplainabilityInspector from './components/ExplainabilityInspector';
import KnowledgeGraphExplorer from './components/KnowledgeGraphExplorer';
import RoadmapOptimizer from './components/RoadmapOptimizer';
import MarketIntelligenceView from './components/MarketIntelligenceView';
import LearningResourceLibrary from './components/LearningResourceLibrary';
import GitHubPortfolioAnalyzer from './components/GitHubPortfolioAnalyzer';
import ResumeIngestionModal from './components/ResumeIngestionModal';
import AuthModal from './components/AuthModal';

import { 
  fetchArchetypes, 
  fetchKnowledgeGraph, 
  fetchProfileOverview,
  fetchMe,
  saveUserTwinState,
  logoutUser
} from './api';

const createDefaultProfile = () => ({
  college_tier: 3,
  cgpa: 7.8,
  dsa_problems: 160,
  github_repos: 4,
  github_commits: 180,
  internships: 0,
  project_complexity: 5.0,
  skills: ["java", "dsa_basics", "dsa_trees_graphs", "sql_relational", "linux_git", "spring_boot"]
});

export default function App() {
  const [theme, setTheme] = useState(() => {
    try {
      const savedTheme = localStorage.getItem('careertwin_theme');
      if (savedTheme === 'light' || savedTheme === 'dark') return savedTheme;
      return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
    } catch (error) {
      return 'dark';
    }
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    try {
      localStorage.setItem('careertwin_theme', theme);
    } catch (error) {
      console.warn('Could not persist the CareerTwinX theme:', error);
    }
  }, [theme]);

  const [activeTab, setActiveTab] = useState('twin');
  const [archetypes, setArchetypes] = useState([]);
  const [currentArchetypeId, setCurrentArchetypeId] = useState('');
  const [knowledgeGraph, setKnowledgeGraph] = useState(null);
  const [selectedTargetRoleForRoadmap, setSelectedTargetRoleForRoadmap] = useState('');
  
  // Modals state
  const [isResumeModalOpen, setIsResumeModalOpen] = useState(false);
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);

  // Authentication State
  const [user, setUser] = useState(null);
  const [csrfToken, setCsrfToken] = useState(null);
  const [isSavingTwin, setIsSavingTwin] = useState(false);
  const [authAlert, setAuthAlert] = useState(null);

  // Active Student Digital Twin Profile State
  const [profile, setProfile] = useState(createDefaultProfile);

  const [simulationData, setSimulationData] = useState(null);
  const [overviewError, setOverviewError] = useState('');

  useEffect(() => {
    try {
      localStorage.removeItem('careertwin_token');
    } catch (error) {
      console.warn('Could not clear the legacy browser session token:', error);
    }
  }, []);

  // OAuth returns only a success marker in the fragment; the session stays in an HttpOnly cookie.
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.hash.slice(1));
    const providerFromUrl = urlParams.get('auth_provider');
    const authSucceeded = urlParams.get('auth_success') === '1';
    const errorFromUrl = urlParams.get('auth_error');

    if (authSucceeded) {
      setAuthAlert({
        type: 'success',
        message: `Successfully authenticated with ${providerFromUrl || 'social login'}.`
      });
      window.history.replaceState({}, document.title, `${window.location.pathname}${window.location.search}`);
      setTimeout(() => setAuthAlert(null), 4000);
    } else if (errorFromUrl) {
      const errorMessages = {
        oauth_denied: 'The OAuth sign-in was cancelled.',
        oauth_failed: 'Social sign-in failed. Please try again.',
        oauth_missing_code: 'The identity provider did not return an authorization code.',
        oauth_state_invalid: 'The sign-in request expired or could not be verified. Please try again.'
      };
      setAuthAlert({
        type: 'error',
        message: errorMessages[errorFromUrl] || 'Social sign-in failed. Please try again.'
      });
      window.history.replaceState({}, document.title, `${window.location.pathname}${window.location.search}`);
      setTimeout(() => setAuthAlert(null), 6000);
    } else if (window.location.hash) {
      window.history.replaceState({}, document.title, `${window.location.pathname}${window.location.search}`);
    }
  }, []);

  // Restore the HttpOnly cookie session on mount.
  useEffect(() => {
    let isMounted = true;
    async function restoreSession() {
      try {
        const meRes = await fetchMe();
        if (isMounted && meRes.user) {
          setUser(meRes.user);
          setCsrfToken(meRes.csrf_token);
          if (meRes.user.twin_state) {
            setProfile(meRes.user.twin_state);
          }
        }
      } catch (err) {
        if (err.status !== 401) {
          console.error("Could not restore the authenticated session:", err);
        }
        if (isMounted) {
          setCsrfToken(null);
          setUser(null);
        }
      }
    }
    restoreSession();
    return () => { isMounted = false; };
  }, []);

  // Load Knowledge Graph and Archetypes
  const loadInitialData = async () => {
    try {
      const [archRes, kgRes] = await Promise.all([
        fetchArchetypes(),
        fetchKnowledgeGraph()
      ]);
      if (archRes.archetypes) {
        setArchetypes(archRes.archetypes);
        if (!currentArchetypeId) setCurrentArchetypeId(archRes.archetypes[0]?.id || '');
      }
      if (kgRes.skills) {
        setKnowledgeGraph(kgRes);
      }
    } catch (err) {
      console.error("Initialization error:", err);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  // Re-run simulation whenever active profile state changes
  useEffect(() => {
    let isMounted = true;
    async function runSim() {
      try {
        const res = await fetchProfileOverview(profile);
        if (isMounted && res.status === 'success') {
          setSimulationData(res);
          setOverviewError('');
        }
      } catch (err) {
        console.error("Profile overview error:", err);
        if (isMounted) {
          setSimulationData(null);
          setOverviewError(err.message || 'Could not load profile coverage.');
        }
      }
    }
    runSim();
    return () => { isMounted = false; };
  }, [profile]);

  const handleSelectArchetype = (archetypeId) => {
    const found = archetypes.find(a => a.id === archetypeId);
    if (found) {
      setCurrentArchetypeId(archetypeId);
      setProfile(found.profile);
    }
  };

  const handleQuickAddSkill = (skillId) => {
    if (!profile.skills.includes(skillId)) {
      setProfile(prev => ({
        ...prev,
        skills: [...prev.skills, skillId]
      }));
    }
  };

  const handleProfileImported = (newProfile) => {
    setProfile(newProfile);
    setCurrentArchetypeId('');
    setActiveTab('twin');
  };

  const handleSkillsConfirmed = (skillIds) => {
    setProfile((current) => ({
      ...current,
      skills: [...new Set([...(current.skills || []), ...skillIds])]
    }));
    setCurrentArchetypeId('');
    setActiveTab('twin');
  };

  const handleAuthSuccess = (userData, csrf) => {
    setUser(userData);
    setCsrfToken(csrf);
    if (userData.twin_state) {
      setProfile(userData.twin_state);
    }
  };

  const handleLogout = async () => {
    try {
      await logoutUser(csrfToken);
      setUser(null);
      setCsrfToken(null);
    } catch (err) {
      console.error("Failed to sign out:", err);
      setAuthAlert({ type: 'error', message: err.message || 'Failed to sign out.' });
    }
  };

  const handleAccountDeleted = () => {
    setUser(null);
    setCsrfToken(null);
    setProfile(createDefaultProfile());
    setCurrentArchetypeId('');
    setSelectedTargetRoleForRoadmap('');
    setAuthAlert({
      type: 'success',
      message: 'Your account and associated data have been deleted.'
    });
  };

  const handleSaveTwin = async () => {
    if (!user) {
      setIsAuthModalOpen(true);
      return;
    }
    setIsSavingTwin(true);
    try {
      const result = await saveUserTwinState(csrfToken, profile);
      setAuthAlert({
        type: 'success',
        message: `Profile saved as revision ${result.profile_revision.version}.`
      });
      setTimeout(() => setAuthAlert(null), 4000);
      return true;
    } catch (err) {
      console.error("Failed to save twin:", err);
      setAuthAlert({ type: 'error', message: err.message || 'Failed to save profile.' });
      return false;
    } finally {
      setIsSavingTwin(false);
    }
  };

  const handleRoleSelectFromMarket = (roleTitle) => {
    setSelectedTargetRoleForRoadmap(roleTitle);
    setActiveTab('roadmap');
  };

  return (
    <div data-theme={theme} style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top Cyber Navigation Bar */}
      <Navbar
        theme={theme}
        onToggleTheme={() => setTheme((current) => current === 'dark' ? 'light' : 'dark')}
        archetypes={archetypes}
        currentArchetypeId={currentArchetypeId}
        onSelectArchetype={handleSelectArchetype}
        onOpenResumeModal={() => setIsResumeModalOpen(true)}
        onOpenAuthModal={() => setIsAuthModalOpen(true)}
        user={user}
        onLogout={handleLogout}
        onSaveTwin={handleSaveTwin}
        isSavingTwin={isSavingTwin}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      {/* Global Auth Alert Toast */}
      {authAlert && (
        <div style={{
          background: authAlert.type === 'success' ? 'rgba(16, 185, 129, 0.9)' : 'rgba(244, 63, 94, 0.9)',
          color: '#ffffff',
          padding: '12px 24px',
          textAlign: 'center',
          fontSize: '13px',
          fontWeight: 700,
          boxShadow: '0 4px 20px rgba(0,0,0,0.5)',
          position: 'sticky',
          top: '74px',
          zIndex: 49
        }}>
          {authAlert.message}
        </div>
      )}

      {/* Main App Container */}
      <main className="container-xl" style={{ flex: 1, padding: '32px 24px', maxWidth: '1440px', width: '100%' }}>
        {activeTab === 'twin' && (
          <DigitalTwinHero
            profile={profile}
            simulationData={simulationData}
            overviewError={overviewError}
            knowledgeGraph={knowledgeGraph}
            onSelectRoleForRoadmap={handleRoleSelectFromMarket}
            onQuickAddSkill={handleQuickAddSkill}
          />
        )}

        {activeTab === 'sandbox' && (
          <SimulationSandbox
            profile={profile}
            onUpdateProfile={setProfile}
            knowledgeGraph={knowledgeGraph}
          />
        )}

        {activeTab === 'explainability' && (
          <ExplainabilityInspector
            roleSkillCoverage={simulationData?.role_skill_coverage}
            knowledgeGraph={knowledgeGraph}
            onQuickAddSkill={handleQuickAddSkill}
          />
        )}

        {activeTab === 'knowledge-graph' && (
          <KnowledgeGraphExplorer
            knowledgeGraph={knowledgeGraph}
            profile={profile}
            onQuickAddSkill={handleQuickAddSkill}
            onSkillCreated={loadInitialData}
          />
        )}

        {activeTab === 'roadmap' && (
          <RoadmapOptimizer
            profile={profile}
            selectedTargetRole={selectedTargetRoleForRoadmap}
            user={user}
            csrfToken={csrfToken}
          />
        )}

        {activeTab === 'market-analytics' && (
          <MarketIntelligenceView
            onSelectRoleForRoadmap={handleRoleSelectFromMarket}
             onAccountDeleted={handleAccountDeleted}
            user={user}
            csrfToken={csrfToken}
            onOpenAuthModal={() => setIsAuthModalOpen(true)}
          />
        )}

        {activeTab === 'learning-resources' && <LearningResourceLibrary />}

        {activeTab === 'portfolio-proof' && (
          <GitHubPortfolioAnalyzer
            profile={profile}
            knowledgeGraph={knowledgeGraph}
          />
        )}
      </main>

      {/* Footer */}
      <footer style={{
        borderTop: '1px solid rgba(255, 255, 255, 0.08)',
        padding: '24px',
        textAlign: 'center',
        color: '#64748b',
        fontSize: '12px'
      }}>
        <p>CareerTwinX &bull; Career planning prototype &bull; Synthetic estimates are not validated outcomes</p>
      </footer>

      {/* Resume Ingestion Modal */}
      <ResumeIngestionModal
        isOpen={isResumeModalOpen}
        onClose={() => setIsResumeModalOpen(false)}
        onProfileImported={handleProfileImported}
        onSkillsConfirmed={handleSkillsConfirmed}
        user={user}
        csrfToken={csrfToken}
        onRequestAuth={() => {
          setIsResumeModalOpen(false);
          setIsAuthModalOpen(true);
        }}
      />

      {/* Authentication & OAuth Modal */}
      <AuthModal
        isOpen={isAuthModalOpen}
        onClose={() => setIsAuthModalOpen(false)}
        onAuthSuccess={handleAuthSuccess}
      />
    </div>
  );
}
