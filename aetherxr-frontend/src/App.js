import React, { useState, useRef, useEffect, useCallback } from 'react';
import './App.css';
import ChatMessage from './components/ChatMessage';
import TypingIndicator from './components/TypingIndicator';
import UserSettings from './components/UserSettings';
import MoodTracker from './components/MoodTracker';
import MoodWelcome from './components/MoodWelcome';
import MoodTrendAnalysis from './components/MoodTrendAnalysis';
import { Settings, BookOpen, Info, Heart } from 'lucide-react';
import ResourcesSection from './components/ResourcesSection';
import HistoryPanel from './components/HistoryPanel';
import { getFontSizeScale, adjustColorBrightness, applyTheme } from './utils';
import AetherXRLogo from './components/AetherXRLogo';
import ConversationSummary from './components/ConversationSummary';
import TermsAndConditions from './components/TermsAndConditions';


function App() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [isTyping, setIsTyping] = useState(false);
  const [showTerms, setShowTerms] = useState(false);
  const [userId, setUserId] = useState(() => {
    const saved = localStorage.getItem('aetherxr_user_id');
    return saved || `user-${Math.floor(Math.random() * 10000)}`;
  });
  
  const [showPanel, setShowPanel] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [showMoodTracker, setShowMoodTracker] = useState(false);
  const [moodHistory, setMoodHistory] = useState([]);
  const [showResources, setShowResources] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [recentMood, setRecentMood] = useState(null);
  const messagesEndRef = useRef(null);
  const [showHistory, setShowHistory] = useState(false);
  const [appState, setAppState] = useState('welcome'); // 'welcome', 'trend', 'chat'
  const [trendAnalysis, setTrendAnalysis] = useState(null);
  const [showSummary, setShowSummary] = useState(false);


  const [userSettings, setUserSettings] = useState({
    theme: 'light',
    fontSize: 'medium',
    notifications: true,
    messageAnalysis: true,
    autoSave: false,
    showMoodTracker: true,
    language: 'english',
    dataRetention: '30days',
    colorAccent: '#6a11cb',
    voiceResponses: false,
    chatSpeed: 'normal',
    accessibilityMode: false
  });

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (!localStorage.getItem('aetherxr_user_id')) {
      localStorage.setItem('aetherxr_user_id', userId);
    }

    const savedSettings = localStorage.getItem('aetherXR_settings');
    if (savedSettings) {
      try {
        const parsedSettings = JSON.parse(savedSettings);
        setUserSettings(parsedSettings);
        applyTheme(parsedSettings.theme, parsedSettings.colorAccent);
        document.documentElement.style.setProperty('--font-scale', getFontSizeScale(parsedSettings.fontSize));
      } catch (error) {
        console.error('Error parsing saved settings:', error);
      }
    }

    const fetchMoodHistory = async () => {
      try {
        const response = await fetch(`http://localhost:8000/user_history/${userId}?days=30`);
        const data = await response.json();
        setMoodHistory(data.mood_history || []);
        
        if (data.mood_history && data.mood_history.length > 0) {
          const latestMood = data.mood_history.reduce((prev, current) => 
            (new Date(prev.timestamp) > new Date(current.timestamp) ? prev : current)
          );
          setRecentMood({
            label: latestMood.mood,
            value: latestMood.score
          });
        }
      } catch (err) {
        console.error("Failed to load mood history from DB", err);
        const stored = localStorage.getItem('mood_history');
        if (stored) {
          const parsed = JSON.parse(stored);
          setMoodHistory(parsed);
          if (parsed.length > 0) {
            const latestMood = parsed.reduce((prev, current) => 
              (new Date(prev.timestamp) > new Date(current.timestamp) ? prev : current)
            );
            setRecentMood({
              label: latestMood.mood,
              value: latestMood.mood_score
            });
          }
        }
      }
    };

    fetchMoodHistory();
  }, [userId]);

  // Update this function in App.js around line 127
