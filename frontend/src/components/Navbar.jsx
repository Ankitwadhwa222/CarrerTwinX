import React, { useState } from 'react';
import {
  Check,
  Cloud,
  Cpu,
  FileText,
  LogIn,
  LogOut,
  Menu,
  Moon,
  Sun,
  User,
  X
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'twin', label: 'Twin' },
  { id: 'sandbox', label: 'Profile Draft' },
  { id: 'explainability', label: 'Role Gaps' },
  { id: 'knowledge-graph', label: 'Skills' },
  { id: 'roadmap', label: 'Roadmap' },
  { id: 'market-analytics', label: 'Jobs & Roles' },
  { id: 'learning-resources', label: 'Resources' },
  { id: 'portfolio-proof', label: 'Proof Map' }
];

export default function Navbar({
  theme,
  onToggleTheme,
  archetypes,
  currentArchetypeId,
  onSelectArchetype,
  onOpenResumeModal,
  onOpenAuthModal,
  user,
  onLogout,
  onSaveTwin,
  isSavingTwin,
  activeTab,
  setActiveTab
}) {
  const [showUserDropdown, setShowUserDropdown] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleSaveClick = async () => {
    if (!onSaveTwin) return;
    const saved = await onSaveTwin();
    if (saved) {
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 2500);
    }
  };

  const handleNavigation = (tabId) => {
    setActiveTab(tabId);
    setMobileMenuOpen(false);
  };

  return (
    <header className="app-navbar">
      <div className="navbar-inner">
        <a
          className="navbar-brand"
          href="#"
          onClick={(event) => {
            event.preventDefault();
            handleNavigation('twin');
          }}
          aria-label="CareerTwinX home"
        >
          <span className="navbar-brand-icon" aria-hidden="true">
            <Cpu size={21} />
          </span>
          <span className="navbar-brand-wordmark">CareerTwin<span>X</span></span>
        </a>

        <button
          type="button"
          className="navbar-mobile-toggle"
          aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={mobileMenuOpen}
          onClick={() => setMobileMenuOpen((open) => !open)}
        >
          {mobileMenuOpen ? <X size={19} /> : <Menu size={19} />}
        </button>

        <nav className={`navbar-tabs${mobileMenuOpen ? ' is-open' : ''}`} aria-label="Main navigation">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`navbar-tab${activeTab === item.id ? ' is-active' : ''}`}
              aria-current={activeTab === item.id ? 'page' : undefined}
              onClick={() => handleNavigation(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="navbar-tools">
          <label className="navbar-archetype-wrap">
            <span className="sr-only">Load a sample profile</span>
            <select
              className="navbar-archetype-select"
              value={currentArchetypeId || ''}
              onChange={(event) => onSelectArchetype(event.target.value)}
            >
              <option value="" disabled>Sample profile</option>
              {archetypes.map((archetype) => (
                <option key={archetype.id} value={archetype.id}>{archetype.name}</option>
              ))}
            </select>
          </label>

          <button
            type="button"
            className="navbar-icon-button"
            onClick={onToggleTheme}
            aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
          >
            {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
          </button>

          <button
            type="button"
            className="navbar-resume-button"
            onClick={onOpenResumeModal}
            aria-label="Open resume tools"
          >
            <FileText size={16} />
            <span>Resume</span>
          </button>

          {user ? (
            <div className="navbar-user-wrap">
              <button
                type="button"
                className="navbar-user-trigger"
                aria-expanded={showUserDropdown}
                onClick={() => setShowUserDropdown((open) => !open)}
              >
                {user.avatar_url ? (
                  <img src={user.avatar_url} alt="" className="navbar-avatar" />
                ) : (
                  <span className="navbar-avatar-fallback"><User size={15} /></span>
                )}
                <span className="navbar-user-name">{user.name.split(' ')[0]}</span>
              </button>

              {showUserDropdown && (
                <div className="navbar-user-dropdown">
                  <div className="navbar-user-details">
                    <strong>{user.name}</strong>
                    <span>{user.email}</span>
                  </div>
                  <button
                    type="button"
                    className="navbar-dropdown-action"
                    onClick={() => {
                      handleSaveClick();
                      setShowUserDropdown(false);
                    }}
                  >
                    {saveSuccess ? <Check size={15} /> : <Cloud size={15} />}
                    <span>{saveSuccess ? 'Profile saved' : isSavingTwin ? 'Saving…' : 'Save current profile'}</span>
                  </button>
                  <button
                    type="button"
                    className="navbar-dropdown-action is-danger"
                    onClick={() => {
                      onLogout();
                      setShowUserDropdown(false);
                    }}
                  >
                    <LogOut size={15} />
                    <span>Sign out</span>
                  </button>
                </div>
              )}
            </div>
          ) : (
            <button
              type="button"
              className="navbar-sign-in"
              aria-label="Sign in or create an account"
              onClick={onOpenAuthModal}
            >
              <LogIn size={15} />
              <span>Sign in</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
