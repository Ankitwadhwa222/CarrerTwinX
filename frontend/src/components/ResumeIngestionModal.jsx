import React, { useState } from 'react';
import { 
  FileText, Upload, Check, AlertCircle, 
  Sparkles, X, ArrowRight, Code, Edit3 
} from 'lucide-react';
import { uploadResumePdf, parseResumeText, fetchAIStatus, extractResumeSkillsWithAI } from '../api';

export default function ResumeIngestionModal({ 
  isOpen, 
  onClose, 
  onProfileImported,
  onSkillsConfirmed,
  user,
  csrfToken,
  onRequestAuth
}) {
  const [activeMode, setActiveMode] = useState('pdf'); // 'pdf' or 'text'
  const [file, setFile] = useState(null);
  const [rawText, setRawText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [extractedPreview, setExtractedPreview] = useState(null);
  const [aiStatus, setAiStatus] = useState(null);
  const [aiStatusError, setAiStatusError] = useState('');
  const [aiSkills, setAiSkills] = useState(null);
  const [selectedAiSkills, setSelectedAiSkills] = useState([]);
  const [externalProcessingConsent, setExternalProcessingConsent] = useState(false);

  React.useEffect(() => {
    if (!isOpen) {
      setExternalProcessingConsent(false);
      setAiSkills(null);
      setSelectedAiSkills([]);
      return undefined;
    }

    let active = true;
    setAiStatus(null);
    setAiStatusError('');
    fetchAIStatus()
      .then((status) => {
        if (active) setAiStatus(status);
      })
      .catch((statusError) => {
        if (active) setAiStatusError(statusError.message || 'AI provider status is unavailable.');
      });
    return () => { active = false; };
  }, [isOpen]);

  if (!isOpen) return null;

  const handleFileUpload = async (e) => {
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;
    if (!selectedFile.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a valid PDF file.');
      return;
    }
    if (selectedFile.size > 5 * 1024 * 1024) {
      setError('PDF resumes must be 5 MB or smaller.');
      return;
    }

    setFile(selectedFile);
    setError('');
    setLoading(true);

    try {
      const res = await uploadResumePdf(selectedFile);
      if (res.extracted_profile) {
        setExtractedPreview(res.extracted_profile);
      } else {
        setError(res.detail || 'Failed to extract structured data from PDF.');
      }
    } catch (err) {
      setError(err.message || 'Error parsing PDF resume.');
    } finally {
      setLoading(false);
    }
  };

  const handleTextSubmit = async () => {
    if (!rawText.trim()) {
      setError('Please enter resume text or skill overview.');
      return;
    }

    setError('');
    setLoading(true);
    setAiSkills(null);
    setSelectedAiSkills([]);

    try {
      const res = await parseResumeText(rawText);
      if (res.extracted_profile) {
        setExtractedPreview(res.extracted_profile);
      } else {
        setError(res.detail || 'Could not extract valid profile attributes.');
      }
    } catch (err) {
      setError(err.message || 'Parsing error.');
    } finally {
      setLoading(false);
    }
  };

  const handleAIExtraction = async () => {
    if (!externalProcessingConsent) {
      setError('Consent is required before resume text is sent to the configured AI provider.');
      return;
    }
    if (!rawText.trim()) {
      setError('Paste resume text before requesting AI skill extraction.');
      return;
    }

    setError('');
    setLoading(true);
    setAiSkills(null);
    setSelectedAiSkills([]);
    try {
      const result = await extractResumeSkillsWithAI(rawText, true, csrfToken);
      setAiSkills(result.skills || []);
    } catch (requestError) {
      setError(requestError.message || 'AI skill extraction failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmAISkills = () => {
    if (!selectedAiSkills.length) {
      setError('Select at least one skill whose evidence you have reviewed.');
      return;
    }
    onSkillsConfirmed?.(selectedAiSkills);
    onClose();
  };

  const toggleAiSkill = (skillId) => {
    setSelectedAiSkills((current) => current.includes(skillId)
      ? current.filter((id) => id !== skillId)
      : [...current, skillId]);
  };

  const updatePreviewField = (field, val) => {
    setExtractedPreview(prev => ({
      ...prev,
      [field]: val
    }));
  };

  const handleConfirmTwin = () => {
    if (extractedPreview) {
      onProfileImported(extractedPreview);
      onClose();
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      background: 'rgba(0, 0, 0, 0.8)',
      backdropFilter: 'blur(10px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1000,
      padding: '20px'
    }}>
      <div className="glass-card" style={{
        width: '100%',
        maxWidth: '640px',
        maxHeight: '90vh',
        overflowY: 'auto',
        background: 'rgba(15, 23, 42, 0.98)',
        border: '1px solid rgba(99, 102, 241, 0.4)',
        padding: '32px',
        position: 'relative',
        boxShadow: '0 20px 60px rgba(0, 0, 0, 0.8)'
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
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
          <div style={{
            width: '38px',
            height: '38px',
            borderRadius: '10px',
            background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            <FileText size={20} color="#ffffff" />
          </div>
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#ffffff' }}>
              Parse Resume into Profile
            </h2>
            <p style={{ fontSize: '12px', color: '#94a3b8' }}>
              Upload a text-based PDF or paste text. Review the heuristic field extraction before applying it.
            </p>
          </div>
        </div>

        {/* Tab Toggle: PDF vs Text */}
        <div style={{
          display: 'flex',
          background: 'rgba(255, 255, 255, 0.05)',
          padding: '4px',
          borderRadius: '10px',
          margin: '20px 0 16px 0'
        }}>
          <button
            onClick={() => { setActiveMode('pdf'); setExtractedPreview(null); setAiSkills(null); setExternalProcessingConsent(false); setError(''); }}
            style={{
              flex: 1,
              background: activeMode === 'pdf' ? '#6366f1' : 'transparent',
              color: activeMode === 'pdf' ? '#ffffff' : '#94a3b8',
              border: 'none',
              padding: '8px',
              borderRadius: '8px',
              fontSize: '12px',
              fontWeight: 600
            }}
          >
            Upload Resume PDF
          </button>
          <button
            onClick={() => { setActiveMode('text'); setExtractedPreview(null); setError(''); }}
            style={{
              flex: 1,
              background: activeMode === 'text' ? '#6366f1' : 'transparent',
              color: activeMode === 'text' ? '#ffffff' : '#94a3b8',
              border: 'none',
              padding: '8px',
              borderRadius: '8px',
              fontSize: '12px',
              fontWeight: 600
            }}
          >
            Paste Resume / Skills Text
          </button>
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
            gap: '8px',
            lineHeight: 1.4
          }}>
            <AlertCircle size={16} style={{ flexShrink: 0 }} />
            <span>{error}</span>
          </div>
        )}

        {/* Mode 1: PDF Dropzone */}
        {activeMode === 'pdf' && !extractedPreview && (
          <label style={{
            border: '2px dashed rgba(99, 102, 241, 0.4)',
            borderRadius: '14px',
            padding: '40px 20px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: loading ? 'wait' : 'pointer',
            background: 'rgba(99, 102, 241, 0.03)',
            transition: 'all 0.2s ease'
          }}>
            <Upload size={32} color="#818cf8" style={{ marginBottom: '12px' }} />
            <span style={{ fontSize: '14px', fontWeight: 600, color: '#ffffff' }}>
              {loading ? 'Parsing resume text...' : file ? file.name : 'Click to select Resume PDF'}
            </span>
            <span style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
              Text-based PDF only · 5 MB and 50-page limits
            </span>
            <input
              type="file"
              accept=".pdf"
              disabled={loading}
              onChange={handleFileUpload}
              style={{ display: 'none' }}
            />
          </label>
        )}

        {/* Mode 2: Textarea */}
        {activeMode === 'text' && !extractedPreview && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <textarea
              rows={6}
              value={rawText}
              maxLength={50000}
              onChange={(e) => {
                setRawText(e.target.value);
                setAiSkills(null);
                setSelectedAiSkills([]);
                setExternalProcessingConsent(false);
              }}
              placeholder="Paste your resume text, skills summary, or project descriptions here (e.g. 'Java, Spring Boot, React, 200 DSA problems on LeetCode, CGPA 8.4, 1 internship, Docker')..."
              style={{
                width: '100%',
                background: 'rgba(15, 23, 42, 0.8)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                borderRadius: '10px',
                color: '#ffffff',
                padding: '14px',
                fontSize: '13px',
                fontFamily: 'inherit',
                outline: 'none',
                resize: 'none'
              }}
            />
            <button
              onClick={handleTextSubmit}
              disabled={loading}
              style={{
                background: 'linear-gradient(135deg, #4f46e5, #6366f1)',
                border: 'none',
                color: '#ffffff',
                padding: '12px',
                borderRadius: '10px',
                fontSize: '13px',
                fontWeight: 700,
                cursor: loading ? 'not-allowed' : 'pointer'
              }}
            >
              {loading ? 'Extracting profile fields...' : 'Parse & Extract Profile'}
            </button>
            <span style={{ fontSize: '11px', color: '#64748b', textAlign: 'right' }}>
              {rawText.length.toLocaleString()} / 50,000 characters
            </span>
            <div style={{
              background: 'rgba(6, 182, 212, 0.06)',
              border: '1px solid rgba(6, 182, 212, 0.22)',
              borderRadius: '10px',
              padding: '14px',
              display: 'flex',
              flexDirection: 'column',
              gap: '10px'
            }}>
              <div style={{ color: '#e2e8f0', fontSize: '12px', fontWeight: 700 }}>
                Optional AI-assisted skill extraction
              </div>
              <p style={{ color: '#94a3b8', fontSize: '11px', lineHeight: 1.5, margin: 0 }}>
                This sends the pasted text to the AI provider configured by the server operator. Remove personal or sensitive details first. Provider privacy and retention terms apply.
              </p>
              {aiStatusError ? (
                <p role="status" style={{ color: '#fca5a5', fontSize: '11px', margin: 0 }}>
                  AI provider status unavailable: {aiStatusError}
                </p>
              ) : aiStatus?.configured && user && csrfToken ? (
                <p role="status" style={{ color: '#86efac', fontSize: '11px', margin: 0 }}>
                  Provider configured · {aiStatus.model}
                </p>
              ) : aiStatus?.configured ? (
                <button
                  type="button"
                  onClick={onRequestAuth}
                  style={{ background: 'none', border: 'none', color: '#67e8f9', padding: 0, textAlign: 'left', fontSize: '11px', cursor: 'pointer' }}
                >
                  Sign in to enable protected AI extraction.
                </button>
              ) : (
                <p role="status" style={{ color: '#94a3b8', fontSize: '11px', margin: 0 }}>
                  AI extraction is disabled until the server has a provider key and model configured.
                </p>
              )}
              <label style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', color: '#cbd5e1', fontSize: '11px', lineHeight: 1.45 }}>
                <input
                  type="checkbox"
                  checked={externalProcessingConsent}
                  onChange={(event) => setExternalProcessingConsent(event.target.checked)}
                  style={{ marginTop: '2px' }}
                />
                I consent to send this pasted resume text to the configured AI provider for one-time skill extraction.
              </label>
              <button
                type="button"
                onClick={handleAIExtraction}
                disabled={loading || !aiStatus?.configured || !user || !csrfToken || !externalProcessingConsent || !rawText.trim()}
                style={{
                  background: loading || !aiStatus?.configured || !user || !csrfToken || !externalProcessingConsent || !rawText.trim() ? '#334155' : 'linear-gradient(135deg, #0891b2, #4f46e5)',
                  border: 'none',
                  color: '#ffffff',
                  padding: '10px',
                  borderRadius: '8px',
                  fontSize: '12px',
                  fontWeight: 700,
                  cursor: loading || !aiStatus?.configured || !user || !csrfToken || !externalProcessingConsent || !rawText.trim() ? 'not-allowed' : 'pointer'
                }}
              >
                {loading ? 'Checking skill evidence…' : 'Extract skill evidence with AI'}
              </button>
            </div>
            {aiSkills && (
              <div className="glass-panel" style={{ padding: '14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <p style={{ color: '#cbd5e1', fontSize: '11px', lineHeight: 1.5, margin: 0 }}>
                  AI suggestions are not applied automatically. Verify each quoted excerpt and select only skills you confirm.
                </p>
                {aiSkills.length === 0 ? (
                  <p role="status" style={{ color: '#94a3b8', fontSize: '12px', margin: 0 }}>
                    No directly evidenced graph skills were returned.
                  </p>
                ) : aiSkills.map((skill) => (
                  <label key={skill.id} style={{ display: 'flex', alignItems: 'flex-start', gap: '9px', color: '#e2e8f0', fontSize: '12px' }}>
                    <input
                      type="checkbox"
                      checked={selectedAiSkills.includes(skill.id)}
                      onChange={() => toggleAiSkill(skill.id)}
                      style={{ marginTop: '2px' }}
                    />
                    <span>
                      <strong>{skill.label}</strong>
                      <span style={{ display: 'block', color: '#94a3b8', fontSize: '11px', marginTop: '3px' }}>
                        Evidence: “{skill.evidence_quote}”
                      </span>
                    </span>
                  </label>
                ))}
                {aiSkills.length > 0 && (
                  <button
                    type="button"
                    onClick={handleConfirmAISkills}
                    disabled={!selectedAiSkills.length}
                    style={{ background: selectedAiSkills.length ? '#059669' : '#334155', border: 'none', color: '#fff', padding: '10px', borderRadius: '8px', fontSize: '12px', fontWeight: 700, cursor: selectedAiSkills.length ? 'pointer' : 'not-allowed' }}
                  >
                    Add reviewed skills to profile
                  </button>
                )}
              </div>
            )}
          </div>
        )}

        {/* Extracted Profile Preview with Editable Fine-Tuning */}
        {extractedPreview && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="glass-panel" style={{ padding: '18px', borderColor: 'rgba(16, 185, 129, 0.35)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Check size={18} color="#10b981" />
                  <span style={{ fontSize: '14px', fontWeight: 700, color: '#34d399' }}>
                    Profile Fields Extracted — Review Before Applying
                  </span>
                </div>
                <button
                  onClick={() => setExtractedPreview(null)}
                  style={{ background: 'none', border: 'none', color: '#94a3b8', fontSize: '11px', cursor: 'pointer' }}
                >
                  Upload Another File
                </button>
              </div>

              {/* Editable Fields Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', fontSize: '12px', marginBottom: '14px' }}>
                <div>
                  <label style={{ color: '#94a3b8', display: 'block', marginBottom: '3px' }}>Detected CGPA (4.0 - 10.0):</label>
                  <input
                    type="number"
                    step="0.1"
                    min="4.0"
                    max="10.0"
                    value={extractedPreview.cgpa}
                    onChange={(e) => updatePreviewField('cgpa', parseFloat(e.target.value) || 7.0)}
                    style={{ width: '100%', background: 'rgba(15,23,42,0.8)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', padding: '6px 10px', color: '#ffffff', fontSize: '12px' }}
                  />
                </div>
                <div>
                  <label style={{ color: '#94a3b8', display: 'block', marginBottom: '3px' }}>DSA Problems Solved:</label>
                  <input
                    type="number"
                    min="0"
                    max="1500"
                    value={extractedPreview.dsa_problems}
                    onChange={(e) => updatePreviewField('dsa_problems', parseInt(e.target.value) || 0)}
                    style={{ width: '100%', background: 'rgba(15,23,42,0.8)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', padding: '6px 10px', color: '#ffffff', fontSize: '12px' }}
                  />
                </div>
                <div>
                  <label style={{ color: '#94a3b8', display: 'block', marginBottom: '3px' }}>College Tier (1-3):</label>
                  <select
                    value={extractedPreview.college_tier}
                    onChange={(e) => updatePreviewField('college_tier', parseInt(e.target.value))}
                    style={{ width: '100%', background: 'rgba(15,23,42,0.8)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', padding: '6px 10px', color: '#ffffff', fontSize: '12px' }}
                  >
                    <option value={1}>Tier-1 (IIT / NIT / BITS)</option>
                    <option value={2}>Tier-2 (State / Established)</option>
                    <option value={3}>Tier-3 (Affiliated Colleges)</option>
                  </select>
                </div>
                <div>
                  <label style={{ color: '#94a3b8', display: 'block', marginBottom: '3px' }}>Internships Count:</label>
                  <input
                    type="number"
                    min="0"
                    max="5"
                    value={extractedPreview.internships}
                    onChange={(e) => updatePreviewField('internships', parseInt(e.target.value) || 0)}
                    style={{ width: '100%', background: 'rgba(15,23,42,0.8)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', padding: '6px 10px', color: '#ffffff', fontSize: '12px' }}
                  />
                </div>
              </div>

              <span style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>
                Extracted Skills ({extractedPreview.skills.length}):
              </span>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {extractedPreview.skills.map(s => (
                  <span key={s} style={{
                    background: 'rgba(99, 102, 241, 0.2)',
                    color: '#818cf8',
                    border: '1px solid rgba(99, 102, 241, 0.4)',
                    padding: '3px 8px',
                    borderRadius: '6px',
                    fontSize: '11px',
                    fontWeight: 600
                  }}>
                    {s}
                  </span>
                ))}
                {extractedPreview.skills.length === 0 && (
                  <span style={{ fontSize: '11px', color: '#94a3b8', fontStyle: 'italic' }}>
                    No specific ontology skills matched.
                  </span>
                )}
              </div>
            </div>

            <button
              onClick={handleConfirmTwin}
              style={{
                width: '100%',
                background: 'linear-gradient(135deg, #10b981, #06b6d4)',
                border: 'none',
                color: '#ffffff',
                padding: '14px',
                borderRadius: '10px',
                fontSize: '14px',
                fontWeight: 800,
                boxShadow: '0 0 20px rgba(16, 185, 129, 0.4)',
                cursor: 'pointer'
              }}
            >
              Apply Reviewed Profile Fields
            </button>
          </div>
        )}

      </div>
    </div>
  );
}
