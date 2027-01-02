import React, { useEffect, useState } from 'react';
import { careerAPI } from '../services/api';
import LoadingSpinner from './LoadingSpinner';

const ProjectsAndResourcesPanel = ({ roleId = '' }) => {
  const [tab, setTab] = useState('projects'); // projects | resources
  const [cost, setCost] = useState('all'); // all | free | paid
  const [projects, setProjects] = useState([]);
  const [resources, setResources] = useState([]);
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    if (tab === 'projects') {
      careerAPI.getProjects(roleId)
        .then((res) => {
          if (active && res?.success) setProjects(res.data.projects || []);
        })
        .catch(() => active && setError('Unable to load project recommendations.'))
        .finally(() => active && setLoading(false));
    } else {
      careerAPI.getResources(cost)
        .then((res) => {
          if (active && res?.success) {
            setResources(res.data.resources || []);
            setNotice(res.data.honesty_notice || '');
          }
        })
        .catch(() => active && setError('Unable to load learning resources.'))
        .finally(() => active && setLoading(false));
    }
    return () => { active = false; };
  }, [tab, cost, roleId]);

  return (
    <div className="glass-card" style={{ marginTop: '2rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center', marginBottom: '1rem' }}>
        <h2 style={{ fontSize: '1.25rem', fontWeight: 700, margin: 0 }}>
          {tab === 'projects' ? 'Portfolio Project Recommendations' : 'Verified Learning Resources & Certifications'}
        </h2>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button type="button" className={tab === 'projects' ? 'btn btn-primary' : 'btn btn-secondary'} style={{ fontSize: '0.8rem', padding: '0.35rem 0.75rem' }} onClick={() => setTab('projects')}>
            Projects
          </button>
          <button type="button" className={tab === 'resources' ? 'btn btn-primary' : 'btn btn-secondary'} style={{ fontSize: '0.8rem', padding: '0.35rem 0.75rem' }} onClick={() => setTab('resources')}>
            Resources (Free vs Paid)
          </button>
        </div>
      </div>

      {tab === 'resources' && (
        <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap', marginBottom: '1rem', alignItems: 'center' }}>
          {['all', 'free', 'paid'].map((c) => (
            <button key={c} type="button" className={cost === c ? 'btn btn-primary' : 'btn btn-secondary'} style={{ fontSize: '0.76rem', padding: '0.28rem 0.65rem', textTransform: 'capitalize' }} onClick={() => setCost(c)}>
              {c === 'all' ? 'All Resources' : c}
            </button>
          ))}
          {notice && <span style={{ fontSize: '0.76rem', color: 'var(--text-subtle)' }}>{notice}</span>}
        </div>
      )}

      {error && <div style={{ color: '#fca5a5', marginBottom: '0.75rem', fontSize: '0.88rem' }}>{error}</div>}

      {loading ? <LoadingSpinner message="Loading…" /> : tab === 'projects' ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
          {projects.map((p) => (
            <div key={p.id} style={{ padding: '1rem', borderRadius: '10px', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
                <strong style={{ fontSize: '0.96rem' }}>{p.title}</strong>
                <span style={{ fontSize: '0.74rem', color: 'var(--primary)' }}>{p.difficulty}</span>
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginBottom: '0.4rem' }}>
                <strong>Tech:</strong> {(p.technologies || []).join(', ')}
              </div>
              {p.skill_gaps_addressed?.length > 0 && (
                <div style={{ fontSize: '0.78rem', color: 'var(--accent-green)', marginBottom: '0.4rem' }}>
                  Closes gaps: {p.skill_gaps_addressed.join(', ')}
                </div>
              )}
              <p style={{ fontSize: '0.84rem', margin: '0 0 0.5rem' }}>{p.expected_outcome}</p>
              <details style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>
                <summary style={{ cursor: 'pointer', color: '#cbd5e1', marginBottom: '0.3rem' }}>Implementation stages &amp; GitHub layout</summary>
                <ul style={{ paddingLeft: '1.1rem', margin: '0.3rem 0' }}>
                  {(p.stages || []).map((st) => <li key={st}>{st}</li>)}
                </ul>
                <pre style={{ background: 'rgba(0,0,0,0.35)', padding: '0.5rem', borderRadius: '6px', overflowX: 'auto', fontSize: '0.74rem', margin: 0 }}>{p.github_structure}</pre>
              </details>
            </div>
          ))}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '0.75rem' }}>
          {resources.length === 0 ? (
            <p style={{ color: 'var(--text-subtle)', margin: 0 }}>No resources match this filter.</p>
          ) : resources.map((r, i) => (
            <div key={i} style={{ padding: '0.8rem', borderRadius: '8px', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.07)', display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.4rem', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--primary)' }}>{r.skill}</span>
                <span style={{ fontSize: '0.72rem', fontWeight: 600, padding: '0.12rem 0.45rem', borderRadius: '999px', background: r.is_free ? 'rgba(16,185,129,0.16)' : 'rgba(245,158,11,0.16)', color: r.is_free ? 'var(--accent-green)' : 'var(--accent-warning)' }}>
                  {r.cost_type}
                </span>
              </div>
              <a href={r.url} target="_blank" rel="noopener noreferrer" style={{ fontWeight: 600, fontSize: '0.88rem', color: '#e2e8f0', textDecoration: 'none' }}>
                {r.title} ↗
              </a>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-subtle)' }}>{r.type}{r.issuer ? ` • ${r.issuer}` : ''}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default ProjectsAndResourcesPanel;