// Updated analyzeMoodTrends function in App.js (replace lines ~127-165)
const analyzeMoodTrends = (history) => {
  if (history.length < 3) return null;
  
  // Group mood entries by date (only keep the latest entry per day)
  const moodByDate = {};
  history.forEach(entry => {
    const dateKey = new Date(entry.timestamp).toDateString();
    if (!moodByDate[dateKey] || new Date(entry.timestamp) > new Date(moodByDate[dateKey].timestamp)) {
      moodByDate[dateKey] = entry;
    }
  });
  
  // Convert back to array and sort by date
  const uniqueDailyMoods = Object.values(moodByDate).sort((a, b) => 
    new Date(a.timestamp) - new Date(b.timestamp)
  );
  
  // Filter to only get entries from the last 7 days
  const sevenDaysAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000);
  const last7DaysEntries = uniqueDailyMoods.filter(entry => 
    new Date(entry.timestamp) > sevenDaysAgo
  );
  
  // Extract scores from those entries
  const last7DaysScores = last7DaysEntries
    .map(entry => entry.mood_score || entry.score)
    .filter(score => score != null && !isNaN(score));
  
  if (last7DaysScores.length === 0) return null;
  
  const averageScore = last7DaysScores.reduce((sum, score) => sum + score, 0) / last7DaysScores.length;
  
  // Calculate trend based on first vs last score in the 7-day period
  const trend = last7DaysScores.length > 1 && last7DaysScores[0] < last7DaysScores[last7DaysScores.length - 1] ? 'improving' : 
               last7DaysScores.length > 1 && last7DaysScores[0] > last7DaysScores[last7DaysScores.length - 1] ? 'declining' : 'stable';
  
  // Count low and high days from the actual unique daily entries
  const lowDays = last7DaysScores.filter(score => score <= 2).length;
  const highDays = last7DaysScores.filter(score => score >= 4).length;
  const totalDaysTracked = last7DaysScores.length; // Actual unique days with mood data
  
  return {
    averageScore,
    trend,
    lowDays,
    highDays,
    totalDaysTracked,
    last7Days: last7DaysScores,
    uniqueDailyMoods: last7DaysEntries // Add this for chart data
  };
};
  const updateMood = async (moodData) => {
    const newMoodEntry = {
      user_id: userId,
      mood: moodData.label,
      mood_score: moodData.value,
      note: moodData.note || ''
    };
    
    try {
      await fetch('http://localhost:8000/user_mood', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newMoodEntry)
      });
      
      const updatedHistory = [...moodHistory, {
        ...newMoodEntry,
        timestamp: new Date(),
        emoji: moodData.emoji
      }];
      
      setMoodHistory(updatedHistory);
      setRecentMood({
        label: moodData.label,
        value: moodData.value
      });
      localStorage.setItem('mood_history', JSON.stringify(updatedHistory));
      
      const analysis = analyzeMoodTrends(updatedHistory);
      setTrendAnalysis(analysis);
      
      // Move to trend analysis view
      setAppState('trend');
      
      // Add initial bot message based on mood
      const moodResponse = getMoodResponse(moodData, analysis);
      setMessages([{ 
        text: moodResponse, 
        sender: 'bot', 
        timestamp: new Date() 
      }]);
    } catch (error) {
      console.error('Error saving mood:', error);
    }
  };

  // Updated getMoodResponse function in App.js (replace lines ~185-210)
const getMoodResponse = (moodData, trendAnalysis) => {
  const moodResponses = {
    5: "I'm so glad you're feeling great! 😊 What's making your day so wonderful?",
    4: "It's nice to hear you're doing well! What's been going well for you?",
    3: "Thanks for sharing how you're feeling. Would you like to talk about what's on your mind?",
    2: "I hear that you're feeling low. I'm here to listen if you want to share more.",
    1: "I'm really sorry you're feeling this way. You're not alone. Would you like to talk about what's bothering you?"
  };
  
  let response = moodResponses[moodData.value] || "Thanks for sharing how you're feeling. Would you like to talk about it?";
  
  if (trendAnalysis && trendAnalysis.totalDaysTracked >= 3) {
    const { lowDays, highDays, totalDaysTracked, trend } = trendAnalysis;
    
    // Only add additional context if there are meaningful patterns
    if (lowDays >= 3 && totalDaysTracked >= 5) {
      response += `\n\nI notice you've been feeling down for ${lowDays} out of ${totalDaysTracked} days recently. I'm here to support you. Would you like to talk about what's been difficult?`;
    } else if (highDays >= 4 && totalDaysTracked >= 5) {
      response += `\n\nIt's wonderful that you've been feeling good for ${highDays} out of ${totalDaysTracked} days recently! What's been contributing to your positive mood?`;
    } else if (trend === 'declining' && totalDaysTracked >= 5) {
      response += `\n\nI notice your mood has been on a declining trend over the past ${totalDaysTracked} days. Remember it's okay to not be okay. Would you like to talk about what's been challenging?`;
    } else if (trend === 'improving' && totalDaysTracked >= 5) {
      response += `\n\nI'm glad to see your mood has been improving over the past ${totalDaysTracked} days! What positive changes have you been experiencing?`;
    }
  }
  
  return response;
};
  const handleResourceTagClick = (tag) => {
    setShowResources(true);
    setSelectedCategory(tag.toLowerCase());
  };

  // Replace the sendMessage function in App.js (around line 245-320)
