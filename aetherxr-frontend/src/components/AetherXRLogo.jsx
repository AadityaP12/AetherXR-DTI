import React from 'react';

const AetherXRLogo = ({ size = 'medium', showAsButton = false }) => {
  return (
    <div className={`aetherxr-logo ${size} ${showAsButton ? 'logo-button' : ''}`}>
      <div className="logo-container">
        <div className="logo-symbol">
          <svg viewBox="0 0 32 32" className="logo-icon">
            <defs>
              <filter id="glow">
                <feGaussianBlur stdDeviation="1" result="coloredBlur"/>
                <feMerge> 
                  <feMergeNode in="coloredBlur"/>
                  <feMergeNode in="SourceGraphic"/>
                </feMerge>
              </filter>
            </defs>
            
            {/* Chat bubble base */}
            <path d="M6 8 C6 5, 8 3, 11 3 L21 3 C24 3, 26 5, 26 8 L26 16 C26 19, 24 21, 21 21 L13 21 L7 26 L7 21 C6 21, 6 19, 6 16 Z" 
                  className="chat-bubble" />
            
            {/* Brain/AI dots pattern */}
            <circle cx="11" cy="10" r="1.5" className="ai-dot" />
            <circle cx="16" cy="8" r="1" className="ai-dot" />
            <circle cx="21" cy="10" r="1.5" className="ai-dot" />
            <circle cx="13" cy="14" r="1" className="ai-dot" />
            <circle cx="19" cy="14" r="1" className="ai-dot" />
            
            {/* Connecting neural lines */}
            <path d="M11 10 L16 8 M16 8 L21 10 M11 10 L13 14 M21 10 L19 14 M13 14 L19 14" 
                  className="neural-lines" />
            
            {/* Pulsing center dot */}
            <circle cx="16" cy="12" r="0.8" className="pulse-dot" filter="url(#glow)">
              <animate attributeName="r" 
                       values="0.8;1.2;0.8" 
                       duration="2s" 
                       repeatCount="indefinite" />
              <animate attributeName="opacity" 
                       values="0.8;1;0.8" 
                       duration="2s" 
                       repeatCount="indefinite" />
            </circle>
          </svg>
        </div>
        
        <div className="logo-text">
          <span className="logo-aether">Aether</span>
          <span className="logo-xr">XR</span>
        </div>
      </div>
      
      <style jsx>{`
        .aetherxr-logo {
          display: inline-flex;
          align-items: center;
          font-family: 'Inter', 'Segoe UI', sans-serif;
          user-select: none;
          transition: all 0.3s ease;
          color: currentColor;
        }
        
        .logo-container {
          display: flex;
          align-items: center;
          gap: 8px;
        }
        
        .logo-symbol {
          position: relative;
        }
        
        .logo-icon {
          display: block;
          width: 36px;
          height: 36px;
        }
        
        .logo-text {
          display: flex;
          align-items: baseline;
          font-weight: 600;
          letter-spacing: -0.3px;
          font-size: 20px;
        }
        
        .logo-aether {
          font-weight: 600;
          opacity: 0.95;
          color: currentColor;
        }
        
        .logo-xr {
          font-weight: 700;
          margin-left: 1px;
          color: currentColor;
        }
        
        /* Button styling when showAsButton is true */
        .logo-button {
          background: rgba(106, 17, 203, 0.1);
          border: 1px solid rgba(106, 17, 203, 0.2);
          border-radius: 12px;
          padding: 8px 16px;
          cursor: pointer;
          transition: all 0.3s ease;
          position: relative;
          overflow: hidden;
        }
        
        .logo-button::before {
          content: '';
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: linear-gradient(135deg, rgba(106, 17, 203, 0.05), rgba(37, 117, 252, 0.05));
          opacity: 0;
          transition: opacity 0.3s ease;
          border-radius: 11px;
        }
        
        .logo-button:hover::before {
          opacity: 1;
        }
        
        .logo-button:hover {
          background: rgba(106, 17, 203, 0.15);
          border-color: rgba(106, 17, 203, 0.3);
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(106, 17, 203, 0.15);
        }
        
        .logo-button:active {
          transform: translateY(0);
          box-shadow: 0 2px 8px rgba(106, 17, 203, 0.2);
        }
        
        /* Add a subtle hint text for button version */
        .logo-button::after {
          content: 'Terms & Info';
          position: absolute;
          bottom: -25px;
          left: 50%;
          transform: translateX(-50%);
          font-size: 10px;
          color: rgba(106, 17, 203, 0.6);
          opacity: 0;
          transition: opacity 0.3s ease;
          white-space: nowrap;
          pointer-events: none;
        }
        
        .logo-button:hover::after {
          opacity: 1;
        }
        
        /* SVG styles that adapt to current color */
        .chat-bubble {
          fill: currentColor;
          opacity: 0.15;
          stroke: currentColor;
          stroke-width: 0.5;
          stroke-opacity: 0.3;
        }
        
        .ai-dot {
          fill: currentColor;
          opacity: 0.6;
        }
        
        .neural-lines {
          stroke: currentColor;
          stroke-width: 0.8;
          stroke-opacity: 0.4;
          fill: none;
        }
        
        .pulse-dot {
          fill: currentColor;
          opacity: 0.8;
        }
        
        /* Size variants */
        .small .logo-icon {
          width: 20px;
          height: 20px;
        }
        
        .small .logo-text {
          font-size: 16px;
        }
        
        .medium .logo-icon {
          width: 40px;
          height: 40px;
        }
        
        .medium .logo-text {
          font-size: 20px;
        }
        
        .large .logo-icon {
          width: 48px;
          height: 48px;
        }
        
        .large .logo-text {
          font-size: 24px;
        }
        
        /* Hover effect for non-button version */
        .aetherxr-logo:not(.logo-button):hover {
          opacity: 0.8;
          transform: translateY(-0.5px);
        }
        
        /* Responsive */
        @media (max-width: 768px) {
          .logo-container {
            gap: 6px;
          }
          
          .medium .logo-icon {
            width: 24px;
            height: 24px;
          }
          
          .medium .logo-text {
            font-size: 18px;
          }
          
          .logo-button {
            padding: 6px 12px;
          }
          
          .logo-button::after {
            font-size: 9px;
            bottom: -22px;
          }
        }
      `}</style>
    </div>
  );
};

export default AetherXRLogo;