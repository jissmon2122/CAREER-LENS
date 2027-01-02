import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { progressAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const MiniBarChart = ({ items, emptyText, color = 'var(--primary)' }) => {
  if (!items || items.length === 0) {
    return <p style={{ color: 'var(--text-subtle)', fontSize: '0.88rem', margin: 0 }}>{emptyText}</p>;
  }
  return (
    <div style={{ display: 'flex', alignItems: 'flex-end', gap: '0.6rem', height: '140px', paddingTop: '0.5rem', overflowX: 'auto' }}>
      {items.map((it, idx) => {
        const h = Math.max(6, Math.min(100, Number(it.score) || 0));
        return (
          <div key={idx} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', minWidth: '48px', flex: 1 }}>
            <span style={{ fontSize: '0.72rem', marginBottom: '0.2rem' }}>{Math.round(it.score)}%</span>
            <div style={{ width: '100%', maxWidth: '38px', height: `${h}px`, background: color, borderRadius: '6px 6px 0 0' }} />
            <span style={{ fontSize: '0.7rem', color: 'var(--text-subtle)', marginTop: '0.25rem', textAlign: 'center' }}>{it.label}</span>
          </div>
        );
      })}
    </div>
  );
};

const ProgressTrackerPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    progressAPI.getOverview()
      .then((res) => {
        if (res?.success && res.data) setData(res.data);
        else setError(res?.message || 'Unable to load career progress.');
      })
      .catch((err) => setError(err.response?.data?.message || 'Failed to load career progress.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="container" style={{ padding: '3rem 1rem' }}><LoadingSpinner message="Loading career progress…" /></div>;

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem' }}>
      <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
        Personal Career Progress Tracker
      </h1>
      <p style={{ color: 'var(--text-subtle)', marginBottom: '1.5rem', fontSize: '0.95rem' }}>
        Centralized view of verified skills, assessments, certifications, learning roadmap progress, mock interviews, and applications.
      </p>

      {error && <div className="glass-card" style={{ color: '#fca5a5', borderColor: 'rgba(239,68,68,0.4)', marginBottom: '1rem' }}>{error}</div>}

      {data && (
        <div style={{ display: 'grid', gap: '1.25rem' }}>
          <div className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)' }}>Target Role: <strong>{data.target_role}</strong></div>
              <div style={{ fontSize: '2.1rem', fontWeight: 800, color: 'var(--primary)' }}>Readiness: {data.readiness_score}%</div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-subtle)' }}>{data.disclaimer}</div>
            </div>
            <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
              <Link to="/dashboard/skillproof" className="btn btn-primary">Verify Skills</Link>
              <Link to="/dashboard/mock-interview" className="btn btn-secondary">Mock Interview</Link>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(155px, 1fr))', gap: '0.85rem' }}>
            {[
              { label: 'Resume Skills', val: data.counts?.resume_skills },
              { label: 'Verified (SkillProof)', val: data.counts?.verified_skills },
              { label: 'Partially Verified', val: data.counts?.partially_verified_skills },
              { label: 'Assessments Taken', val: data.counts?.skillproof_assessments_taken },
              { label: 'Certificates Submitted', val: data.counts?.certificates_submitted },
              { label: 'Roadmap Completed', val: data.counts?.completed_roadmap_skills },
              { label: 'Interview Answers', val: data.counts?.mock_interview_answers },
              { label: 'Job Applications', val: data.counts?.job_applications },
            ].map((k) => (
              <div key={k.label} className="glass-card">
                <div style={{ fontSize: '0.76rem', color: 'var(--text-subtle)' }}>{k.label}</div>
                <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{k.val ?? 0}</div>
              </div>
            ))}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '1rem' }}>
            <div className="glass-card">
              <h3 style={{ marginBottom: '0.75rem' }}>SkillProof Assessment Trend</h3>
              <MiniBarChart items={data.assessment_trend} emptyText="Complete SkillProof assessments to see score progression." color="var(--accent-green)" />
            </div>
            <div className="glass-card">
              <h3 style={{ marginBottom: '0.75rem' }}>Mock Interview Trend</h3>
              <MiniBarChart items={data.interview_trend} emptyText="Evaluate mock interview answers to see score progression." color="var(--primary)" />
            </div>
          </div>

          <div className="glass-card">
            <h3 style={{ marginBottom: '0.5rem' }}>Recommended Next Action</h3>
            <p style={{ margin: 0 }}>{data.recommended_next_focus}</p>
          </div>

          <div className="glass-card">
            <h3 style={{ marginBottom: '0.75rem' }}>Readiness Factor Breakdown</h3>
            <div style={{ display: 'grid', gap: '0.65rem' }}>
              {(data.readiness_components || []).map((c) => (
                <div key={c.component}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.88rem', marginBottom: '0.2rem' }}>
                    <strong>{c.component}</strong>
                    <span>{c.score === null || c.score === undefined ? 'Not logged' : `${c.score}%`}</span>
                  </div>
                  <div style={{ height: '8px', borderRadius: '999px', background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
                    <div style={{ width: `${Math.max(0, Math.min(100, c.score || 0))}%`, height: '100%', background: 'var(--primary)' }} />
                  </div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>{c.explanation}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProgressTrackerPage;
