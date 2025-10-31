import React from 'react';
import { X, MessageCircle, AlertTriangle, TrendingUp, Clock, Heart } from 'lucide-react';
import { AiOutlineClose } from 'react-icons/ai';

const ConversationSummary = ({ messages, moodHistory, onClose }) => {
  // Calculate conversation stats
  const userMessages = messages.filter(m => m.sender === 'user');
  const botMessages = messages.filter(m => m.sender === 'bot');
  
  // Calculate crisis levels from bot messages with analysis
  const crisisMessages = botMessages.filter(m => m.analysisData?.crisis_analysis?.risk_score >= 1.0);
  const highRiskMessages = botMessages.filter(m => m.analysisData?.crisis_analysis?.risk_score >= 3.0);
  const moderateRiskMessages = botMessages.filter(m => m.analysisData?.crisis_analysis?.risk_score >= 2.0 && m.analysisData?.crisis_analysis?.risk_score < 3.0);
  
  // Get session duration
  const sessionStart = messages.length > 0 ? new Date(messages[0].timestamp) : new Date();
  const sessionEnd = messages.length > 0 ? new Date(messages[messages.length - 1].timestamp) : new Date();
  const sessionDuration = Math.round((sessionEnd - sessionStart) / (1000 * 60)); // minutes
  
  // Recent mood from mood history
  const recentMood = moodHistory.length > 0 
    ? moodHistory[moodHistory.length - 1] 
    : null;

  // Get conversation themes from analysis
  const getConversationThemes = () => {
    const themes = [];
    botMessages.forEach(msg => {
      if (msg.analysisData?.keywords) {
        themes.push(...msg.analysisData.keywords);
      }
    });
    
    // Count frequency and return top themes
    const themeCount = {};
    themes.forEach(theme => {
      themeCount[theme] = (themeCount[theme] || 0) + 1;
    });
    
    return Object.entries(themeCount)
      .sort(([,a], [,b]) => b - a)
      .slice(0, 5)
      .map(([theme]) => theme);
  };

  const topThemes = getConversationThemes();

  return (
    <div className="summary-overlay">
  <div className="summary-panel">
    <div className="summary-header">
      <h3>Conversation Summary</h3>
      <button onClick={onClose} className="close-button">
        <AiOutlineClose size={24} /> {/* A clean close icon */}
      </button>
    </div>
        
        <div className="summary-content">
          {/* Session Overview */}
          <div className="summary-section">
            <div className="section-header">
              <MessageCircle size={18} />
              <h4>Session Overview</h4>
            </div>
            <div className="stats-grid">
              <div className="stat-item">
                <span className="stat-label">Messages Exchanged: </span>
                <span className="stat-value">{messages.length}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">Session Duration: </span>
                <span className="stat-value">{sessionDuration > 0 ? `${sessionDuration} min` : 'Just started'}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">Your Messages: </span>
                <span className="stat-value">{userMessages.length}</span>
              </div>
            </div>
          </div>

          {/* Crisis Assessment */}
          {crisisMessages.length > 0 && (
            <div className="summary-section">
              <div className="section-header">
                <AlertTriangle size={18} />
                <h4>Wellbeing Check</h4>
              </div>
              <div className="crisis-summary">
                {highRiskMessages.length > 0 && (
                  <div className="crisis-item high-risk">
                    <span className="crisis-indicator">🔴</span>
                    <span>{highRiskMessages.length} high-concern moment{highRiskMessages.length > 1 ? 's' : ''} detected</span>
                  </div>
                )}
                {moderateRiskMessages.length > 0 && (
                  <div className="crisis-item moderate-risk">
                    <span className="crisis-indicator">🟠</span>
                    <span>{moderateRiskMessages.length} moderate-concern moment{moderateRiskMessages.length > 1 ? 's' : ''} detected</span>
                  </div>
                )}
                <div className="support-note">
                  Remember: Support resources are always available through the Resources button above.
                </div>
              </div>
            </div>
          )}

          {/* Current Mood */}
          {recentMood && (
            <div className="summary-section">
              <div className="section-header">
                <Heart size={18} />
                <h4>Current Mood</h4>
              </div>
              <div className="mood-display">
                <span className="mood-emoji">{recentMood.emoji || '😊'}</span>
                <div className="mood-details">
                  <span className="mood-label">{recentMood.mood}</span>
                  <br/>
                  <span className="mood-score">Score: {recentMood.mood_score || recentMood.score}/5</span>
                </div>
              </div>
            </div>
          )}

          {/* Conversation Themes */}
          {topThemes.length > 0 && (
            <div className="summary-section">
              <div className="section-header">
                <TrendingUp size={18} />
                <h4>Topics Discussed</h4>
              </div>
              <div className="themes-list">
                {topThemes.map(theme => (
                  <span key={theme} className="theme-tag">
                    {theme}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Quick Actions */}
          
        </div>
      </div>
    </div>
  );
};

export default ConversationSummary;