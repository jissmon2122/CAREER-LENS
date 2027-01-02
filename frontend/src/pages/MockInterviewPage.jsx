import React, { useEffect, useState, useCallback } from 'react';
import { careerAPI, interviewAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const MockInterviewPage = () => {
  const [tab, setTab] = useState('interview'); // interview | coach | history
  const [roles, setRoles] = useState([]);
  const [roleId, setRoleId] = useState('software_developer');
  const [category, setCategory] = useState('technical');
  const [difficulty, setDifficulty] = useState('intermediate');
  const [session, setSession] = useState(null);
  const [answers, setAnswers] = useState({});
  const [feedbacks, setFeedbacks] = useState({});
  const [listeningId, setListeningId] = useState('');
  const [history, setHistory] = useState({ sessions: [], answers: [] });
  const [loading, setLoading] = useState(false);
  const [submittingId, setSubmittingId] = useState('');
  const [error, setError] = useState('');

  // Communication coach state
  const [coachMode, setCoachMode] = useState('project_explanation');
  const [coachText, setCoachText] = useState('');
  const [coachResult, setCoachResult] = useState(null);

  useEffect(() => {
    careerAPI.getRoles().then((res) => {
      if (res?.success && res.data?.roles) setRoles(res.data.roles);
    }).catch(() => {});
  }, []);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await interviewAPI.getHistory();
      if (res?.success && res.data) setHistory(res.data);
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to load practice history.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (tab === 'history') loadHistory();
  }, [tab, loadHistory]);

  const handleStartSession = async () => {
    setLoading(true);
    setError('');
    setFeedbacks({});
    try {
      const res = await interviewAPI.createSession(roleId, category, 3, difficulty);
      if (res?.success && res.data) setSession(res.data);
      else setError(res?.message || 'Could not start interview session.');
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to create interview session.');
    } finally {
      setLoading(false);
    }
  };

  const handleVoiceInput = (questionId) => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      setError('Voice input is not supported in this browser. You can type your answer directly.');
      return;
    }
    setError('');
    const rec = new SpeechRec();
    rec.lang = 'en-IN';
    rec.interimResults = false;
    setListeningId(questionId);
    rec.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || '';
      if (transcript) {
        setAnswers((prev) => ({
          ...prev,
          [questionId]: `${prev[questionId] ? prev[questionId] + ' ' : ''}${transcript}`,
        }));
      }
    };
    rec.onerror = () => setError('Could not capture voice transcript. Please try typing your answer.');
    rec.onend = () => setListeningId('');
    rec.start();
  };

  const handleSubmitAnswer = async (q) => {
    const text = (answers[q.id] || '').trim();
    if (!text) {
      setError('Please enter your answer before requesting feedback.');
      return;
    }
    setSubmittingId(q.id);
    setError('');
    try {
      const res = await interviewAPI.submitAnswer({
        session_id: session?.id || '',
        question: q.question,
        answer: text,
        keywords: q.keywords,
      });
      if (res?.success && res.data) {
        setFeedbacks((prev) => ({ ...prev, [q.id]: res.data }));
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to evaluate answer.');
    } finally {
      setSubmittingId('');
    }
  };

  const handleCoachSubmit = async (e) => {
    e.preventDefault();
    if (!coachText.trim()) {
      setError('Please enter a draft message or explanation.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await interviewAPI.getCommunicationFeedback(coachMode, coachText.trim());
      if (res?.success && res.data) setCoachResult(res.data);
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to evaluate draft.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem' }}>
      <div style={{ marginBottom: '1.5rem' }}>
        <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
          Mock Interview &amp; Communication Coach
        </h1>
        <p style={{ color: 'var(--text-subtle)', fontSize: '0.95rem' }}>
          Practice role-specific questions with transparent rubric feedback. All scores are practice feedback only — never hiring probabilities or accent/demographic judgements.
        </p>
      </div>

      <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
        {[
          { id: 'interview', label: 'Mock Interview' },
          { id: 'coach', label: 'Communication Coach' },
          { id: 'history', label: 'Practice History' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            className={tab === t.id ? 'btn btn-primary' : 'btn btn-secondary'}
            onClick={() => { setTab(t.id); setError(''); }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="glass-card" style={{ borderColor: 'rgba(239,68,68,0.4)', marginBottom: '1rem', color: '#fca5a5' }}>
          {error}
        </div>
      )}

      {tab === 'interview' && (
        <div>
          <div className="glass-card" style={{ marginBottom: '1.5rem', display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
            <div style={{ minWidth: '220px', flex: 1 }}>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.35rem' }}>Target Role</label>
              <select className="form-input" value={roleId} onChange={(e) => setRoleId(e.target.value)} style={{ width: '100%' }}>
                {(roles.length ? roles : [
                  { role_id: 'software_developer', title: 'Software Developer' },
                  { role_id: 'data_analyst', title: 'Data Analyst' },
                  { role_id: 'ai_engineer', title: 'AI Engineer' },
                ]).map((r) => (
                  <option key={r.role_id} value={r.role_id}>{r.title}</option>
                ))}
              </select>
            </div>
            <div style={{ minWidth: '180px' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.35rem' }}>Category</label>
              <select className="form-input" value={category} onChange={(e) => setCategory(e.target.value)} style={{ width: '100%' }}>
                <option value="technical">Technical</option>
                <option value="hr">HR</option>
                <option value="mixed">Mixed (Tech + HR + Behavioural)</option>
                <option value="behavioural">Behavioural</option>
                <option value="project">Project-based</option>
                <option value="aptitude">Aptitude / Problem-solving</option>
              </select>
            </div>
            <div style={{ minWidth: '150px' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.35rem' }}>Difficulty</label>
              <select className="form-input" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} style={{ width: '100%' }}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <button type="button" className="btn btn-primary" onClick={handleStartSession} disabled={loading}>
              {loading ? 'Generating…' : 'Start Practice Session'}
            </button>
          </div>

          {loading && !session && <LoadingSpinner message="Generating practice questions…" />}

          {!loading && !session && (
            <div className="glass-card" style={{ color: 'var(--text-subtle)', textAlign: 'center', padding: '2.5rem' }}>
              Select a role and category, then click <strong>Start Practice Session</strong> to generate personalized questions grounded in your resume projects when available.
            </div>
          )}

          {session && (
            <div style={{ display: 'grid', gap: '1rem' }}>
              {session.mode_notice && (
                <div className="glass-card" style={{ fontSize: '0.85rem', color: 'var(--accent-warning)', borderColor: 'rgba(245,158,11,0.35)' }}>
                  <strong>Evaluator Mode:</strong> {session.mode_notice}
                </div>
              )}
              {(session.questions || []).map((q, idx) => {
                const fb = feedbacks[q.id];
                return (
                  <div key={q.id} className="glass-card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '0.6rem' }}>
                      <span style={{ fontSize: '0.8rem', color: 'var(--primary)', fontWeight: 600 }}>
                        Question {idx + 1} {q.personalized_from_resume ? '• Personalized from your resume' : ''}
                      </span>
                    </div>
                    <p style={{ fontWeight: 600, marginBottom: '0.75rem' }}>{q.question}</p>
                    <textarea
                      className="form-input"
                      rows={4}
                      placeholder="Write your structured answer here (e.g., context, steps/trade-offs, concrete example, outcome)…"
                      value={answers[q.id] || ''}
                      onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                      style={{ width: '100%', resize: 'vertical', marginBottom: '0.75rem' }}
                    />
                    <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={submittingId === q.id}
                        onClick={() => handleSubmitAnswer(q)}
                      >
                        {submittingId === q.id ? 'Evaluating…' : 'Evaluate Answer'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={listeningId === q.id}
                        onClick={() => handleVoiceInput(q.id)}
                      >
                        {listeningId === q.id ? 'Listening…' : '🎙 Voice Dictation'}
                      </button>
                    </div>

                    {fb && (
                      <div style={{ marginTop: '1rem', padding: '1rem', borderRadius: '10px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', marginBottom: '0.5rem' }}>
                          <strong>Practice Rubric Score: {fb.overall_score} / 100</strong>
                          <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>{fb.word_count} words</span>
                        </div>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.5rem', fontSize: '0.85rem', marginBottom: '0.75rem' }}>
                          <div>Relevance: {fb.rubric?.relevance_and_concepts}/30</div>
                          <div>Completeness: {fb.rubric?.completeness}/25</div>
                          <div>Structure: {fb.rubric?.structure_and_clarity}/25</div>
                          <div>Examples: {fb.rubric?.concrete_examples}/20</div>
                        </div>
                        {fb.strengths?.length > 0 && (
                          <p style={{ fontSize: '0.86rem', color: 'var(--accent-green)', marginBottom: '0.35rem' }}>
                            <strong>Strengths:</strong> {fb.strengths.join(' ')}
                          </p>
                        )}
                        {fb.weaknesses?.length > 0 && (
                          <p style={{ fontSize: '0.86rem', color: 'var(--accent-warning)', marginBottom: '0.35rem' }}>
                            <strong>Improve:</strong> {fb.weaknesses.join(' ')}
                          </p>
                        )}
                        {fb.follow_up_question && (
                          <p style={{ fontSize: '0.86rem', color: '#93c5fd', marginBottom: '0.35rem' }}>
                            <strong>{fb.follow_up_question}</strong>
                          </p>
                        )}
                        <p style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.5rem' }}>
                          {fb.fairness_notice} {fb.disclaimer}
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {tab === 'coach' && (
        <div className="glass-card">
          <form onSubmit={handleCoachSubmit}>
            <div style={{ marginBottom: '0.8rem' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.35rem' }}>Practice Mode</label>
              <select className="form-input" value={coachMode} onChange={(e) => setCoachMode(e.target.value)} style={{ maxWidth: '300px', width: '100%' }}>
                <option value="project_explanation">Project Explanation (STAR)</option>
                <option value="email">Professional Email</option>
                <option value="hr_intro">HR Self-Introduction</option>
                <option value="group_discussion">Group Discussion Point</option>
              </select>
            </div>
            <textarea
              className="form-input"
              rows={6}
              placeholder={coachMode === 'email' ? 'Dear Hiring Manager, ...' : 'Draft your explanation here…'}
              value={coachText}
              onChange={(e) => setCoachText(e.target.value)}
              style={{ width: '100%', resize: 'vertical', marginBottom: '0.8rem' }}
            />
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Checking…' : 'Check Structure & Clarity'}
            </button>
          </form>

          {coachResult && (
            <div style={{ marginTop: '1.2rem', padding: '1rem', borderRadius: '10px', background: 'rgba(255,255,255,0.04)' }}>
              <div style={{ fontWeight: 700, marginBottom: '0.5rem' }}>
                Structure Score: {coachResult.score} / 100 ({coachResult.word_count} words)
              </div>
              <ul style={{ margin: 0, paddingLeft: '1.2rem', fontSize: '0.9rem' }}>
                {(coachResult.checks || []).map((c) => (
                  <li key={c.criterion} style={{ color: c.met ? 'var(--accent-green)' : 'var(--accent-warning)' }}>
                    {c.met ? '✓' : '•'} {c.criterion}
                  </li>
                ))}
              </ul>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.6rem' }}>{coachResult.fairness_notice}</p>
            </div>
          )}
        </div>
      )}

      {tab === 'history' && (
        loading ? <LoadingSpinner message="Loading saved practice history…" /> : (
          <div style={{ display: 'grid', gap: '1rem' }}>
            {history.answers.length === 0 ? (
              <div className="glass-card" style={{ color: 'var(--text-subtle)', textAlign: 'center', padding: '2rem' }}>
                No evaluated answers saved yet. Complete a practice question in the Mock Interview tab.
              </div>
            ) : (
              history.answers.map((a) => (
                <div key={a.id} className="glass-card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
                    <strong style={{ fontSize: '0.95rem' }}>{a.question}</strong>
                    <span style={{ color: 'var(--primary)', fontWeight: 700 }}>{a.overall_score} / 100</span>
                  </div>
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-subtle)', margin: 0 }}>
                    {a.strengths?.join(' ')} {a.weaknesses?.join(' ')}
                  </p>
                </div>
              ))
            )}
          </div>
        )
      )}
    </div>
  );
};

export default MockInterviewPage;
