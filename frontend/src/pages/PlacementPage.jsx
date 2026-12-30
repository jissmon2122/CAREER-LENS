import React, { useEffect, useState, useCallback } from 'react';
import { placementAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const BADGE = {
  Met: { bg: 'rgba(16,185,129,0.15)', color: 'var(--accent-green)' },
  'Not met': { bg: 'rgba(239,68,68,0.15)', color: '#f87171' },
  'Could not determine': { bg: 'rgba(245,158,11,0.15)', color: 'var(--accent-warning)' },
};

const PlacementPage = () => {
  const [noticeText, setNoticeText] = useState('');
  const [cgpa, setCgpa] = useState('');
  const [activeBacklogs, setActiveBacklogs] = useState('');
  const [degree, setDegree] = useState('');
  const [graduationYear, setGraduationYear] = useState('');
  const [result, setResult] = useState(null);
  const [drives, setDrives] = useState([]);
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDrives = useCallback(async () => {
    setHistoryLoading(true);
    try {
      const res = await placementAPI.listDrives();
      if (res?.success && res.data?.drives) setDrives(res.data.drives);
    } catch {
      // keep silent history warning non-blocking
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDrives();
  }, [loadDrives]);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!noticeText.trim()) {
      setError('Paste a placement drive notice or job description first.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await placementAPI.analyzeDrive({
        notice_text: noticeText.trim(),
        cgpa,
        active_backlogs: activeBacklogs,
        degree,
        graduation_year: graduationYear,
      });
      if (res?.success && res.data) {
        setResult(res.data);
        loadDrives();
      } else {
        setError(res?.message || 'Unable to analyze placement drive notice.');
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to analyze placement notice.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem' }}>
      <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
        Placement Drive Intelligence
      </h1>
      <p style={{ color: 'var(--text-subtle)', marginBottom: '1.5rem', fontSize: '0.95rem' }}>
        Every eligibility rule is evaluated conservatively as <strong>Met</strong>, <strong>Not met</strong>, or <strong>Could not determine</strong>. Missing profile or notice fields are never assumed eligible.
      </p>

      {error && <div className="glass-card" style={{ borderColor: 'rgba(239,68,68,0.4)', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}

      <form className="glass-card" onSubmit={handleAnalyze} style={{ marginBottom: '1.5rem' }}>
        <div style={{ marginBottom: '0.9rem' }}>
          <label style={{ display: 'block', fontSize: '0.84rem', color: 'var(--text-subtle)', marginBottom: '0.35rem' }}>
            Paste Placement Notice / Job Description (treated strictly as data)
          </label>
          <textarea
            className="form-input"
            rows={6}
            value={noticeText}
            onChange={(e) => setNoticeText(e.target.value)}
            placeholder="Company: ...&#10;Role: ...&#10;Minimum CGPA: 7.5, No active backlogs, Eligible: B.Tech / MCA 2026..."
            style={{ width: '100%', resize: 'vertical' }}
          />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '0.75rem', marginBottom: '1rem' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.25rem' }}>Your CGPA (optional)</label>
            <input className="form-input" type="number" step="0.01" value={cgpa} onChange={(e) => setCgpa(e.target.value)} placeholder="e.g. 8.1" style={{ width: '100%' }} />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.25rem' }}>Active Backlogs (optional)</label>
            <input className="form-input" type="number" min="0" value={activeBacklogs} onChange={(e) => setActiveBacklogs(e.target.value)} placeholder="e.g. 0" style={{ width: '100%' }} />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.25rem' }}>Degree (optional)</label>
            <input className="form-input" value={degree} onChange={(e) => setDegree(e.target.value)} placeholder="e.g. B.Tech" style={{ width: '100%' }} />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.25rem' }}>Graduation Year (optional)</label>
            <input className="form-input" type="number" value={graduationYear} onChange={(e) => setGraduationYear(e.target.value)} placeholder="e.g. 2026" style={{ width: '100%' }} />
          </div>
        </div>

        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? 'Checking Eligibility…' : 'Analyze Eligibility'}
        </button>
      </form>

      {result && (
        <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '1rem' }}>
            <div>
              <h3 style={{ margin: 0 }}>{result.parsed_notice?.company || 'Company not extracted'} — {result.parsed_notice?.role || 'Role not extracted'}</h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', margin: '0.25rem 0 0' }}>{result.evaluation?.notice_safety}</p>
            </div>
            <strong style={{ fontSize: '1rem', color: result.evaluation?.overall_status === 'Eligible' ? 'var(--accent-green)' : (result.evaluation?.overall_status === 'Not eligible' ? '#f87171' : 'var(--accent-warning)') }}>
              Overall: {result.evaluation?.overall_status}
            </strong>
          </div>

          <div style={{ overflowX: 'auto', marginBottom: '1rem' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' }}>
              <thead>
                <tr style={{ textAlign: 'left', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                  <th style={{ padding: '0.5rem' }}>Criterion</th>
                  <th style={{ padding: '0.5rem' }}>Required</th>
                  <th style={{ padding: '0.5rem' }}>Your Value</th>
                  <th style={{ padding: '0.5rem' }}>Status</th>
                  <th style={{ padding: '0.5rem' }}>Explanation</th>
                </tr>
              </thead>
              <tbody>
                {(result.evaluation?.criteria || []).map((c) => {
                  const st = BADGE[c.status] || BADGE['Could not determine'];
                  return (
                    <tr key={c.criterion} style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                      <td style={{ padding: '0.5rem', fontWeight: 600 }}>{c.criterion}</td>
                      <td style={{ padding: '0.5rem' }}>{c.required}</td>
                      <td style={{ padding: '0.5rem' }}>{c.student_value === null || c.student_value === undefined ? '—' : c.student_value}</td>
                      <td style={{ padding: '0.5rem' }}>
                        <span style={{ padding: '0.2rem 0.55rem', borderRadius: '999px', fontSize: '0.78rem', fontWeight: 600, background: st.bg, color: st.color }}>
                          {c.status}
                        </span>
                      </td>
                      <td style={{ padding: '0.5rem', color: 'var(--text-subtle)' }}>{c.reason}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div style={{ fontSize: '0.88rem' }}>
            <div><strong>Matched Skills:</strong> {(result.evaluation?.matched_skills || []).join(', ') || 'None detected'}</div>
            <div><strong>Missing Skills to Revise:</strong> {(result.evaluation?.missing_skills || []).join(', ') || 'None detected'}</div>
            <div><strong>Extracted Rounds:</strong> {(result.parsed_notice?.selection_rounds || []).join(', ') || 'Not specified'}</div>
          </div>
        </div>
      )}

      <div className="glass-card">
        <h3 style={{ marginBottom: '0.75rem' }}>Recent Saved Placement Checks</h3>
        {historyLoading ? <LoadingSpinner message="Loading saved checks…" /> : drives.length === 0 ? (
          <p style={{ color: 'var(--text-subtle)', margin: 0 }}>No placement drive checks saved yet.</p>
        ) : (
          <div style={{ display: 'grid', gap: '0.6rem' }}>
            {drives.map((d) => (
              <div key={d.id} style={{ padding: '0.75rem', borderRadius: '8px', background: 'rgba(255,255,255,0.03)', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                <span><strong>{d.parsed_notice?.company || 'Notice'}</strong> — {d.parsed_notice?.role || 'Role unspecified'}</span>
                <span style={{ fontSize: '0.85rem', color: 'var(--text-subtle)' }}>{d.evaluation?.overall_status}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default PlacementPage;
