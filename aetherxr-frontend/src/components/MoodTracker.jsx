import React, { useState } from 'react';
import './MoodTracker.css';

const MOOD_OPTIONS = [
  { value: 5, label: 'Great', emoji: '😄', color: '#2ed573' },
  { value: 4, label: 'Good', emoji: '🙂', color: '#7bed9f' },
  { value: 3, label: 'Okay', emoji: '😐', color: '#ffa502' },
  { value: 2, label: 'Low', emoji: '😔', color: '#ff7f50' },
  { value: 1, label: 'Bad', emoji: '😢', color: '#ff4757' }
];

const MoodTracker = ({ moodHistory, updateMood, onClose }) => {
  const [selectedMood, setSelectedMood] = useState(null);
  const [moodNote, setMoodNote] = useState('');
  
  const handleSelectMood = (mood) => {
    setSelectedMood(mood);
  };
  
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!selectedMood) return;
    
    updateMood({
      value: selectedMood.value,
      label: selectedMood.label,
      emoji: selectedMood.emoji,
      note: moodNote
    });
    
    // Reset form
    setSelectedMood(null);
    setMoodNote('');
  };
  
  // Group mood history by date
  const groupedHistory = moodHistory.reduce((groups, mood) => {
    const date = new Date(mood.timestamp).toLocaleDateString();
    if (!groups[date]) {
      groups[date] = [];
    }
    groups[date].push(mood);
    return groups;
  }, {});
  
  return (
    <div className="mood-tracker">
      <div className="mood-tracker-header">
        <h2>How are you feeling today?</h2>
        <p>Track your mood to better understand patterns in your emotional well-being</p>
      </div>
      
      <form className="mood-form" onSubmit={handleSubmit}>
        <div className="mood-options">
          {MOOD_OPTIONS.map((mood) => (
            <button
              key={mood.value}
              type="button"
              className={`mood-option ${selectedMood === mood ? 'selected' : ''}`}
              onClick={() => handleSelectMood(mood)}
              style={{ '--mood-color': mood.color }}
            >
              <span className="mood-emoji">{mood.emoji}</span>
              <span className="mood-label">{mood.label}</span>
            </button>
          ))}
        </div>
        
        <div className="mood-note">
          <textarea
            value={moodNote}
            onChange={(e) => setMoodNote(e.target.value)}
            placeholder="What's on your mind? (optional)"
            rows={3}
          />
        </div>
        
        <div className="mood-actions">
          <button 
            type="button" 
            className="back-button"
            onClick={onClose}
          >
            Back to Chat
          </button>
          <button 
            type="submit" 
            className="save-mood-btn"
            disabled={!selectedMood}
          >
            Save Mood
          </button>
        </div>
      </form>
      
      <div className="mood-history">
        <h3>Your Mood History</h3>
        
        {Object.keys(groupedHistory).length > 0 ? (
          <div className="mood-history-list">
            {Object.entries(groupedHistory)
              .sort(([dateA], [dateB]) => new Date(dateB) - new Date(dateA))
              .map(([date, moods]) => (
                <div key={date} className="mood-day">
                  <div className="mood-date">{date}</div>
                  <div className="mood-entries">
                    {moods.map((mood, idx) => (
                      <div 
                        key={idx} 
                        className="mood-entry"
                        style={{ 
                          '--entry-color': MOOD_OPTIONS.find(m => m.value === mood.mood_score)?.color || '#ccc' 
                        }}
                      >
                        <div className="mood-entry-header">
                          <span className="mood-entry-emoji">
                            {MOOD_OPTIONS.find(m => m.value === mood.mood_score)?.emoji || '❓'}
                          </span>
                          <span className="mood-entry-label">{mood.mood}</span>
                          <span className="mood-entry-time">
                            {new Date(mood.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                        {mood.note && (
                          <div className="mood-entry-note">{mood.note}</div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
          </div>
        ) : (
          <div className="no-history">
            <p>No mood entries yet. Start tracking your mood to see your history here.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default MoodTracker;