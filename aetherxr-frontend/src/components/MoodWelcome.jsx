import React from 'react';
import './MoodTracker.css';

const MOOD_OPTIONS = [
  { value: 5, label: 'Great', emoji: '😄', color: '#2ed573' },
  { value: 4, label: 'Good', emoji: '🙂', color: '#7bed9f' },
  { value: 3, label: 'Okay', emoji: '😐', color: '#ffa502' },
  { value: 2, label: 'Low', emoji: '😔', color: '#ff7f50' },
  { value: 1, label: 'Bad', emoji: '😢', color: '#ff4757' }
];

const MoodWelcome = ({ onMoodSelected }) => {
  const [selectedMood, setSelectedMood] = React.useState(null);
  const [moodNote, setMoodNote] = React.useState('');

  const handleSelectMood = (mood) => {
    setSelectedMood(mood);
  };
  

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!selectedMood) return;
    
    onMoodSelected({
      value: selectedMood.value,
      label: selectedMood.label,
      emoji: selectedMood.emoji,
      note: moodNote
    });
  };

  return (
    <div className="mood-welcome">
      <div className="mood-welcome-content">
        <h1>Welcome to AetherXR</h1>
        <p>Your mental health companion</p>
        
        <div className="mood-welcome-form">
          <h2>How are you feeling today?</h2>
          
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
          
          <button 
            type="button" 
            className="save-mood-btn"
            onClick={handleSubmit}
            disabled={!selectedMood}
          >
            Continue
          </button>
        </div>
      </div>
    </div>
  );
};

export default MoodWelcome;