import React, { useEffect, useState } from 'react';
import './HistoryPanel.css';

const HistoryPanel = ({ userId, onClose }) => {
  const [history, setHistory] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const res = await fetch(`http://localhost:8000/user_history/${userId}`);
        const data = await res.json();
        setHistory(data);
      } catch (err) {
        console.error('Error fetching history:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchHistory();
  }, [userId]);

  if (loading) return <div className="history-panel"><p>Loading history...</p></div>;

  return (
    <div className="history-panel">
      <button className="close-btn" onClick={onClose}>×</button>
      <h2>Your History</h2>

      <section className="history-section">
        <h3>Recent Messages</h3>
        {history.chat_history?.length ? history.chat_history.map((chat, idx) => (
          <div key={idx} className="history-chat">
            <p><strong>You:</strong> {chat.user_message}</p>
            <p><strong>AetherXR:</strong> {chat.bot_response}</p>
            <small>{new Date(chat.timestamp).toLocaleString()}</small>
          </div>
        )) : <p>No recent chats.</p>}
      </section>

      <section className="history-section">
        <h3>Mood Logs</h3>
        {history.mood_history?.length ? history.mood_history.map((mood, idx) => (
          <div key={idx} className="history-mood">
            <p>
              <strong>Mood:</strong> {mood.mood} {mood.emoji || ''}
              <br />
              <strong>Score:</strong> {mood.score}
              {mood.note && <><br /><strong>Note:</strong> {mood.note}</>}
            </p>
            <small>{new Date(mood.timestamp).toLocaleString()}</small>
          </div>
        )) : <p>No mood logs found.</p>}
      </section>
    </div>
  );
};

export default HistoryPanel;