// Replace ONLY the sendMessage function in App.js (around line 245-320)
// Remove the duplicate sendMessage code and keep only this version:

const sendMessage = async (e) => {
  e.preventDefault();
  if (input.trim() === '') return;

  const userMessage = { text: input, sender: 'user', timestamp: new Date() };
  setMessages(prev => [...prev, userMessage]);
  const currentInput = input; // Store input before clearing
  setInput('');
  setIsTyping(true);

  const recentUserMessages = messages.filter(msg => msg.sender === 'user').slice(-3).map(msg => msg.text);

  try {
    const response = await fetch('http://localhost:8000/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: currentInput, // Use stored input
        user_id: userId,
        context: {
          recent_mood: recentMood?.label || null,
          mood_score: recentMood?.value || null,
          last_3_messages: recentUserMessages,
          mood_trend: trendAnalysis
        }
      }),
    });

    const data = await response.json();

    const typingDelays = {
      'slow': 2000 + Math.random() * 1000,
      'normal': 1000 + Math.random() * 500,
      'fast': 500 + Math.random() * 300,
      'instant': 0
    };

    const typingDelay = typingDelays[userSettings.chatSpeed] || typingDelays.normal;

    setTimeout(() => {
      setIsTyping(false);
      
      // FIXED: Better data extraction with null checks
      const responseText = data.response || "I'm here to help.";
      const crisisData = data.crisis_analysis || {};
      const categories = crisisData.categories || [];
      const riskScore = crisisData.risk_score || 0;
      const action = data.action || '';
      
      // FIXED: Single message array to prevent duplicates
      const newMessages = [];
      
      // Main response always goes first
      newMessages.push({
        text: responseText,
        sender: 'bot',
        timestamp: new Date(),
        analysisData: data
      });

      // FIXED: Better categorization and response logic
      const isHighRisk = riskScore >= 15; // Match backend threshold
      const isMediumRisk = riskScore >= 8 && riskScore < 15;
      const isEmergency = categories.includes('suicidal') && riskScore >= 80;

      // Handle emergency cases (very high confidence only)
      if (isEmergency) {
        newMessages.push({
          text: "I'm really concerned about you right now. Please reach out for immediate help: • Crisis Text Line: Text HOME to 741741 • National Suicide Prevention: 988 • International: befrienders.org",
          sender: 'bot',
          timestamp: new Date(),
          isEmergency: true
        });
      } 
      // Handle high risk but not emergency
      else if (isHighRisk) {
        newMessages.push({
          text: "I notice you might be going through a tough time. I'm here to listen if you'd like to talk more.",
          sender: 'bot',
          timestamp: new Date(),
          isSupportive: true
        });
      }
      // Handle medium risk
      else if (isMediumRisk) {
        newMessages.push({
          text: "I'm here if you need someone to talk to.",
          sender: 'bot',
          timestamp: new Date(),
          isSupportive: true
        });
      }

      // FIXED: Category-specific warnings (only for actual concerning content)
      if (categories.includes('nsfw') && riskScore > 5) {
        newMessages.push({
          text: "Note: Our platform is designed for mental health support. Please keep conversations appropriate.",
          sender: 'bot',
          timestamp: new Date(),
          isWarning: true
        });
      }

      if (categories.includes('toxic') && riskScore > 8) {
        newMessages.push({
          text: "Let's maintain a respectful conversation. If you're feeling upset, we can talk about what's bothering you.",
          sender: 'bot',
          timestamp: new Date(),
          isWarning: true
        });
      }

      // FIXED: Only add action if it's meaningful and different from what we already added
      if (action && 
          action.trim() !== '' && 
          !action.includes('Normal content') &&
          !newMessages.some(msg => msg.text.includes(action.substring(0, 20)))) {
        
        // Don't add if it's redundant with emergency message
        const isRedundantEmergency = isEmergency && action.includes('Crisis');
        
        if (!isRedundantEmergency) {
          newMessages.push({
            text: action,
            sender: 'bot',
            timestamp: new Date(),
            isSystemMessage: true
          });
        }
      }

      // FIXED: Set all messages at once to prevent race conditions
      setMessages(prev => [...prev, ...newMessages]);

      // Handle voice responses (combine all bot messages)
      if (userSettings.voiceResponses && newMessages.length > 0) {
        const speechText = newMessages
          .filter(msg => !msg.isSystemMessage) // Don't read system messages
          .map(msg => msg.text)
          .join('. ');
        
        if (speechText.trim()) {
          const speech = new SpeechSynthesisUtterance(speechText);
          speech.rate = 0.9; // Slightly slower for clarity
          window.speechSynthesis.speak(speech);
        }
      }

    }, typingDelay);
    
  } catch (error) {
    setIsTyping(false);
    setMessages(prev => [...prev, {
      text: "Sorry, I couldn't process your message. Please try again.",
      sender: 'bot',
      timestamp: new Date(),
      isError: true
    }]);
    console.error('Error sending message:', error);
  }
};


  

  const handleSaveSettings = (newSettings) => {
    setUserSettings(newSettings);
    localStorage.setItem('aetherXR_settings', JSON.stringify(newSettings));
    applyTheme(newSettings.theme, newSettings.colorAccent);
    document.documentElement.style.setProperty('--font-scale', getFontSizeScale(newSettings.fontSize));
  };

  const startChat = () => {
    setAppState('chat');
  };

  return (
    <div className={`app-container ${userSettings.accessibilityMode ? 'accessibility-mode' : ''}`}>
      <header className="app-header">
        <div className="header-left">
          <div className="logo" onClick={() => setShowTerms(true)} style={{ cursor: 'pointer' }}>
            <AetherXRLogo size="medium" variant="gradient" />
          </div>
        </div>
        {appState === 'chat' && (
          <div className="header-right">
            <div className="header-buttons">
              
              <button 
                className="header-button resources-button" 
                onClick={() => setShowResources(!showResources)}
                aria-label="Mental health resources"
                title="Mental health resources"
              >
                <BookOpen size={18} />
                <span className="button-text">Resources</span>
              </button>
              <button 
                className="header-button info-button" 
                onClick={() => setShowSummary(true)} 
                aria-label="Conversation summary"
                title="View conversation summary"
                disabled={messages.length === 0}
              >
              <Info size={18} />
              <span className="button-text">Summary</span>
            </button>
              
              <button 
                className="header-button settings-button" 
                onClick={() => setShowSettings(true)} 
                aria-label="Settings"
                title="Open settings"
              >
                <Settings size={18} />
                <span className="button-text">Settings</span>
              </button>
            </div>
          </div>
        )}
      </header>

      <main className="app-main">
        {appState === 'welcome' ? (
          <MoodWelcome onMoodSelected={updateMood} />
        ) : appState === 'trend' ? (
          <MoodTrendAnalysis 
            trendData={trendAnalysis} 
            onContinue={startChat}
            moodHistory={moodHistory}
          />
        ) : (
          <>
            {showMoodTracker && (
              <div className="mood-tracker-wrapper">
                <MoodTracker 
                  moodHistory={moodHistory}
                  updateMood={updateMood} 
                  onClose={() => setShowMoodTracker(false)}
                />
              </div>
            )}

            {!showMoodTracker && (
              <div className="chat-container">
                <div className="messages-container">
                  {messages.map((message, idx) => (
                    <ChatMessage 
                      key={idx} 
                      message={message} 
                      onResourceTagClick={handleResourceTagClick}
                    />
                  ))}
                  {isTyping && <TypingIndicator />}
                  <div ref={messagesEndRef} />
                </div>

                <form className="input-form" onSubmit={sendMessage}>
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Type your message..."
                    aria-label="Message input"
                  />
                  <button type="submit" aria-label="Send message">
                    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                      <path d="M22 2L11 13" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                      <path d="M22 2L15 22L11 13L2 9L22 2Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  </button>
                </form>
              </div>
            )}

            {showSummary && (
            <ConversationSummary 
            messages={messages}
            moodHistory={moodHistory}
            onClose={() => setShowSummary(false)}
            />
          )}
          </>
        )}
      </main>

      {showSettings && (
        <UserSettings 
          onClose={() => setShowSettings(false)}
          saveSettings={handleSaveSettings}
          currentSettings={userSettings}
          onShowHistory={() => setShowHistory(true)}
        />
      )}
      
      {showHistory && (
        <HistoryPanel
          userId={userId}
          onClose={() => setShowHistory(false)}
        />
      )}
      
      {showResources && (
        <ResourcesSection 
          onClose={() => setShowResources(false)}
          defaultCategory={selectedCategory}
        />
      )}

      <footer className="app-footer">
        <p>© 2025 AetherXR Mental Health Chatbot</p>
      </footer>
      {showTerms && (
  <TermsAndConditions onClose={() => setShowTerms(false)} />
)}
    </div>
  );
}

export default App;