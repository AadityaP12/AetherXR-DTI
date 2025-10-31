import React from 'react';
import './TypingIndicator.css';

const TypingIndicator = () => {
  return (
    <div className="typing-indicator">
      <div className="typing-bubble">
        <div className="spark-container">
          <div className="spark-animation">
            <div className="spark-core"></div>
            <div className="spark-ray" style={{ '--rotation': '0deg' }}></div>
            <div className="spark-ray" style={{ '--rotation': '45deg' }}></div>
            <div className="spark-ray" style={{ '--rotation': '90deg' }}></div>
            <div className="spark-ray" style={{ '--rotation': '135deg' }}></div>
            <div className="spark-ray" style={{ '--rotation': '180deg' }}></div>
            <div className="spark-ray" style={{ '--rotation': '225deg' }}></div>
            <div className="spark-particle"></div>
            <div className="spark-particle"></div>
            <div className="spark-particle"></div>
            <div className="spark-particle"></div>
          </div>
          <div className="typing-text">
            responding...
          </div>
        </div>
      </div>
    </div>
  );
};

export default TypingIndicator;