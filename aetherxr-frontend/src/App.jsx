import React, { useState, useRef, useEffect } from 'react';
import './App.css';
import ChatMessage from './components/ChatMessage';
import TypingIndicator from './components/TypingIndicator';
import InfoPanel from './components/InfoPanel';

function App() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([
    { text: "Hi, I'm AetherXR, your mental health companion. How are you feeling today?", sender: 'bot', timestamp: new Date() }
  ]);
  const [isTyping, setIsTyping] = useState(false);
  const [userId] = useState(`user-${Math.floor(Math.random() * 10000)}`);
  const [showPanel, setShowPanel] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessage = async (e) => {
    e.preventDefault();
    if (input.trim() === '') return;

    // Add user message to chat
    const userMessage = { text: input, sender: 'user', timestamp: new Date() };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    // Prepare recent messages for context
    const recentMessages = messages
      .filter(msg => msg.sender === 'user')
      .slice(-3)
      .map(msg => msg.text);
    
    try {
      // Send message to backend
      const response = await fetch('http://localhost:8000/analyze', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          text: input,
          user_id: userId,
          context: {
            last_3_messages: recentMessages
          }
        }),
      });

      const data = await response.json();
      setAnalysisData(data); // Store analysis data
      
      // Add bot response to chat
      setTimeout(() => {
        setIsTyping(false);
        setMessages(prev => [
          ...prev, 
          { 
            text: data.response, 
            sender: 'bot', 
            timestamp: new Date(),
            analysisData: data 
          }
        ]);
      }, 1000 + Math.random() * 500); // Simulate typing delay
    } catch (error) {
      console.error('Error sending message:', error);
      setIsTyping(false);
      setMessages(prev => [
        ...prev, 
        { 
          text: "I'm having trouble connecting right now. Please try again in a moment.", 
          sender: 'bot', 
          timestamp: new Date() 
        }
      ]);
    }
  };

  const toggleInfoPanel = () => {
    setShowPanel(!showPanel);
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="logo">
          <span className="logo-text">AetherXR</span>
        </div>
        <button 
          className="info-button" 
          onClick={toggleInfoPanel} 
          aria-label="Toggle information panel"
        >
          {showPanel ? '×' : 'ℹ️'}
        </button>
      </header>
      
      <main className="app-main">
        <div className="chat-container">
          <div className="messages-container">
            {messages.map((msg, index) => (
              <ChatMessage key={index} message={msg} />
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
        
        {showPanel && analysisData && (
          <InfoPanel data={analysisData} onClose={toggleInfoPanel} />
        )}
      </main>
      
      <footer className="app-footer">
        <p>© 2025 AetherXR Mental Health Chatbot</p>
      </footer>
    </div>
  );
}

export default App;