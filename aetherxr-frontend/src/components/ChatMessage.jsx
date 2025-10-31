import React from 'react';
import './ChatMessage.css';

const ChatMessage = ({ message, onResourceTagClick }) => {
  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };
  

  // Helper to render crisis indicators when appropriate
  const renderCrisisIndicator = () => {
    if (!message.analysisData) return null;
    
    const { crisis_analysis } = message.analysisData;
    
    if (!crisis_analysis || crisis_analysis.risk_score < 1.0) return null;
    
    // Determine indicator based on risk score
    let indicator = { emoji: '🟢', label: 'Low Risk' };
    
    if (crisis_analysis.risk_score >= 3.0) {
      indicator = { emoji: '🔴', label: 'High Risk' };
    } else if (crisis_analysis.risk_score >= 2.0) {
      indicator = { emoji: '🟠', label: 'Moderate Risk' };
    } else if (crisis_analysis.risk_score >= 1.0) {
      indicator = { emoji: '🟡', label: 'Minor Risk' };
    }
    
    return (
      <div className="crisis-indicator">
        <span>{indicator.emoji}</span>
        <span className="indicator-label">{indicator.label}</span>
      </div>
    );
  };

  return (
    <div className={`message ${message.sender}`}>
      <div className="message-content">
        <div className="message-header">
          <span className="message-sender">
            {message.sender === 'bot' ? 'AetherXR' : 'You'}
          </span>
          <span className="message-time">{formatTime(message.timestamp)}</span>
        </div>
        <div className="message-bubble">
          <p>{message.text}</p>
          {message.resourceTags && (
            <div className="resource-tags">
              {message.resourceTags.map(tag => (
                <span 
                  key={tag} 
                  className="resource-tag" 
                  onClick={() => onResourceTagClick(tag)}
                >
                  #{tag}
                </span>
              ))}
            </div>
          )}
        </div>
        {message.sender === 'bot' && renderCrisisIndicator()}
      </div>
    </div>
  );
};

export default ChatMessage;