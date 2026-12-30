import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { adaptiveRoadmapAPI, careerAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const STATUS_STYLE = {
  completed: { bg: 'rgba(16, 185, 129, 0.14)', color: 'var(--accent-green)', label: 'Completed' },
  from_resume: { bg: 'rgba(59, 130, 246, 0.14)', color: '#60a5fa', label: 'In Resume' },
  in_progress: { bg: 'rgba(99, 102, 241, 0.15)', color: 'var(--primary)', label: 'In Progress' },
  ready: { bg: 'rgba(16, 185, 129, 0.08)', color: '#34d399', label: 'Ready Next' },
  locked: { bg: 'rgba(148, 163, 184, 0.12)', color: 'var(--text-subtle)', label: 'Locked (Prerequisites)' },
  needs_revision: { bg: 'rgba(239, 68, 68, 0.14)', color: 'var(--accent-pink)', label: 'Needs Revision' },
  recommended_revision: { bg: 'rgba(245, 158, 11, 0.14)', color: 'var(--accent-warning)', label: 'Prerequisite Refresher' },
};

const AdaptiveRoadmapPage = () => {
  const { roleId } = useParams();
  const navigate = useNavigate();
  const activeRole = roleId || 'software_developer';

  const [roles, setRoles] = useState([]);
  const [hoursPerWeek, setHoursPerWeek] = useState(8);
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [updatingSkill, setUpdatingSkill] = useState('');
  const [scoreInputs, setScoreInputs] = useState({});
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    careerAPI.getRoles().then((res) => {
      if (res?.success && res.data?.roles) setRoles(res.data.roles);
    }).catch(() => {});
  }, []);

  const loadRoadmap = useCallback(async (rid, hrs) => {
    setLoading(true);
    setError('');
    try {
      const res = await adaptiveRoadmapAPI.getRoadmap(rid, hrs);
      if (res?.success && res.data) {
        setRoadmap(res.data);
      } else {
        setError(res?.message || 'Unable to load adaptive roadmap.');
      }
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Failed to load roadmap.');
      setRoadmap(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRoadmap(activeRole, hoursPerWeek);
  }, [activeRole, hoursPerWeek, loadRoadmap]);

  const handleSetProgress = async (skill, status) => {
    setUpdatingSkill(skill);
    setNotice('');
    setError('');
    try {
      const res = await adaptiveRoadmapAPI.updateProgress(skill, status);
      if (res?.success) {
        setNotice(res.message);
        await loadRoadmap(activeRole, hoursPerWeek);
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to update progress.');
    } finally {
      setUpdatingSkill('');
    }
  };

  const handleLogScore = async (skill) => {
    const raw = scoreInputs[skill];
    const num = Number(raw);
    if (raw === undefined || raw === '' || Number.isNaN(num) || num < 0 || num > 100) {
      setError('Enter a practice assessment score between 0 and 100.');
      return;
    }
    setUpdatingSkill(skill);
    setNotice('');
    setError('');
    try {
      const res = await adaptiveRoadmapAPI.recordAssessment(skill, num);
      if (res?.success) {
        setNotice(res.message);
        setScoreInputs((prev) => ({ ...prev, [skill]: '' }));
        await loadRoadmap(activeRole, hoursPerWeek);
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to record assessment.');
    } finally {
      setUpdatingSkill('');
    }
  };

  return (
    <div className="container" style={{ padding: '2.5rem 1.5rem 4rem' }}>
      <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1 style={{ fontSize: '1.85rem', fontWeight: 800, marginBottom: '0.35rem' }}>
              🧭 Adaptive Learning Roadmap
            </h1>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem', margin: 0 }}>
              Prerequisite-sorted plan (topological DAG). Completing a skill unlocks downstream skills; scores under 60% trigger targeted revision.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <select
              className="input-field"
              value={activeRole}
              onChange={(e) => navigate(`/dashboard/adaptive-roadmap/${e.target.value}`)}
              style={{ padding: '0.45rem 0.75rem', fontSize: '0.88rem' }}
            >
              {(roles.length ? roles : [{ role_id: activeRole, title: activeRole.replace(/_/g, ' ') }]).map((r) => (
                <option key={r.role_id} value={r.role_id}>{r.title}</option>
              ))}
            </select>
            <label style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              Hrs/wk:
              <input
                type="number"
                min="1"
                max="40"
                className="input-field"
                value={hoursPerWeek}
                onChange={(e) => setHoursPerWeek(Math.max(1, Math.min(40, Number(e.target.value) || 8)))}
                style={{ width: '68px', padding: '0.4rem 0.5rem', fontSize: '0.85rem' }}
              />
            </label>
          </div>
        </div>

        {notice && (
          <div className="alert alert-success" style={{ marginTop: '1rem', marginBottom: 0 }}>
            {notice}
          </div>
        )}
        {error && (
          <div className="alert alert-danger" style={{ marginTop: '1rem', marginBottom: 0 }}>
            {error}
          </div>
        )}
      </div>

      {loading ? (
        <div className="glass-card" style={{ padding: '3rem', textAlign: 'center' }}>
          <LoadingSpinner text="Computing prerequisite graph and weekly schedule..." />
        </div>
      ) : !roadmap ? (
        <div className="glass-card" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
          No roadmap available for the selected role.
        </div>
      ) : (
        <>
          {/* Summary KPI Row */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
            <div className="glass-card" style={{ padding: '1rem 1.25rem' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-subtle)', textTransform: 'uppercase' }}>Progress</div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--accent-green)' }}>{roadmap.summary.completion_percent}%</div>
            </div>
            <div className="glass-card" style={{ padding: '1rem 1.25rem' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-subtle)', textTransform: 'uppercase' }}>Skills Ready</div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800 }}>{roadmap.summary.ready_to_learn}</div>
            </div>
            <div className="glass-card" style={{ padding: '1rem 1.25rem' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-subtle)', textTransform: 'uppercase' }}>Needs Revision</div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, color: roadmap.summary.needs_revision > 0 ? 'var(--accent-pink)' : '#fff' }}>{roadmap.summary.needs_revision}</div>
            </div>
            <div className="glass-card" style={{ padding: '1rem 1.25rem' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-subtle)', textTransform: 'uppercase' }}>Est. Time Left</div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800 }}>{roadmap.summary.estimated_remaining_hours}h</div>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-subtle)' }}>~{roadmap.summary.estimated_weeks} week(s)</div>
            </div>
          </div>

          {/* Monthly / Weekly Plan Summary */}
          {roadmap.monthly_plan && roadmap.monthly_plan.length > 0 && (
            <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '0.85rem' }}>Monthly Milestones</h3>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.75rem' }}>
                {roadmap.monthly_plan.map((m) => (
                  <div key={m.month} style={{ background: 'var(--bg-input)', border: '1px solid var(--border-color)', borderRadius: 'var(--radius-md)', padding: '0.85rem' }}>
                    <div style={{ fontWeight: 700, marginBottom: '0.25rem' }}>Month {m.month} ({m.planned_hours}h)</div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{m.skills.join(' → ')}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Ordered Skill Steps */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
            {(roadmap.ordered_steps || []).map((step) => {
              const st = STATUS_STYLE[step.status] || STATUS_STYLE.ready;
              const isBusy = updatingSkill === step.skill;
              return (
                <div key={step.skill} className="glass-card" style={{ padding: '1.25rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.25rem' }}>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-subtle)' }}>#{step.order}</span>
                        <strong style={{ fontSize: '1.1rem' }}>{step.skill}</strong>
                        <span className="badge" style={{ background: st.bg, color: st.color, fontSize: '0.72rem' }}>{st.label}</span>
                        <span style={{ fontSize: '0.72rem', color: 'var(--text-subtle)', textTransform: 'capitalize' }}>{step.level} • {step.estimated_hours}h</span>
                      </div>
                      <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>{step.reason}</div>
                      {step.prerequisites?.length > 0 && (
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)', marginTop: '0.25rem' }}>
                          Prerequisites: {step.prerequisites.join(', ')}
                        </div>
                      )}
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.35rem' }}>
                        <strong style={{ color: '#fff' }}>Exercise:</strong> {step.exercise}
                      </div>
                      {step.resources?.length > 0 && (
                        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginTop: '0.4rem' }}>
                          {step.resources.map((r) => (
                            <a key={r.url} href={r.url} target="_blank" rel="noopener noreferrer" style={{ fontSize: '0.78rem', color: 'var(--primary)', textDecoration: 'underline' }}>
                              ↗ {r.title} ({r.type})
                            </a>
                          ))}
                        </div>
                      )}
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', alignItems: 'flex-end' }}>
                      <div style={{ display: 'flex', gap: '0.4rem' }}>
                        <button
                          className="btn btn-secondary"
                          style={{ fontSize: '0.75rem', padding: '0.3rem 0.65rem' }}
                          disabled={isBusy}
                          onClick={() => handleSetProgress(step.skill, 'in_progress')}
                        >
                          Start
                        </button>
                        <button
                          className="btn btn-primary"
                          style={{ fontSize: '0.75rem', padding: '0.3rem 0.65rem' }}
                          disabled={isBusy}
                          onClick={() => handleSetProgress(step.skill, 'completed')}
                        >
                          Complete ✓
                        </button>
                      </div>
                      <div style={{ display: 'flex', gap: '0.3rem', alignItems: 'center' }}>
                        <input
                          type="number"
                          min="0"
                          max="100"
                          placeholder="Quiz %"
                          className="input-field"
                          value={scoreInputs[step.skill] ?? ''}
                          onChange={(e) => setScoreInputs((prev) => ({ ...prev, [step.skill]: e.target.value }))}
                          style={{ width: '74px', padding: '0.25rem 0.45rem', fontSize: '0.75rem' }}
                        />
                        <button
                          className="btn btn-secondary"
                          style={{ fontSize: '0.72rem', padding: '0.25rem 0.55rem' }}
                          disabled={isBusy}
                          onClick={() => handleLogScore(step.skill)}
                        >
                          Log
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <div style={{ marginTop: '1.25rem', fontSize: '0.78rem', color: 'var(--text-subtle)', textAlign: 'center' }}>
            {roadmap.resource_source_notice} {roadmap.disclaimer}
          </div>
        </>
      )}
    </div>
  );
};

export default AdaptiveRoadmapPage;
