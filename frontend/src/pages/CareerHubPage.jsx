import React, { useEffect, useState, useCallback } from 'react';
import { careerOpsAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const CareerHubPage = () => {
  const [tab, setTab] = useState('missions'); // missions | applications | drift | benchmarking | opportunities
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [missionsData, setMissionsData] = useState(null);
  const [appsData, setAppsData] = useState({ applications: [], analytics: null });
  const [appForm, setAppForm] = useState({ company: '', role: '', stage: 'applied', outcome: 'pending', employer_feedback: '', resume_version: 'latest' });
  const [driftData, setDriftData] = useState(null);
  const [benchData, setBenchData] = useState(null);
  const [oppData, setOppData] = useState(null);

  const loadTab = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'missions') {
        const res = await careerOpsAPI.getTodayMissions();
        if (res?.success) setMissionsData(res.data);
      } else if (tab === 'applications') {
        const res = await careerOpsAPI.listApplications();
        if (res?.success) setAppsData(res.data);
      } else if (tab === 'drift') {
        const res = await careerOpsAPI.getSkillDrift();
        if (res?.success) setDriftData(res.data);
      } else if (tab === 'benchmarking') {
        const res = await careerOpsAPI.getPeerBenchmarking();
        if (res?.success) setBenchData(res.data);
      } else if (tab === 'opportunities') {
        const res = await careerOpsAPI.getOpportunityFeed();
        if (res?.success) setOppData(res.data);
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Unable to load section data.');
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => {
    loadTab();
  }, [loadTab]);

  const handleCompleteMission = async (missionId) => {
    try {
      await careerOpsAPI.completeMission(missionId);
      loadTab();
    } catch (err) {
      setError(err.response?.data?.message || 'Could not update mission status.');
    }
  };

  const handleAddApp = async (e) => {
    e.preventDefault();
    if (!appForm.company.trim() || !appForm.role.trim()) {
      setError('Company and role are required.');
      return;
    }
    setError('');
    try {
      await careerOpsAPI.addApplication(appForm);
      setAppForm({ company: '', role: '', stage: 'applied', outcome: 'pending', employer_feedback: '', resume_version: 'latest' });
      loadTab();
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to add application.');
    }
  };

  const handleDeleteApp = async (id) => {
    try {
      await careerOpsAPI.deleteApplication(id);
      loadTab();
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to delete application.');
    }
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem' }}>
      <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
        Career Operations Hub
      </h1>
      <p style={{ color: 'var(--text-subtle)', marginBottom: '1.25rem', fontSize: '0.95rem' }}>
        Daily missions, application tracking, real skill-drift monitoring, privacy-safe peer benchmarking, and opportunity discovery.
      </p>

      <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
        {[
          { id: 'missions', label: 'Daily Missions' },
          { id: 'applications', label: 'Applications' },
          { id: 'drift', label: 'Skill Drift' },
          { id: 'benchmarking', label: 'Peer Benchmarking' },
          { id: 'opportunities', label: 'Opportunity Agent' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            className={tab === t.id ? 'btn btn-primary' : 'btn btn-secondary'}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && <div className="glass-card" style={{ borderColor: 'rgba(239,68,68,0.4)', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}
      {loading && <LoadingSpinner message="Loading…" />}

      {!loading && tab === 'missions' && missionsData && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <div className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
            <div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)' }}>Adaptive Difficulty: <strong style={{ color: 'var(--primary)' }}>{missionsData.difficulty}</strong></div>
              <div style={{ fontSize: '0.86rem', color: 'var(--text-subtle)' }}>{missionsData.difficulty_reason}</div>
            </div>
            <div style={{ fontWeight: 700, fontSize: '1.1rem' }}>Streak: {missionsData.streak_days} day(s)</div>
          </div>
          {(missionsData.missions || []).map((m) => (
            <div key={m.id} className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '1rem' }}>{m.title}</h3>
                <p style={{ margin: '0.3rem 0', fontSize: '0.88rem', color: 'var(--text-subtle)' }}>{m.description}</p>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>{m.skill} • ~{m.estimated_minutes} min</span>
              </div>
              <button
                type="button"
                className={m.completed ? 'btn btn-secondary' : 'btn btn-primary'}
                disabled={m.completed}
                onClick={() => handleCompleteMission(m.id)}
              >
                {m.completed ? 'Completed ✓' : 'Mark Complete'}
              </button>
            </div>
          ))}
        </div>
      )}

      {!loading && tab === 'applications' && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <form className="glass-card" onSubmit={handleAddApp}>
            <h3 style={{ marginBottom: '0.75rem' }}>Log Job Application</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '0.75rem', marginBottom: '0.75rem' }}>
              <input className="form-input" placeholder="Company *" value={appForm.company} onChange={(e) => setAppForm({ ...appForm, company: e.target.value })} />
              <input className="form-input" placeholder="Role *" value={appForm.role} onChange={(e) => setAppForm({ ...appForm, role: e.target.value })} />
              <select className="form-input" value={appForm.stage} onChange={(e) => setAppForm({ ...appForm, stage: e.target.value })}>
                <option value="applied">Applied</option>
                <option value="assessment">Assessment</option>
                <option value="interview">Interview</option>
                <option value="offer">Offer</option>
                <option value="rejected">Rejected</option>
                <option value="withdrawn">Withdrawn</option>
              </select>
              <select className="form-input" value={appForm.outcome} onChange={(e) => setAppForm({ ...appForm, outcome: e.target.value })}>
                <option value="pending">Pending</option>
                <option value="selected">Selected</option>
                <option value="rejected">Rejected</option>
                <option value="no_response">No Response</option>
                <option value="withdrawn">Withdrawn</option>
              </select>
            </div>
            <input
              className="form-input"
              placeholder="Actual employer feedback (optional — leave blank if none provided)"
              value={appForm.employer_feedback}
              onChange={(e) => setAppForm({ ...appForm, employer_feedback: e.target.value })}
              style={{ width: '100%', marginBottom: '0.75rem' }}
            />
            <button type="submit" className="btn btn-primary">Save Application</button>
          </form>

          {appsData.analytics && (
            <div className="glass-card" style={{ fontSize: '0.88rem' }}>
              <strong>Total Tracked:</strong> {appsData.analytics.total_applications} •{' '}
              <strong>Recorded Feedback:</strong> {appsData.analytics.recorded_employer_feedback_count}
              <p style={{ margin: '0.4rem 0 0', fontSize: '0.8rem', color: 'var(--text-subtle)' }}>{appsData.analytics.rejection_reason_notice}</p>
            </div>
          )}

          {appsData.applications.length === 0 ? (
            <div className="glass-card" style={{ color: 'var(--text-subtle)', textAlign: 'center' }}>No applications recorded yet.</div>
          ) : (
            appsData.applications.map((a) => (
              <div key={a.id} className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center' }}>
                <div>
                  <strong>{a.company}</strong> — {a.role}{' '}
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>({a.stage} / {a.outcome})</span>
                  {a.employer_feedback && <div style={{ fontSize: '0.83rem', color: 'var(--text-subtle)' }}>Feedback: {a.employer_feedback}</div>}
                </div>
                <button type="button" className="btn btn-secondary" onClick={() => handleDeleteApp(a.id)}>Delete</button>
              </div>
            ))
          )}
        </div>
      )}

      {!loading && tab === 'drift' && driftData && (
        <div className="glass-card">
          {driftData.status === 'INSUFFICIENT_DATA' ? (
            <p style={{ color: 'var(--accent-warning)', margin: 0 }}>{driftData.message}</p>
          ) : (
            <div>
              <p style={{ fontSize: '0.84rem', color: 'var(--accent-warning)', marginBottom: '0.8rem' }}>{driftData.sampling_skew_warning}</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
                <div>
                  <h4 style={{ color: 'var(--accent-green)' }}>Growing Mentions (pp)</h4>
                  {(driftData.growing || []).map((g) => (
                    <div key={g.skill} style={{ fontSize: '0.88rem', padding: '0.25rem 0' }}>{g.skill}: +{g.delta_pct_points} pp</div>
                  ))}
                </div>
                <div>
                  <h4 style={{ color: '#f87171' }}>Declining Mentions (pp)</h4>
                  {(driftData.declining || []).map((d) => (
                    <div key={d.skill} style={{ fontSize: '0.88rem', padding: '0.25rem 0' }}>{d.skill}: {d.delta_pct_points} pp</div>
                  ))}
                </div>
              </div>
              {driftData.roadmap_alerts?.length > 0 && (
                <div style={{ marginTop: '1rem' }}>
                  <h4>Roadmap Update Alerts</h4>
                  <ul style={{ margin: 0, paddingLeft: '1.2rem', fontSize: '0.86rem' }}>
                    {driftData.roadmap_alerts.map((al) => <li key={al}>{al}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {!loading && tab === 'benchmarking' && benchData && (
        <div className="glass-card">
          <h3>{benchData.cohort_label}</h3>
          {benchData.hidden ? (
            <p style={{ color: 'var(--accent-warning)', margin: 0 }}>
              🔒 {benchData.message}
            </p>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '1rem' }}>
              <div>Your Score: <strong>{benchData.your_score}%</strong></div>
              <div>Cohort Mean: <strong>{benchData.cohort_mean}%</strong></div>
              <div>Cohort Median: <strong>{benchData.cohort_median}%</strong></div>
              <div>Percentile: <strong>{benchData.percentile}th</strong></div>
              <div style={{ gridColumn: '1 / -1', fontSize: '0.82rem', color: 'var(--text-subtle)' }}>{benchData.privacy_notice}</div>
            </div>
          )}
        </div>
      )}

      {!loading && tab === 'opportunities' && oppData && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <div className="glass-card" style={{ fontSize: '0.85rem', color: 'var(--text-subtle)' }}>
            Matched for target role: <strong>{oppData.target_role_queried}</strong>. {oppData.auto_apply_notice}
          </div>
          {(oppData.opportunities || []).length === 0 ? (
            <div className="glass-card" style={{ color: 'var(--text-subtle)', textAlign: 'center' }}>
              No matching verified opportunities currently available in database.
            </div>
          ) : (
            oppData.opportunities.map((o) => (
              <div key={o.job_id} className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1rem' }}>{o.title} — {o.company}</h3>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', margin: '0.2rem 0' }}>
                    {o.location} • Source: {o.source} {o.collected_at ? `• ${String(o.collected_at).slice(0, 10)}` : ''}
                  </div>
                  <p style={{ margin: '0.35rem 0 0', fontSize: '0.86rem' }}>{o.summary}</p>
                </div>
                {o.application_url && (
                  <a href={o.application_url} target="_blank" rel="noopener noreferrer" className="btn btn-secondary" style={{ alignSelf: 'center' }}>
                    View Listing ↗
                  </a>
                )}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default CareerHubPage;
