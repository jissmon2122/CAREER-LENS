import React, { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { careerAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import ProjectsAndResourcesPanel from '../components/ProjectsAndResourcesPanel';

const ALGORITHMS = [
  { id: 'hybrid', label: 'Weighted Hybrid' },
  { id: 'skill_overlap', label: 'Weighted Skill Overlap' },
  { id: 'tfidf', label: 'TF-IDF Cosine' },
  { id: 'bm25', label: 'BM25 Ranking' },
  { id: 'sbert', label: 'Sentence-BERT' },
];

const CareerRecommendationsPage = () => {
  const [method, setMethod] = useState('hybrid');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusCode, setStatusCode] = useState('');
  const [data, setData] = useState(null);

  const loadRecommendations = useCallback(async (selectedMethod) => {
    setLoading(true);
    setError('');
    setStatusCode('');
    try {
      const res = await careerAPI.getRecommendations(selectedMethod);
      if (res?.success && res.data) {
        setData(res.data);
      } else {
        setError(res?.message || 'Unable to generate career recommendations.');
      }
    } catch (err) {
      const apiData = err.response?.data;
      setStatusCode(apiData?.status || '');
      setError(apiData?.message || err.message || 'Failed to load career recommendations.');
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRecommendations(method);
  }, [method, loadRecommendations]);

  const recs = data?.recommendations || [];
  const comp = data?.comparison_summary;

  return (
    <div className="container" style={{ padding: '2.5rem 1.5rem 4rem' }}>
      <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1 style={{ fontSize: '1.85rem', fontWeight: 800, marginBottom: '0.35rem' }}>
              🎯 Multi-Career Path Recommendations
            </h1>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem', margin: 0 }}>
              Compares 5 ranking algorithms using your analyzed resume skills and supporting evidence to suggest your top 5 career paths.
            </p>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }}>
            {ALGORITHMS.map((alg) => (
              <button
                key={alg.id}
                onClick={() => setMethod(alg.id)}
                className={method === alg.id ? 'btn btn-primary' : 'btn btn-secondary'}
                style={{ fontSize: '0.8rem', padding: '0.4rem 0.8rem' }}
                disabled={loading}
              >
                {alg.label}
              </button>
            ))}
          </div>
        </div>

        {comp?.sbert_note && (
          <div style={{ marginTop: '1rem', padding: '0.65rem 0.9rem', borderRadius: 'var(--radius-md)', background: 'rgba(245, 158, 11, 0.1)', borderLeft: '3px solid var(--accent-warning)', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            ℹ️ {comp.sbert_note}
          </div>
        )}
      </div>

      {loading ? (
        <div className="glass-card" style={{ padding: '3rem', textAlign: 'center' }}>
          <LoadingSpinner text="Comparing career roles across ranking algorithms..." />
        </div>
      ) : error ? (
        <div className="glass-card" style={{ padding: '2rem', textAlign: 'center' }}>
          <div className="alert alert-danger" style={{ justifyContent: 'center', marginBottom: '1rem' }}>
            {error}
          </div>
          {(statusCode === 'RESUME_REQUIRED' || statusCode === 'ANALYSIS_REQUIRED' || statusCode === 'INVALID_DOCUMENT') ? (
            <Link to="/resume-upload" className="btn btn-primary">
              Upload / Update Resume
            </Link>
          ) : (
            <button onClick={() => loadRecommendations(method)} className="btn btn-secondary">
              Retry
            </button>
          )}
        </div>
      ) : recs.length === 0 ? (
        <div className="glass-card" style={{ padding: '2.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
          No career recommendations available yet. Upload and analyze a resume on the Dashboard first.
        </div>
      ) : (
        <>
          {/* Side-by-side Algorithm Comparison Strip */}
          {comp?.top_3_by_algorithm && (
            <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '0.85rem' }}>
                Algorithm Comparison (Top 3 Ranked Roles)
              </h3>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.86rem', textAlign: 'left' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border-color)', color: 'var(--text-subtle)' }}>
                      <th style={{ padding: '0.5rem 0.75rem' }}>Algorithm</th>
                      <th style={{ padding: '0.5rem 0.75rem' }}>#1</th>
                      <th style={{ padding: '0.5rem 0.75rem' }}>#2</th>
                      <th style={{ padding: '0.5rem 0.75rem' }}>#3</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(comp.top_3_by_algorithm).map(([algKey, topList]) => (
                      <tr key={algKey} style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                        <td style={{ padding: '0.55rem 0.75rem', fontWeight: 700, color: algKey === method ? 'var(--primary)' : '#fff' }}>
                          {algKey}
                        </td>
                        <td style={{ padding: '0.55rem 0.75rem' }}>{topList?.[0] || '— (model not loaded)'}</td>
                        <td style={{ padding: '0.55rem 0.75rem' }}>{topList?.[1] || '—'}</td>
                        <td style={{ padding: '0.55rem 0.75rem' }}>{topList?.[2] || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Top 5 Career Cards */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {recs.map((role, idx) => {
              const bd = role.score_breakdown || {};
              return (
                <div key={role.role_id} className="glass-card" style={{ padding: '1.5rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem', marginBottom: '0.85rem' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.25rem' }}>
                        <span className="badge badge-primary">#{idx + 1}</span>
                        <h2 style={{ fontSize: '1.3rem', fontWeight: 800, margin: 0 }}>{role.title}</h2>
                        <span style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>{role.domain}</span>
                      </div>
                      <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', margin: 0, maxWidth: '720px' }}>
                        {role.description}
                      </p>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '2rem', fontWeight: 800, color: role.compatibility_score >= 60 ? 'var(--accent-green)' : role.compatibility_score >= 35 ? 'var(--accent-warning)' : 'var(--accent-pink)' }}>
                        {role.compatibility_score.toFixed(1)}%
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-subtle)' }}>Alignment Score ({bd.algorithm})</div>
                    </div>
                  </div>

                  {/* Numeric Score Breakdown */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '0.5rem', marginBottom: '1rem', padding: '0.75rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-input)', fontSize: '0.8rem' }}>
                    <div><span style={{ color: 'var(--text-subtle)' }}>Skill Overlap:</span> <strong>{bd.skill_overlap}%</strong></div>
                    <div><span style={{ color: 'var(--text-subtle)' }}>TF-IDF:</span> <strong>{bd.tfidf}%</strong></div>
                    <div><span style={{ color: 'var(--text-subtle)' }}>BM25:</span> <strong>{bd.bm25}%</strong></div>
                    <div><span style={{ color: 'var(--text-subtle)' }}>Sentence-BERT:</span> <strong>{bd.sbert !== null && bd.sbert !== undefined ? `${bd.sbert}%` : 'Not loaded'}</strong></div>
                    <div><span style={{ color: 'var(--text-subtle)' }}>Hybrid:</span> <strong>{bd.hybrid}%</strong></div>
                  </div>

                  {/* Why Recommended */}
                  <ul style={{ margin: '0 0 1rem', paddingLeft: '1.2rem', fontSize: '0.86rem', color: 'var(--text-muted)' }}>
                    {(role.reasons || []).map((r, i) => (
                      <li key={i} style={{ marginBottom: '0.2rem' }}>{r}</li>
                    ))}
                  </ul>

                  {/* Skills Grid */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem', marginBottom: '1rem' }}>
                    <div>
                      <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--accent-green)', marginBottom: '0.35rem', textTransform: 'uppercase' }}>
                        Matched Skills ({role.matched_skills?.length || 0})
                      </div>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                        {(role.matched_skills || []).length ? role.matched_skills.map((s) => (
                          <span key={s} className="badge badge-success" style={{ fontSize: '0.74rem' }}>{s}</span>
                        )) : <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>None detected</span>}
                      </div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--accent-pink)', marginBottom: '0.35rem', textTransform: 'uppercase' }}>
                        Missing Skills ({role.missing_skills?.length || 0})
                      </div>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                        {(role.missing_skills || []).slice(0, 8).map((s) => (
                          <span key={s} className="badge badge-pink" style={{ fontSize: '0.74rem' }}>{s}</span>
                        ))}
                      </div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--primary)', marginBottom: '0.35rem', textTransform: 'uppercase' }}>
                        Transferable Skills ({role.transferable_skills?.length || 0})
                      </div>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                        {(role.transferable_skills || []).length ? role.transferable_skills.map((s) => (
                          <span key={s} className="badge badge-primary" style={{ fontSize: '0.74rem' }}>{s}</span>
                        )) : <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>None listed</span>}
                      </div>
                    </div>
                  </div>

                  {/* Traceable Resume Evidence */}
                  {role.resume_evidence && role.resume_evidence.length > 0 && (
                    <div style={{ marginBottom: '0.85rem' }}>
                      <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-subtle)', marginBottom: '0.35rem', textTransform: 'uppercase' }}>
                        Resume Evidence
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                        {role.resume_evidence.slice(0, 3).map((ev, i) => (
                          <div key={i} style={{ fontSize: '0.8rem', background: 'rgba(255,255,255,0.03)', padding: '0.45rem 0.7rem', borderRadius: 'var(--radius-md)', borderLeft: '2px solid var(--primary)', color: 'var(--text-muted)' }}>
                            <strong style={{ color: '#fff' }}>{ev.skill}</strong> ({ev.section}): &ldquo;{ev.sentence}&rdquo;
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Qualifications & Development Steps */}
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', paddingTop: '0.75rem', borderTop: '1px solid var(--border-color)' }}>
                    <div><strong style={{ color: '#fff' }}>Typical Qualification:</strong> {role.required_qualifications}</div>
                    <div style={{ marginTop: '0.35rem' }}><strong style={{ color: '#fff' }}>Next Steps:</strong> {(role.development_steps || []).join(' • ')}</div>
                    <div style={{ marginTop: '0.65rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                      <span style={{ fontSize: '0.74rem', color: 'var(--text-subtle)' }}>{role.score_disclaimer}</span>
                      <Link
                        to={`/dashboard/adaptive-roadmap/${role.role_id}`}
                        className="btn btn-primary"
                        style={{ fontSize: '0.78rem', padding: '0.35rem 0.85rem' }}
                      >
                        Adaptive Roadmap →
                      </Link>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}

      <ProjectsAndResourcesPanel roleId={recs[0]?.role_id || ''} />
    </div>
  );
};

export default CareerRecommendationsPage;
