import React from 'react';
import './InfoPanel.css';

const InfoPanel = ({ data, onClose }) => {
  if (!data) return null;
  
  const { cultural_analysis, crisis_analysis, metadata } = data;
  
  // Format confidence as percentage
  const formatConfidence = (value) => {
    return `${Math.round(value * 100)}%`;
  };

  return (
    <div className="info-panel">
      <div className="panel-header">
        <h2>Message Analysis</h2>
        <button className="close-button" onClick={onClose}>×</button>
      </div>
      
      <div className="panel-content">
        <section className="panel-section">
          <h3>Cultural Analysis</h3>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">Style:</span>
              <span className="info-value">{cultural_analysis.cultural_style || 'Neutral'}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Confidence:</span>
              <span className="info-value">{formatConfidence(cultural_analysis.confidence_score || 0)}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Slang Detected:</span>
              <span className="info-value">{cultural_analysis.slang_detected ? 'Yes' : 'No'}</span>
            </div>
            {cultural_analysis.slang_detected && (
              <div className="info-item">
                <span className="info-label">Slang Density:</span>
                <span className="info-value">{formatConfidence(cultural_analysis.slang_density || 0)}</span>
              </div>
            )}
          </div>
        </section>

        <section className="panel-section">
          <h3>Risk Assessment</h3>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">Risk Score:</span>
              <span className="info-value risk-score">
                {crisis_analysis.risk_score ? crisis_analysis.risk_score.toFixed(1) : '0.0'}
                <span className={`risk-indicator risk-${getRiskLevel(crisis_analysis.risk_score || 0)}`}></span>
              </span>
            </div>
            <div className="info-item">
              <span className="info-label">Action:</span>
              <span className="info-value">{crisis_analysis.action || 'No action needed'}</span>
            </div>
          </div>
          
          {crisis_analysis.classification && crisis_analysis.classification.length > 0 && (
            <div className="classification-list">
              <span className="info-label">Classifications:</span>
              <ul>
                {crisis_analysis.classification.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
        
        <section className="panel-section">
          <h3>Performance</h3>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">Processing Time:</span>
              <span className="info-value">{metadata.processing_time}</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
};

// Helper function to determine risk level class
function getRiskLevel(score) {
  if (score >= 3.0) return 'high';
  if (score >= 2.0) return 'medium';
  if (score >= 1.0) return 'low';
  return 'none';
}

export default InfoPanel;