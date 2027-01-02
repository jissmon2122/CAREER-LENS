import React, { useEffect, useState, useCallback } from 'react';
import { skillProofAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const STATUS_STYLE = {
  Verified: { bg: 'rgba(16,185,129,0.16)', color: 'var(--accent-green)' },
  'Partially Verified': { bg: 'rgba(59,130,246,0.16)', color: '#60a5fa' },
  'Evidence Submitted': { bg: 'rgba(139,92,246,0.16)', color: '#c4b5fd' },
  'Assessment Pending': { bg: 'rgba(245,158,11,0.16)', color: 'var(--accent-warning)' },
  'Resume Claimed': { bg: 'rgba(148,163,184,0.16)', color: '#cbd5e1' },
  'Not Verified': { bg: 'rgba(239,68,68,0.16)', color: '#f87171' },
  'Verification Unavailable': { bg: 'rgba(245,158,11,0.12)', color: '#fcd34d' },
};

const SkillProofPage = () => {
  const [tab, setTab] = useState('status'); // status | assessments | certificates
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [statusData, setStatusData] = useState(null);
  const [catalogData, setCatalogData] = useState(null);
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [quizResult, setQuizResult] = useState(null);
  const [submittingQuiz, setSubmittingQuiz] = useState(false);

  const [certs, setCerts] = useState([]);
  const [certForm, setCertForm] = useState({
    title: '',
    issuer: '',
    skills: '',
    issue_date: '',
    expiry_date: '',
    credential_id: '',
    credential_url: '',
  });
  const [certFile, setCertFile] = useState(null);
  const [submittingCert, setSubmittingCert] = useState(false);

  const loadTab = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'status') {
        const res = await skillProofAPI.getStatus();
        if (res?.success) setStatusData(res.data);
      } else if (tab === 'assessments') {
        const res = await skillProofAPI.listAssessments();
        if (res?.success) setCatalogData(res.data);
      } else if (tab === 'certificates') {
        const res = await skillProofAPI.listCertificates();
        if (res?.success) setCerts(res.data.certificates || []);
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Unable to load SkillProof data.');
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => {
    loadTab();
  }, [loadTab]);

  const startAssessment = async (skill, level) => {
    setLoading(true);
    setError('');
    setNotice('');
    setQuizResult(null);
    setQuizAnswers({});
    try {
      const res = await skillProofAPI.getAssessment(skill, level);
      if (res?.success && res.data) {
        setActiveQuiz(res.data);
        setTab('assessments');
      } else {
        setError(res?.message || 'Assessment not available.');
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to load assessment.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitQuiz = async (e) => {
    e.preventDefault();
    if (!activeQuiz) return;
    setSubmittingQuiz(true);
    setError('');
    try {
      const res = await skillProofAPI.submitAssessment(activeQuiz.skill, activeQuiz.level, quizAnswers);
      if (res?.success && res.data) {
        setQuizResult(res.data);
        setNotice(`Assessment graded: ${res.data.resulting_status} (${res.data.score_pct}%). Job matching & readiness updated.`);
        loadTab();
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to submit assessment.');
    } finally {
      setSubmittingQuiz(false);
    }
  };

  const handleSubmitCert = async (e) => {
    e.preventDefault();
    setSubmittingCert(true);
    setError('');
    setNotice('');
    try {
      let res;
      if (certFile) {
        const fd = new FormData();
        Object.entries(certForm).forEach(([k, v]) => fd.append(k, v));
        fd.append('file', certFile);
        res = await skillProofAPI.submitCertificate(fd, true);
      } else {
        res = await skillProofAPI.submitCertificate(certForm, false);
      }
      if (res?.success && res.data) {
        setNotice(`Certificate evaluated: ${res.data.verification_status}`);
        setCertForm({ title: '', issuer: '', skills: '', issue_date: '', expiry_date: '', credential_id: '', credential_url: '' });
        setCertFile(null);
        loadTab();
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to submit certificate.');
    } finally {
      setSubmittingCert(false);
    }
  };

  const renderBadge = (status) => {
    const st = STATUS_STYLE[status] || STATUS_STYLE['Resume Claimed'];
    return (
      <span style={{ padding: '0.2rem 0.6rem', borderRadius: '999px', fontSize: '0.76rem', fontWeight: 600, background: st.bg, color: st.color, whiteSpace: 'nowrap' }}>
        {status}
      </span>
    );
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem' }}>
      <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
        SkillProof — AI Skill Verification
      </h1>
      <p style={{ color: 'var(--text-subtle)', marginBottom: '1.25rem', fontSize: '0.95rem' }}>
        Verify claimed skills through CareerLens internal assessments or submitted certificate evidence. Resume extraction alone never marks a skill as Verified.
      </p>

      <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
        {[
          { id: 'status', label: 'Verification Matrix (7 Statuses)' },
          { id: 'assessments', label: 'SkillProof Assessments' },
          { id: 'certificates', label: 'Certificate Verification' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            className={tab === t.id ? 'btn btn-primary' : 'btn btn-secondary'}
            onClick={() => { setTab(t.id); setError(''); setActiveQuiz(null); setQuizResult(null); }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && <div className="glass-card" style={{ borderColor: 'rgba(239,68,68,0.4)', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}
      {notice && <div className="glass-card" style={{ borderColor: 'rgba(16,185,129,0.4)', color: 'var(--accent-green)', marginBottom: '1rem' }}>{notice}</div>}
      {loading && <LoadingSpinner message="Loading SkillProof…" />}

      {!loading && tab === 'status' && statusData && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <div className="glass-card" style={{ fontSize: '0.84rem', color: 'var(--accent-warning)', borderColor: 'rgba(245,158,11,0.35)' }}>
            {statusData.honesty_notice}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.85rem' }}>
            <div className="glass-card"><div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>Tracked Skills</div><div style={{ fontSize: '1.6rem', fontWeight: 700 }}>{statusData.summary?.total_skills_tracked}</div></div>
            <div className="glass-card"><div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>Verified</div><div style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--accent-green)' }}>{statusData.summary?.verified_count}</div></div>
            <div className="glass-card"><div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>Partially Verified</div><div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#60a5fa' }}>{statusData.summary?.partially_verified_count}</div></div>
            <div className="glass-card"><div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>Verified Coverage</div><div style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--primary)' }}>{statusData.summary?.verified_coverage_pct}%</div></div>
          </div>

          <div className="glass-card">
            <h3 style={{ marginBottom: '0.75rem' }}>Per-Skill Verification Breakdown</h3>
            {(statusData.skills || []).length === 0 ? (
              <p style={{ color: 'var(--text-subtle)', margin: 0 }}>Upload a resume or take a SkillProof assessment to populate your verification matrix.</p>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }}>
                  <thead>
                    <tr style={{ textAlign: 'left', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                      <th style={{ padding: '0.5rem' }}>Skill</th>
                      <th style={{ padding: '0.5rem' }}>Status</th>
                      <th style={{ padding: '0.5rem' }}>Evidence / Reason</th>
                      <th style={{ padding: '0.5rem' }}>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {statusData.skills.map((s) => (
                      <tr key={s.skill} style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                        <td style={{ padding: '0.55rem', fontWeight: 600 }}>{s.skill}</td>
                        <td style={{ padding: '0.55rem' }}>{renderBadge(s.status)}</td>
                        <td style={{ padding: '0.55rem', color: 'var(--text-subtle)' }}>
                          <div>{s.reason}</div>
                          {s.resume_evidence_sentence && <div style={{ fontSize: '0.78rem', marginTop: '0.2rem', fontStyle: 'italic' }}>&ldquo;{s.resume_evidence_sentence}&rdquo;</div>}
                        </td>
                        <td style={{ padding: '0.55rem' }}>
                          {s.assessment_available ? (
                            <button type="button" className="btn btn-secondary" style={{ fontSize: '0.78rem', padding: '0.3rem 0.65rem' }} onClick={() => startAssessment(s.assessment_skill_name, 'intermediate')}>
                              Take Quiz
                            </button>
                          ) : (
                            <span style={{ fontSize: '0.76rem', color: 'var(--text-subtle)' }}>No quiz yet</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {statusData.aspirational_mentions_excluded?.length > 0 && (
            <div className="glass-card">
              <h4 style={{ marginBottom: '0.4rem' }}>Excluded Aspirational (&ldquo;Want to Learn&rdquo;) Mentions</h4>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.5rem' }}>
                These skills were mentioned only as learning goals and were intentionally NOT counted as possessed skills:
              </p>
              <ul style={{ margin: 0, paddingLeft: '1.2rem', fontSize: '0.85rem' }}>
                {statusData.aspirational_mentions_excluded.map((m, idx) => (
                  <li key={idx}><strong>{m.skill}</strong>: &ldquo;{m.evidence}&rdquo;</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {!loading && tab === 'assessments' && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          {activeQuiz ? (
            <div className="glass-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '1rem' }}>
                <h3 style={{ margin: 0 }}>{activeQuiz.skill} — {activeQuiz.level.toUpperCase()} Assessment</h3>
                <button type="button" className="btn btn-secondary" onClick={() => { setActiveQuiz(null); setQuizResult(null); }}>Back to Catalog</button>
              </div>

              {quizResult ? (
                <div>
                  <div style={{ padding: '1rem', borderRadius: '10px', background: 'rgba(255,255,255,0.04)', marginBottom: '1rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '0.4rem' }}>
                      <strong style={{ fontSize: '1.2rem' }}>Score: {quizResult.score_pct}% ({quizResult.correct_count}/{quizResult.total_questions})</strong>
                      {renderBadge(quizResult.resulting_status)}
                    </div>
                    <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-subtle)' }}>{quizResult.verification_reason}</p>
                    <p style={{ margin: '0.35rem 0 0', fontSize: '0.78rem', color: 'var(--text-subtle)' }}>{quizResult.disclaimer}</p>
                  </div>
                  {(quizResult.feedback || []).map((item, i) => (
                    <div key={item.id} style={{ padding: '0.8rem', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                      <div style={{ fontWeight: 600 }}>{i + 1}. {item.question}</div>
                      <div style={{ fontSize: '0.85rem', color: item.is_correct ? 'var(--accent-green)' : '#f87171' }}>
                        {item.is_correct ? '✓ Correct' : `✗ Your answer: ${item.submitted || 'Unanswered'} | Correct: ${item.correct_answer}`}
                      </div>
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)' }}>{item.explanation}</div>
                    </div>
                  ))}
                  <button type="button" className="btn btn-primary" style={{ marginTop: '1rem' }} onClick={() => startAssessment(activeQuiz.skill, activeQuiz.level)}>
                    Retake Assessment
                  </button>
                </div>
              ) : (
                <form onSubmit={handleSubmitQuiz}>
                  {activeQuiz.questions.map((q, idx) => (
                    <div key={q.id} style={{ marginBottom: '1.25rem', paddingBottom: '1rem', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                      <p style={{ fontWeight: 600, marginBottom: '0.5rem' }}>{idx + 1}. {q.question} <span style={{ fontSize: '0.72rem', color: 'var(--text-subtle)' }}>({q.type})</span></p>
                      <div style={{ display: 'grid', gap: '0.35rem' }}>
                        {q.options.map((opt) => (
                          <label key={opt} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', fontSize: '0.9rem' }}>
                            <input
                              type="radio"
                              name={q.id}
                              checked={quizAnswers[q.id] === opt}
                              onChange={() => setQuizAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                            />
                            <span>{opt}</span>
                          </label>
                        ))}
                      </div>
                    </div>
                  ))}
                  <button type="submit" className="btn btn-primary" disabled={submittingQuiz}>
                    {submittingQuiz ? 'Grading…' : 'Submit Answers & Update Verification'}
                  </button>
                </form>
              )}
            </div>
          ) : (
            <>
              {catalogData?.grading_note && (
                <div className="glass-card" style={{ fontSize: '0.85rem', color: 'var(--text-subtle)' }}>{catalogData.grading_note}</div>
              )}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
                {(catalogData?.assessments || []).map((item) => (
                  <div key={item.skill} className="glass-card">
                    <h3 style={{ marginBottom: '0.75rem' }}>{item.skill}</h3>
                    <div style={{ display: 'grid', gap: '0.5rem' }}>
                      {item.levels.map((lvl) => (
                        <div key={lvl.level} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', padding: '0.45rem 0', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                          <div>
                            <div style={{ textTransform: 'capitalize', fontWeight: 600, fontSize: '0.9rem' }}>{lvl.level}</div>
                            <div style={{ fontSize: '0.76rem', color: 'var(--text-subtle)' }}>
                              {lvl.question_count} Qs {lvl.best_score_pct !== null ? `• Best: ${lvl.best_score_pct}%` : '• Not attempted'}
                            </div>
                          </div>
                          <button type="button" className="btn btn-secondary" style={{ fontSize: '0.78rem', padding: '0.3rem 0.65rem' }} onClick={() => startAssessment(item.skill, lvl.level)}>
                            {lvl.attempted ? 'Retake' : 'Start'}
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
              {catalogData?.recent_attempts?.length > 0 && (
                <div className="glass-card">
                  <h4 style={{ marginBottom: '0.5rem' }}>Recent Assessment History</h4>
                  <div style={{ display: 'grid', gap: '0.4rem', fontSize: '0.86rem' }}>
                    {catalogData.recent_attempts.map((a) => (
                      <div key={a.id} style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                        <span><strong>{a.skill}</strong> ({a.level}) — {a.score_pct}%</span>
                        {renderBadge(a.resulting_status)}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {!loading && tab === 'certificates' && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <form className="glass-card" onSubmit={handleSubmitCert}>
            <h3 style={{ marginBottom: '0.4rem' }}>Submit External Certification Evidence</h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.9rem' }}>
              Expired or suspicious/incomplete certificates are flagged automatically. Without an authorized issuer API, valid submissions are marked <strong>Evidence Submitted</strong> (never falsely claiming practical mastery).
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.75rem', marginBottom: '0.75rem' }}>
              <input className="form-input" placeholder="Certificate Title" value={certForm.title} onChange={(e) => setCertForm({ ...certForm, title: e.target.value })} />
              <input className="form-input" placeholder="Issuing Organization (e.g. NPTEL, AWS)" value={certForm.issuer} onChange={(e) => setCertForm({ ...certForm, issuer: e.target.value })} />
              <input className="form-input" placeholder="Skills (comma-separated, e.g. Python, SQL)" value={certForm.skills} onChange={(e) => setCertForm({ ...certForm, skills: e.target.value })} />
              <input className="form-input" type="date" title="Issue Date" value={certForm.issue_date} onChange={(e) => setCertForm({ ...certForm, issue_date: e.target.value })} />
              <input className="form-input" type="date" title="Expiry Date (optional)" value={certForm.expiry_date} onChange={(e) => setCertForm({ ...certForm, expiry_date: e.target.value })} />
              <input className="form-input" placeholder="Credential ID (optional)" value={certForm.credential_id} onChange={(e) => setCertForm({ ...certForm, credential_id: e.target.value })} />
            </div>
            <input className="form-input" placeholder="HTTPS Credential URL (optional)" value={certForm.credential_url} onChange={(e) => setCertForm({ ...certForm, credential_url: e.target.value })} style={{ width: '100%', marginBottom: '0.75rem' }} />
            <div style={{ marginBottom: '0.9rem' }}>
              <label style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', display: 'block', marginBottom: '0.25rem' }}>Optional Certificate File (.pdf, .docx, .txt — max 5 MB)</label>
              <input type="file" accept=".pdf,.docx,.txt" onChange={(e) => setCertFile(e.target.files?.[0] || null)} />
            </div>
            <button type="submit" className="btn btn-primary" disabled={submittingCert}>
              {submittingCert ? 'Evaluating…' : 'Submit Certificate'}
            </button>
          </form>

          <div className="glass-card">
            <h3 style={{ marginBottom: '0.75rem' }}>Submitted Certificates</h3>
            {certs.length === 0 ? (
              <p style={{ color: 'var(--text-subtle)', margin: 0 }}>No certificates submitted yet.</p>
            ) : (
              <div style={{ display: 'grid', gap: '0.75rem' }}>
                {certs.map((c) => (
                  <div key={c.id} style={{ padding: '0.85rem', borderRadius: '8px', background: 'rgba(255,255,255,0.03)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.3rem' }}>
                      <strong>{c.title || 'Untitled'} — {c.issuer || 'Unknown issuer'}</strong>
                      {renderBadge(c.verification_status)}
                    </div>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)' }}>{c.verification_reason}</div>
                    {c.flags?.length > 0 && (
                      <div style={{ fontSize: '0.78rem', color: 'var(--accent-warning)', marginTop: '0.3rem' }}>
                        Flags: {c.flags.join(' • ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default SkillProofPage;
