import React from 'react';
import { X, Shield, Heart, AlertTriangle, Info, Users, Lock } from 'lucide-react';
import AetherXRLogo from './AetherXRLogo';

const TermsAndConditions = ({ onClose }) => {
  return (
    <div className="terms-overlay">
      <div className="terms-modal">
        <div className="terms-header">
          <div className="terms-title">
            <AetherXRLogo size="medium" />
            <div className="title-text">
              <h1>Terms & Conditions</h1>
              <p>Please read and understand before using AetherXR</p>
            </div>
          </div>
          <button className="close-button" onClick={onClose} aria-label="Close terms">
            <X size={24} />
          </button>
        </div>

        <div className="terms-content">
          <div className="welcome-section">
            <div className="section-icon">
              <Heart className="icon-heart" />
            </div>
            <p className="welcome-text">
              Welcome to <strong>AetherXR</strong>, your AI-powered mental health companion designed to offer 
              <strong> empathetic, culturally adaptive conversations</strong>. Before you use AetherXR, 
              please read and understand the following terms:
            </p>
          </div>

          <div className="terms-sections">
            <section className="terms-section">
              <div className="section-header">
                <Shield size={20} />
                <h2>1. Purpose of AetherXR</h2>
              </div>
              <p>AetherXR is developed as a <strong>virtual support system</strong> designed to provide:</p>
              <ul>
                <li><strong>General emotional support</strong> and mood tracking.</li>
                <li><strong>Culturally adaptive conversations</strong> with regional slang and informal tones.</li>
                <li><strong>Crisis detection alerts</strong> and <strong>informational resources</strong> for users in distress.</li>
              </ul>
              <div className="important-notice">
                <AlertTriangle size={16} />
                <span><strong>AetherXR is NOT a replacement for professional mental health care</strong>. 
                It does not provide medical advice, clinical diagnosis, treatment, or therapy.</span>
              </div>
            </section>

            <section className="terms-section">
              <div className="section-header">
                <Users size={20} />
                <h2>2. Usage Guidelines</h2>
              </div>
              <p>By using AetherXR, you agree to:</p>
              <ul>
                <li><strong>Use AetherXR responsibly</strong>, understanding it's an AI companion designed for <strong>general support and information only</strong>.</li>
                <li><strong>Avoid sharing sensitive personal information</strong> (e.g., full name, address, passwords) in conversations.</li>
                <li><strong>Not use AetherXR in emergencies</strong>. If you're experiencing a crisis, please contact appropriate professionals or emergency services immediately.</li>
              </ul>
            </section>

            <section className="terms-section">
              <div className="section-header">
                <Lock size={20} />
                <h2>3. Privacy and Data Handling</h2>
              </div>
              <p>AetherXR strives to <strong>respect user privacy</strong>:</p>
              <ul>
                <li>We do not collect explicit personal identifiers.</li>
                <li>Conversations may be logged to improve service quality and provide you with a <strong>better experience</strong>.</li>
                <li>For details on data handling, refer to our <strong>Privacy Policy</strong>.</li>
              </ul>
            </section>

            <section className="terms-section">
              <div className="section-header">
                <Info size={20} />
                <h2>4. Limitations of AetherXR</h2>
              </div>
              <p>While we aim to make AetherXR helpful and supportive, please note:</p>
              <ul>
                <li><strong>AetherXR's responses are AI-generated</strong> and may not always reflect human judgment or accuracy.</li>
                <li><strong>It may not understand complex emotions or subtle user cues</strong> like a trained human counselor.</li>
                <li><strong>Technical issues or misinterpretations</strong> may occur, resulting in incomplete or irrelevant responses.</li>
              </ul>
            </section>

            <section className="terms-section crisis-section">
              <div className="section-header">
                <AlertTriangle size={20} />
                <h2>5. Crisis and Emergency Situations</h2>
              </div>
              <div className="crisis-notice">
                <p>AetherXR is <strong>not designed to handle emergencies or provide immediate help</strong>. 
                If you feel unsafe, overwhelmed, or in crisis:</p>
                <ul>
                  <li><strong>Contact a trusted friend, family member, or mental health professional immediately.</strong></li>
                  <li><strong>Call your local emergency services or crisis hotline.</strong></li>
                </ul>
              </div>
            </section>

            <section className="terms-section">
              <div className="section-header">
                <Shield size={20} />
                <h2>6. Liability Disclaimer</h2>
              </div>
              <p>
                AetherXR and its developers <strong>are not liable for any direct, indirect, incidental, 
                or consequential damages</strong> resulting from the use or misuse of the chatbot. 
                Users are solely responsible for their actions based on interactions with AetherXR.
              </p>
            </section>

            <section className="terms-section">
              <div className="section-header">
                <Info size={20} />
                <h2>7. Updates to Terms</h2>
              </div>
              <p>
                These terms and conditions are subject to <strong>updates and revisions</strong>. 
                Continued use of AetherXR indicates your <strong>acceptance of any changes</strong>.
              </p>
            </section>
          </div>

          <div className="final-note">
            <div className="note-icon">
              <Heart className="icon-heart" />
            </div>
            <div className="note-content">
              <h3>Final Note</h3>
              <p>
                AetherXR is here to <strong>support, not replace</strong>. Its goal is to 
                <strong> provide a culturally sensitive, conversational experience</strong> that can help 
                users feel heard and supported. For serious mental health concerns, please consult qualified professionals.
              </p>
              <p className="thank-you">Thank you for using AetherXR. 💙</p>
            </div>
          </div>
        </div>

        <div className="terms-footer">
          <button className="accept-button" onClick={onClose}>
            I Understand
          </button>
        </div>
      </div>

      <style jsx>{`
        .terms-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.7);
          backdrop-filter: blur(8px);
          display: flex;
          justify-content: center;
          align-items: center;
          z-index: 1000;
          padding: 20px;
          animation: fadeIn 0.3s ease-out;
        }

        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }

        .terms-modal {
          background: var(--background-color);
          border-radius: var(--radius-lg);
          box-shadow: 0 25px 50px var(--shadow-color);
          max-width: 800px;
          width: 100%;
          max-height: 90vh;
          display: flex;
          flex-direction: column;
          animation: slideUp 0.4s ease-out;
          border: 1px solid var(--border-color);
        }

        @keyframes slideUp {
          from { 
            opacity: 0; 
            transform: translateY(30px) scale(0.95); 
          }
          to { 
            opacity: 1; 
            transform: translateY(0) scale(1); 
          }
        }

        .terms-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          padding: 24px;
          border-bottom: 1px solid var(--border-color);
          background: linear-gradient(135deg, var(--primary-color)15, transparent);
        }

        .terms-title {
          display: flex;
          align-items: center;
          gap: 16px;
        }

        .title-text h1 {
          margin: 0;
          font-size: 24px;
          font-weight: 700;
          color: var(--text-color);
          font-family: var(--font-main);
        }

        .title-text p {
          margin: 4px 0 0 0;
          color: var(--light-text);
          font-size: 14px;
        }

        .close-button {
          background: none;
          border: none;
          padding: 8px;
          border-radius: var(--radius-sm);
          color: var(--light-text);
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .close-button:hover {
          background: var(--border-color);
          color: var(--text-color);
        }

        .terms-content {
          flex: 1;
          overflow-y: auto;
          padding: 0 24px;
          font-family: var(--font-main);
        }

        .welcome-section {
          display: flex;
          gap: 16px;
          margin: 24px 0;
          padding: 20px;
          background: linear-gradient(135deg, var(--primary-color)08, transparent);
          border-radius: var(--radius-md);
          border-left: 4px solid var(--primary-color);
        }

        .section-icon {
          margin-top: 2px;
        }

        .icon-heart {
          color: var(--primary-color);
          animation: pulse 2s infinite;
        }

        @keyframes pulse {
          0%, 100% { transform: scale(1); }
          50% { transform: scale(1.1); }
        }

        .welcome-text {
          margin: 0;
          line-height: 1.6;
          color: var(--text-color);
          font-size: 16px;
        }

        .terms-sections {
          margin-bottom: 24px;
        }

        .terms-section {
          margin-bottom: 32px;
        }

        .section-header {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 16px;
        }

        .section-header svg {
          color: var(--primary-color);
        }

        .section-header h2 {
          margin: 0;
          font-size: 20px;
          font-weight: 600;
          color: var(--text-color);
        }

        .terms-section p {
          margin: 0 0 12px 0;
          line-height: 1.6;
          color: var(--text-color);
        }

        .terms-section ul {
          margin: 12px 0;
          padding-left: 20px;
        }

        .terms-section li {
          margin-bottom: 8px;
          line-height: 1.6;
          color: var(--text-color);
        }

        .important-notice {
          display: flex;
          align-items: flex-start;
          gap: 12px;
          margin-top: 16px;
          padding: 16px;
          background: linear-gradient(135deg, var(--warning-color)15, transparent);
          border-radius: var(--radius-sm);
          border-left: 4px solid var(--warning-color);
        }

        .important-notice svg {
          color: var(--warning-color);
          margin-top: 2px;
          flex-shrink: 0;
        }

        .crisis-section {
          border: 2px solid var(--danger-color);
          border-radius: var(--radius-md);
          padding: 20px;
          background: linear-gradient(135deg, var(--danger-color)08, transparent);
        }

        .crisis-notice {
          background: var(--bubble-bot);
          padding: 16px;
          border-radius: var(--radius-sm);
          border-left: 4px solid var(--danger-color);
        }

        .final-note {
          display: flex;
          gap: 16px;
          margin: 32px 0;
          padding: 24px;
          background: linear-gradient(135deg, var(--success-color)15, transparent);
          border-radius: var(--radius-md);
          border-left: 4px solid var(--success-color);
        }

        .note-icon {
          margin-top: 4px;
        }

        .note-content h3 {
          margin: 0 0 12px 0;
          font-size: 18px;
          font-weight: 600;
          color: var(--text-color);
        }

        .note-content p {
          margin: 0 0 12px 0;
          line-height: 1.6;
          color: var(--text-color);
        }

        .thank-you {
          font-weight: 600;
          color: var(--primary-color);
          margin-top: 16px !important;
        }

        .terms-footer {
          padding: 24px;
          border-top: 1px solid var(--border-color);
          display: flex;
          justify-content: center;
        }

        .accept-button {
          background: var(--primary-gradient);
          color: white;
          border: none;
          padding: 12px 32px;
          border-radius: var(--radius-md);
          font-size: 16px;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.3s ease;
          font-family: var(--font-main);
        }

        .accept-button:hover {
          transform: translateY(-2px);
          box-shadow: 0 8px 25px rgba(106, 17, 203, 0.3);
        }

        .accept-button:active {
          transform: translateY(0);
        }

        /* Responsive Design */
        @media (max-width: 768px) {
          .terms-overlay {
            padding: 10px;
          }

          .terms-modal {
            max-height: 95vh;
          }

          .terms-header {
            padding: 16px;
          }

          .terms-content {
            padding: 0 16px;
          }

          .title-text h1 {
            font-size: 20px;
          }

          .welcome-section {
            flex-direction: column;
            gap: 12px;
          }

          .final-note {
            flex-direction: column;
            gap: 12px;
          }

          .terms-footer {
            padding: 16px;
          }
        }

        /* Accessibility improvements */
        @media (prefers-reduced-motion: reduce) {
          .terms-overlay,
          .terms-modal,
          .icon-heart,
          .accept-button {
            animation: none;
          }
        }

        /* High contrast mode support */
        @media (prefers-contrast: high) {
          .terms-modal {
            border: 2px solid var(--text-color);
          }
          
          .important-notice,
          .crisis-notice,
          .welcome-section,
          .final-note {
            border: 1px solid var(--text-color);
          }
        }
      `}</style>
    </div>
  );
};

export default TermsAndConditions;