import React, { useEffect, useState, useCallback } from 'react';
import { careerAPI, careerTwinAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const EmployabilityPage = () => {
  const [tab, setTab] = useState('readiness'); // readiness | twin | simulator | proof
  const [roles, setRoles] = useState([]);
  const [roleId, setRoleId] = useState('software_developer');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [summary, setSummary] = useState(null);
  const [twin, setTwin] = useState(null);
  const [consent, setConsent] = useState(false);
  const [declaredInput, setDeclaredInput] = useState('');
  const [targetRolesInput, setTargetRolesInput] = useState('');

  const [simSkills, setSimSkills] = useState('Power BI, SQL, Tableau');
  const [simResult, setSimResult] = useState(null);
  const [proofData, setProofData] = useState(null);

  useEffect(() => {
    careerAPI.getRoles().then((res) => {
      if (res?.success && res.data?.roles) setRoles(res.data.roles);
    }).catch(() => {});
  }, []);

  const loadTab = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'readiness') {
        const res = await careerTwinAPI.getEmployabilitySummary(roleId);
        if (res?.success) setSummary(res.data);
      } else if (tab === 'twin') {
        const res = await careerTwinAPI.getTwin();
        if (res?.success) {
          setTwin(res.data);
          setConsent(Boolean(res.data.consent_granted));
          setDeclaredInput((res.data.declared_skills || []).join(', '));
          setTargetRolesInput((res.data.target_roles || []).join(', '));
        }
      } else if (tab === 'proof') {
        const res = await careerTwinAPI.getSkillProof();
        if (res?.success) setProofData(res.data);
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Unable to load career intelligence data.');
    } finally {
      setLoading(false);
    }
  }, [tab, roleId]);

  useEffect(() => {
    if (tab !== 'simulator') loadTab();
    else setLoading(false);
  }, [tab, loadTab]);

  const handleSaveTwin = async (e) => {
    e.preventDefault();
    setNotice('');
    setError('');
    try {
      const payload = {
        consent_granted: consent,
        declared_skills: declaredInput.split(',').map((s) => s.trim()).filter(Boolean),
        target_roles: targetRolesInput.split(',').map((s) => s.trim()).filter(Boolean),
      };
      const res = await careerTwinAPI.updateTwin(payload);
      if (res?.success) {
        setNotice('Career Twin preferences saved.');
        loadTab();
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to save Career Twin.');
    }
  };

  const handleDeleteTwin = async () => {
    setNotice('');
    setError('');
    try {
      await careerTwinAPI.deleteTwin();
      setNotice('Career Twin preferences deleted.');
      loadTab();
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to delete preferences.');
    }
  };

  const handleSimulate = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await careerTwinAPI.simulateWhatIf(simSkills, roleId);
      if (res?.success) setSimResult(res.data);
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to run What-If simulation.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem' }}>
      <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
        Employability, Career Twin &amp; What-If Simulator
      </h1>
      <p style={{ color: 'var(--text-subtle)', marginBottom: '1.25rem', fontSize: '0.95rem' }}>
        Track preparation readiness with full explanations, manage your consented Career Twin profile, simulate new skills safely, and review honest skill proof tiers.
      </p>

      <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
        {[
          { id: 'readiness', label: 'Readiness Summary' },
          { id: 'twin', label: 'Career Twin' },
          { id: 'simulator', label: 'What-If Simulator' },
          { id: 'proof', label: 'Skill Proof Matrix' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            className={tab === t.id ? 'btn btn-primary' : 'btn btn-secondary'}
            onClick={() => { setTab(t.id); setError(''); setNotice(''); }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && <div className="glass-card" style={{ borderColor: 'rgba(239,68,68,0.4)', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}
      {notice && <div className="glass-card" style={{ borderColor: 'rgba(16,185,129,0.4)', color: 'var(--accent-green)', marginBottom: '1rem' }}>{notice}</div>}

      {loading ? <LoadingSpinner message="Loading career intelligence…" /> : null}

      {!loading && tab === 'readiness' && summary && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <div className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
            <div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)' }}>Composite Practice Readiness</div>
              <div style={{ fontSize: '2.2rem', fontWeight: 800, color: 'var(--primary)' }}>
                {summary.composite_practice_readiness}%
              </div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-subtle)' }}>{summary.disclaimer}</div>
            </div>
            <div style={{ minWidth: '220px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.3rem' }}>Target Role</label>
              <select className="form-input" value={roleId} onChange={(e) => setRoleId(e.target.value)} style={{ width: '100%' }}>
                {(roles.length ? roles : [{ role_id: 'software_developer', title: 'Software Developer' }]).map((r) => (
                  <option key={r.role_id} value={r.role_id}>{r.title}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="glass-card">
            <h3 style={{ marginBottom: '0.4rem' }}>Recommended Next Focus</h3>
            <p style={{ margin: 0 }}>{summary.recommended_next_focus}</p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
            {(summary.components || []).map((c) => (
              <div key={c.component} className="glass-card">
                <div style={{ fontSize: '0.85rem', color: 'var(--text-subtle)' }}>{c.component}</div>
                <div style={{ fontSize: '1.6rem', fontWeight: 700, margin: '0.2rem 0' }}>
                  {c.score === null || c.score === undefined ? 'Not logged' : `${c.score}%`}
                </div>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-subtle)', margin: 0 }}>{c.explanation}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && tab === 'twin' && twin && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <form className="glass-card" onSubmit={handleSaveTwin}>
            <h3 style={{ marginBottom: '0.75rem' }}>Consented Career Twin Settings</h3>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.9rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>I consent to maintaining my digital Career Twin profile from my resume, progress, and declared preferences.</span>
            </label>
            <div style={{ marginBottom: '0.8rem' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.3rem' }}>Target Role IDs (comma-separated)</label>
              <input className="form-input" value={targetRolesInput} onChange={(e) => setTargetRolesInput(e.target.value)} placeholder="data_analyst, ai_engineer" style={{ width: '100%' }} />
            </div>
            <div style={{ marginBottom: '1rem' }}>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-subtle)', marginBottom: '0.3rem' }}>Self-Declared Skills (comma-separated; kept distinct from resume evidence)</label>
              <input className="form-input" value={declaredInput} onChange={(e) => setDeclaredInput(e.target.value)} placeholder="Excel, SQL, Git" style={{ width: '100%' }} />
            </div>
            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              <button type="submit" className="btn btn-primary">Save Career Twin</button>
              <button type="button" className="btn btn-secondary" onClick={handleDeleteTwin}>Delete Saved Preferences</button>
            </div>
          </form>

          <div className="glass-card">
            <h3 style={{ marginBottom: '0.5rem' }}>Synced Profile Counts</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.75rem', fontSize: '0.9rem' }}>
              <div>Learning Progress: <strong>{twin.counts?.progress_records ?? 0}</strong></div>
              <div>Practice Assessments: <strong>{twin.counts?.assessments ?? 0}</strong></div>
              <div>Interview Answers: <strong>{twin.counts?.interview_answers ?? 0}</strong></div>
              <div>Applications Tracked: <strong>{twin.counts?.applications ?? 0}</strong></div>
            </div>
          </div>
        </div>
      )}

      {!loading && tab === 'simulator' && (
        <div style={{ display: 'grid', gap: '1rem' }}>
          <form className="glass-card" onSubmit={handleSimulate}>
            <h3 style={{ marginBottom: '0.4rem' }}>Simulate Adding Skills (Does Not Modify Your Resume)</h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-subtle)', marginBottom: '0.8rem' }}>
              Ask: &ldquo;What happens if I learn Power BI and Snowflake?&rdquo;
            </p>
            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
              <div style={{ flex: 2, minWidth: '220px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.3rem' }}>Hypothetical Skills to Add</label>
                <input className="form-input" value={simSkills} onChange={(e) => setSimSkills(e.target.value)} style={{ width: '100%' }} />
              </div>
              <div style={{ flex: 1, minWidth: '180px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.3rem' }}>Focus Role</label>
                <select className="form-input" value={roleId} onChange={(e) => setRoleId(e.target.value)} style={{ width: '100%' }}>
                  {(roles.length ? roles : [{ role_id: 'data_analyst', title: 'Data Analyst' }]).map((r) => (
                    <option key={r.role_id} value={r.role_id}>{r.title}</option>
                  ))}
                </select>
              </div>
              <button type="submit" className="btn btn-primary">Run Simulation</button>
            </div>
          </form>

          {simResult && (
            <div className="glass-card">
              <p style={{ fontSize: '0.85rem', color: 'var(--accent-warning)', marginBottom: '0.75rem' }}>{simResult.disclaimer}</p>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' }}>
                  <thead>
                    <tr style={{ textAlign: 'left', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                      <th style={{ padding: '0.5rem' }}>Role</th>
                      <th style={{ padding: '0.5rem' }}>Before</th>
                      <th style={{ padding: '0.5rem' }}>After</th>
                      <th style={{ padding: '0.5rem' }}>Change</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(simResult.all_role_changes || []).map((r) => (
                      <tr key={r.role_id} style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                        <td style={{ padding: '0.5rem' }}>{r.title}</td>
                        <td style={{ padding: '0.5rem' }}>{r.before_score}%</td>
                        <td style={{ padding: '0.5rem' }}>{r.after_score}%</td>
                        <td style={{ padding: '0.5rem', color: r.score_delta >= 0 ? 'var(--accent-green)' : 'var(--accent-pink)' }}>
                          {r.score_delta >= 0 ? `+${r.score_delta}` : r.score_delta}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {!loading && tab === 'proof' && proofData && (
        <div className="glass-card">
          <p style={{ fontSize: '0.85rem', color: 'var(--text-subtle)', marginBottom: '1rem' }}>{proofData.honesty_notice}</p>
          {(proofData.skills || []).length === 0 ? (
            <p style={{ color: 'var(--text-subtle)' }}>No skills recorded yet. Upload a resume or declare skills in your Career Twin tab.</p>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }}>
                <thead>
                  <tr style={{ textAlign: 'left', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                    <th style={{ padding: '0.5rem' }}>Skill</th>
                    <th style={{ padding: '0.5rem' }}>Highest Evidence Tier</th>
                    <th style={{ padding: '0.5rem' }}>3rd-Party Verified?</th>
                    <th style={{ padding: '0.5rem' }}>Supporting Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {proofData.skills.map((s) => (
                    <tr key={s.skill} style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                      <td style={{ padding: '0.5rem', fontWeight: 600 }}>{s.skill}</td>
                      <td style={{ padding: '0.5rem' }}>{s.highest_tier}</td>
                      <td style={{ padding: '0.5rem', color: 'var(--text-subtle)' }}>{s.externally_verified ? 'Yes' : 'No'}</td>
                      <td style={{ padding: '0.5rem', color: 'var(--text-subtle)' }}>{(s.supporting_details || []).join(' | ') || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default EmployabilityPage;
