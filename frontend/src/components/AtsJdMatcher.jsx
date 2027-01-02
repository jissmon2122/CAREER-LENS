import React, { useState } from 'react';
import { resumeAPI } from '../services/api';

const AtsJdMatcher = () => {
  const [open, setOpen] = useState(false);
  const [jd, setJd] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!jd.trim()) {
      setError('Paste a target job description first.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await resumeAPI.atsMatch(jd.trim());
      if (res?.success && res.data) setResult(res.data);
      else setError(res?.message || 'Unable to run ATS comparison.');
    } catch (err) {
      setError(err.response?.data?.message || 'Upload and analyze a valid resume first.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="glass-card" style={{ marginBottom: '1.75rem', padding: '1rem 1.25rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
        <div>
          <strong style={{ fontSize: '0.95rem' }}>ATS Resume vs. Job Description Analyser</strong>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>Paste a real job description to inspect keyword gaps, section feedback, and formatting tips.</div>
        </div>
        <button type="button" className="btn btn-secondary" style={{ fontSize: '0.8rem', padding: '0.35rem 0.75rem' }} onClick={() => setOpen((o) => !o)}>
          {open ? 'Hide' : 'Compare with JD'}
        </button>
      </div>

      {open && (
        <form onSubmit={handleAnalyze} style={{ marginTop: '0.9rem' }}>
          <textarea
            className="form-input"
            rows={4}
            placeholder="Paste job description requirements here…"
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            style={{ width: '100%', resize: 'vertical', marginBottom: '0.6rem' }}
          />
          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? 'Analyzing…' : 'Check ATS Match'}
          </button>
          {error && <div style={{ color: '#fca5a5', fontSize: '0.84rem', marginTop: '0.5rem' }}>{error}</div>}
          {result && (
            <div style={{ marginTop: '0.9rem', padding: '0.9rem', borderRadius: '8px', background: 'rgba(255,255,255,0.04)', fontSize: '0.86rem' }}>
              <div style={{ fontWeight: 700, fontSize: '1.05rem', marginBottom: '0.4rem' }}>
                JD Keyword &amp; ATS Alignment: {result.jd_ats_match_score}%
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)', marginBottom: '0.5rem' }}>
                {result.score_breakdown?.weights}
              </div>
              <div><strong>Matched Tech Keywords:</strong> {(result.matched_technical_keywords || []).join(', ') || 'None'}</div>
              <div style={{ color: 'var(--accent-warning)' }}><strong>Missing Tech Keywords:</strong> {(result.missing_technical_keywords || []).join(', ') || 'None'}</div>
              {(result.actionable_recommendations || []).length > 0 && (
                <ul style={{ margin: '0.5rem 0 0', paddingLeft: '1.15rem' }}>
                  {result.actionable_recommendations.map((rec) => <li key={rec}>{rec}</li>)}
                </ul>
              )}
              <div style={{ fontSize: '0.76rem', color: 'var(--text-subtle)', marginTop: '0.45rem' }}>{result.disclaimer}</div>
            </div>
          )}
        </form>
      )}
    </div>
  );
};

export default AtsJdMatcher;
