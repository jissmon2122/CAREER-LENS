import React, { useEffect, useState } from 'react';
import { careerOpsAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const MentorChatPage = () => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [modeNotice, setModeNotice] = useState('');

  useEffect(() => {
    careerOpsAPI.getMentorHistory()
      .then((res) => {
        if (res?.success && res.data?.history) {
          const items = [];
          res.data.history.forEach((h) => {
            items.push({ role: 'user', text: h.user_message });
            items.push({ role: 'assistant', text: h.assistant_reply, mode: h.mode });
          });
          setMessages(items);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSend = async (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || sending) return;
    setSending(true);
    setError('');
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', text }]);
    try {
      const res = await careerOpsAPI.sendMentorMessage(text);
      if (res?.success && res.data) {
        if (res.data.mode_notice) setModeNotice(res.data.mode_notice);
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            text: res.data.reply,
            mode: res.data.mode,
            pending: res.data.pending_confirmation,
          },
        ]);
      } else {
        setError(res?.message || 'Unable to get mentor response.');
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to reach CareerLens AI Mentor.');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem 4rem', maxWidth: '880px' }}>
      <h1 style={{ fontSize: '1.9rem', fontWeight: 700, marginBottom: '0.4rem' }}>
        CareerLens AI — Personal Career Mentor
      </h1>
      <p style={{ color: 'var(--text-subtle)', marginBottom: '1rem', fontSize: '0.92rem' }}>
        Grounded strictly in your stored CareerLens profile, resume analysis, roadmap progress, mock interviews, and applications. Never modifies your profile without explicit confirmation.
      </p>

      {modeNotice && (
        <div className="glass-card" style={{ fontSize: '0.84rem', color: 'var(--accent-warning)', borderColor: 'rgba(245,158,11,0.35)', marginBottom: '1rem' }}>
          <strong>Mode Notice:</strong> {modeNotice}
        </div>
      )}

      {error && (
        <div className="glass-card" style={{ fontSize: '0.88rem', color: '#fca5a5', borderColor: 'rgba(239,68,68,0.4)', marginBottom: '1rem' }}>
          {error}
        </div>
      )}

      <div className="glass-card" style={{ minHeight: '340px', maxHeight: '520px', overflowY: 'auto', marginBottom: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
        {loading ? (
          <LoadingSpinner message="Loading conversation history…" />
        ) : messages.length === 0 ? (
          <div style={{ color: 'var(--text-subtle)', textAlign: 'center', marginTop: '3rem' }}>
            Try asking: <em>&ldquo;Which career suits my profile?&rdquo;</em>, <em>&ldquo;What skills am I missing?&rdquo;</em>, <em>&ldquo;Give me SQL practice questions&rdquo;</em>, or <em>&ldquo;Show my progress summary.&rdquo;</em>
          </div>
        ) : (
          messages.map((m, i) => (
            <div
              key={i}
              style={{
                alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                maxWidth: '82%',
                padding: '0.75rem 1rem',
                borderRadius: '12px',
                background: m.role === 'user' ? 'rgba(99,102,241,0.22)' : 'rgba(255,255,255,0.06)',
                whiteSpace: 'pre-wrap',
                fontSize: '0.92rem',
              }}
            >
              <div style={{ fontSize: '0.72rem', color: 'var(--text-subtle)', marginBottom: '0.2rem' }}>
                {m.role === 'user' ? 'You' : 'CareerLens Assistant (AI-generated / profile-grounded)'}
              </div>
              <div>{m.text}</div>
              {m.pending && (
                <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: 'var(--accent-warning)' }}>
                  ⚠️ Confirmation required: {m.pending.message}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      <form onSubmit={handleSend} style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
        <input
          className="form-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your career alignment, missing skills, roadmap, or interviews…"
          style={{ flex: 1, minWidth: '240px' }}
          disabled={sending}
        />
        <button type="submit" className="btn btn-primary" disabled={sending || !input.trim()}>
          {sending ? 'Sending…' : 'Send'}
        </button>
      </form>
    </div>
  );
};

export default MentorChatPage;
