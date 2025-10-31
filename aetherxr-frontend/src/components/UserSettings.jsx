import React, { useState, useEffect } from 'react';
import { Save, Moon, Sun, Sliders, ArrowLeft, Info, Trash2, Download, Eye, Clock, AlertCircle } from 'lucide-react';
import './UserSettings.css';
import { getFontSizeScale, adjustColorBrightness } from '../utils';

const UserSettings = ({ userId, onClose, saveSettings, currentSettings, onShowHistory }) => {
  const [settings, setSettings] = useState(currentSettings || {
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

  const [fontScale, setFontScale] = useState(1);
  const [currentUserId, setCurrentUserId] = useState(userId);
  const [retentionStatus, setRetentionStatus] = useState(null);
  const [loadingRetention, setLoadingRetention] = useState(false);
  const [saving, setSaving] = useState(false);

  // Get user ID from multiple sources
  const getUserId = () => {
    // Priority order: prop > localStorage > generate new
    if (currentUserId) return currentUserId;
    
    const storedUserId = localStorage.getItem('aetherxr_user_id') || 
                        localStorage.getItem('user_id') ||
                        sessionStorage.getItem('aetherxr_user_id') ||
                        sessionStorage.getItem('user_id');
    
    if (storedUserId) {
      setCurrentUserId(storedUserId);
      return storedUserId;
    }
    
    // Generate new user ID if none exists
    const newUserId = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    localStorage.setItem('aetherxr_user_id', newUserId);
    setCurrentUserId(newUserId);
    console.log(`🆔 Generated new user ID: ${newUserId}`);
    return newUserId;
  };

  // Load user settings from backend
  const loadUserSettings = async () => {
    const activeUserId = getUserId();
    try {
      const response = await fetch(`http://localhost:8000/user_settings/${activeUserId}`);
      if (response.ok) {
        const data = await response.json();
        if (data.settings) {
          setSettings(data.settings);
          setFontScale(getFontSizeScale(data.settings.fontSize));
          console.log(`✅ Loaded settings for user ${activeUserId}`);
        }
      }
    } catch (error) {
      console.error("❌ Failed to load user settings:", error);
    }
  };

  // Load retention status
  const loadRetentionStatus = async () => {
    const activeUserId = getUserId();
    setLoadingRetention(true);
    try {
      const response = await fetch(`http://localhost:8000/retention_status/${activeUserId}`);
      if (response.ok) {
        const data = await response.json();
        setRetentionStatus(data);
        console.log(`📊 Loaded retention status:`, data);
      }
    } catch (error) {
      console.error("❌ Failed to load retention status:", error);
    } finally {
      setLoadingRetention(false);
    }
  };

  useEffect(() => {
    // Ensure we have a user ID when component mounts
    const id = getUserId();
    console.log(`🔍 UserSettings mounted with user ID: ${id}`);
    
    // Load settings from backend if not provided
    if (!currentSettings) {
      loadUserSettings();
    } else {
      setSettings(currentSettings);
      setFontScale(getFontSizeScale(currentSettings.fontSize));
    }

    // Load retention status
    loadRetentionStatus();
  }, [currentSettings, userId]);

  const handleChange = (setting, value) => {
    // Add confirmation for session retention
  if (setting === 'dataRetention' && value === 'session') {
    if (!window.confirm('⚠️ Session retention will delete all your data when you close/refresh the page. Continue?')) {
      return; // Don't change if user cancels
    }
  }
    const newSettings = {
      ...settings,
      [setting]: value
    };
    
    setSettings(newSettings);
    
    if (setting === 'theme' || setting === 'colorAccent') {
      document.body.setAttribute('data-theme', newSettings.theme);
      const lighterColor = adjustColorBrightness(newSettings.colorAccent, 40);
      document.documentElement.style.setProperty('--primary-color', newSettings.colorAccent);
      document.documentElement.style.setProperty('--primary-gradient', 
        `linear-gradient(45deg, ${newSettings.colorAccent} 0%, ${lighterColor} 100%)`);
    }
    
    if (setting === 'fontSize') {
      const scale = getFontSizeScale(value);
      setFontScale(scale);
      document.documentElement.style.setProperty('--font-scale', scale);
    }
    
    // Auto-save if enabled
    if (settings.autoSave) {
      handleSaveToBackend(newSettings);
    }

    // If data retention changed, reload status after a short delay
    if (setting === 'dataRetention') {
      setTimeout(() => {
        loadRetentionStatus();
      }, 1000);
    }
  };

  // Save settings to backend
  const handleSaveToBackend = async (settingsToSave = settings) => {
    const activeUserId = getUserId();
    setSaving(true);
    
    try {
      const response = await fetch('http://localhost:8000/save_user_settings', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: activeUserId,
          ...settingsToSave
        })
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const result = await response.json();
      console.log(`💾 Settings saved successfully:`, result);
      
      // Also call the parent saveSettings if provided
      if (saveSettings) {
        saveSettings(settingsToSave);
      }

      // Reload retention status to show updated info
      if (result.data_retention_applied) {
        setTimeout(() => {
          loadRetentionStatus();
        }, 500);
      }

      return true;
    } catch (error) {
      console.error("❌ Failed to save settings:", error);
      alert(`❌ Failed to save settings: ${error.message}`);
      return false;
    } finally {
      setSaving(false);
    }
  };

  const handleSave = async () => {
    const success = await handleSaveToBackend();
    if (success) {
      onClose();
    }
  };

  // Apply data retention manually
  const handleApplyRetention = async () => {
    const activeUserId = getUserId();
    
    if (!window.confirm("Apply data retention policy now? This will delete old data based on your current retention setting.")) {
      return;
    }

    try {
      const response = await fetch(`http://localhost:8000/apply_retention/${activeUserId}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        }
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const result = await response.json();
      console.log(`🧹 Retention applied:`, result);
      
      const message = `✅ Data retention applied successfully!\n\n` +
        `📊 Summary:\n` +
        `• Chat messages deleted: ${result.details.chat_deleted || 0}\n` +
        `• Mood entries deleted: ${result.details.mood_deleted || 0}\n` +
        `• Retention period: ${result.details.retention_period}`;

      alert(message);
      
      // Reload retention status
      loadRetentionStatus();
      
    } catch (error) {
      console.error("❌ Failed to apply retention:", error);
      alert(`❌ Failed to apply data retention: ${error.message}`);
    }
  };

  const handleDeleteHistory = async () => {
    const activeUserId = getUserId();
    
    if (!activeUserId) {
      alert("❌ Unable to determine user ID. Please refresh the page and try again.");
      return;
    }

    if (!window.confirm("Are you sure you want to delete all your chat and mood history? This cannot be undone.")) {
      return;
    }

    try {
      const response = await fetch(`http://localhost:8000/delete_history/${activeUserId}`, {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
        }
      });
      
      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server error: ${response.status} - ${errorText}`);
      }

      const result = await response.json();
      console.log(`✅ Delete successful:`, result);
      
      // Local cleanup
      localStorage.removeItem('mood_history');
      
      alert(`✅ Your history has been deleted.\n\n📊 Deleted: ${result.chat_deleted} chat messages and ${result.mood_deleted} mood entries.`);
      
      // Reload retention status
      loadRetentionStatus();
      
    } catch (err) {
      console.error("❌ Failed to delete history:", err);
      alert(`❌ Failed to delete history: ${err.message}`);
    }
  };

  const handleDataExport = async () => {
    const activeUserId = getUserId();
    
    if (!activeUserId) {
      alert("❌ Unable to determine user ID. Please refresh the page and try again.");
      return;
    }

    console.log(`📤 Starting data export for user: ${activeUserId}`);

    try {
      const response = await fetch(`http://localhost:8000/export_user_data/${activeUserId}`, {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server returned ${response.status}: ${errorText}`);
      }

      const exportData = await response.json();
      console.log(`✅ Export data received`);

      // Create and download the file
      const blob = new Blob([JSON.stringify(exportData, null, 2)], { 
        type: 'application/json' 
      });
      
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `AetherXR_UserData_${activeUserId}_${new Date().toISOString().split('T')[0]}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      const stats = `📊 Data Export Summary:\n` +
        `• User ID: ${activeUserId}\n` +
        `• Chat Messages: ${exportData.chat_history?.length || 0}\n` +
        `• Mood Entries: ${exportData.mood_history?.length || 0}\n` +
        `• User Settings: ${exportData.user_settings ? 'Included' : 'Not found'}\n` +
        `• User Patterns: ${exportData.user_patterns ? 'Included' : 'Not found'}`;

      alert(`✅ Your data has been exported successfully!\n\n${stats}`);

    } catch (error) {
      console.error("❌ Data export failed:", error);
      alert(`❌ Failed to export data: ${error.message}`);
    }
  };

  // Helper functions
  const getRetentionDays = (period) => {
    switch (period) {
      case 'session': return 1;
      case '7days': return 7;
      case '30days': return 30;
      case '90days': return 90;  
      case '1year': return 365;
      default: return 30;
    }
  };

  // Format retention period for display
  const formatRetentionPeriod = (period) => {
    switch (period) {
      case 'session': return 'Current session only';
      case '7days': return '7 days';
      case '30days': return '30 days';
      case '90days': return '90 days';
      case '1year': return '1 year';
      default: return period;
    }
  };

  const activeUserId = getUserId();

  // Enhanced Retention Status Card Component
  const EnhancedRetentionStatusCard = () => {
    const [deletionSchedule, setDeletionSchedule] = useState(null);
    
    useEffect(() => {
      const loadDeletionSchedule = async () => {
        try {
          const response = await fetch(`http://localhost:8000/deletion_schedule/${activeUserId}`);
          if (response.ok) {
            const data = await response.json();
            setDeletionSchedule(data);
          }
        } catch (error) {
          console.error("Failed to load deletion schedule:", error);
        }
      };
      
      if (activeUserId) {
        loadDeletionSchedule();
      }
    }, [settings.dataRetention, activeUserId]);

    return (
      <div className="retention-status-card">
        <div className="status-header">
          <h4>Data Retention Status</h4>
        </div>
        
        {loadingRetention ? (
          <div className="loading-state">
            <p>Loading retention status...</p>
          </div>
        ) : (
          <div className="retention-details">
            <div className="info-row">
              <span className="info-label">Current Policy:</span>
              <span className="info-value">{formatRetentionPeriod(settings.dataRetention)}</span>
            </div>
            
            {retentionStatus && (
              <div className="info-row">
                <span className="info-label">Data cutoff date:</span>
                <span className="info-value">{new Date(retentionStatus.cutoff_date).toLocaleDateString()}</span>
              </div>
            )}
            
            {/* Upcoming deletions warning */}
            {deletionSchedule?.upcoming_deletions?.length > 0 && (
              <div className="upcoming-deletions-warning">
                <AlertCircle size={16} color="#f59e0b" />
                <div>
                  <strong>Upcoming Deletions</strong>
                  <p>{deletionSchedule.total_records_expiring_soon} records will be deleted in the next 7 days</p>
                  <details>
                    <summary>View schedule</summary>
                    <ul>
                      {deletionSchedule.upcoming_deletions.slice(0, 5).map((item, index) => (
                        <li key={index}>
                          {item.record_type} from {new Date(item.record_date).toLocaleDateString()} 
                          - deletes in {item.days_until_deletion} days
                        </li>
                      ))}
                    </ul>
                  </details>
                </div>
              </div>
            )}
            
            {/* Current data summary */}
            {retentionStatus && (
              <div className="data-summary">
                <div className="summary-header">
                  <strong>Current Data</strong>
                </div>
                <div className="data-stats">
                  <div className="stat-row">
                    <span className="stat-label">Chat Messages:</span>
                    <span className="stat-values">
                      <span className="active-count">{retentionStatus.data_summary.chat_records.within_retention} active</span>
                      {retentionStatus.data_summary.chat_records.eligible_for_cleanup > 0 && (
                        <span className="cleanup-count">{retentionStatus.data_summary.chat_records.eligible_for_cleanup} for cleanup</span>
                      )}
                    </span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">Mood Entries:</span>
                    <span className="stat-values">
                      <span className="active-count">{retentionStatus.data_summary.mood_records.within_retention} active</span>
                      {retentionStatus.data_summary.mood_records.eligible_for_cleanup > 0 && (
                        <span className="cleanup-count">{retentionStatus.data_summary.mood_records.eligible_for_cleanup} for cleanup</span>
                      )}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Apply retention button */}
            {retentionStatus && (retentionStatus.data_summary.chat_records.eligible_for_cleanup > 0 || 
              retentionStatus.data_summary.mood_records.eligible_for_cleanup > 0) && (
              <div className="retention-action">
                <button className="apply-retention-button" onClick={handleApplyRetention}>
                  Apply Retention Policy Now
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="settings-container" style={{ fontSize: `${fontScale}rem` }}>
      <div className="settings-header">
        <button className="back-button" onClick={onClose}>
          <ArrowLeft size={20} />
        </button>
        <h2>User Settings</h2>
        <button className="save-button" onClick={handleSave} disabled={saving}>
          <Save size={20} />
          {saving ? 'Saving...' : 'Save'}
        </button>
      </div>

      <div className="settings-content">
        {/* User ID Display */}
        <section className="settings-section">
          <h3>Account Info</h3>
          <div className="setting-item">
            <label>User ID</label>
            <div className="user-id-display">
              <code>{activeUserId}</code>
              <small>  (This ID is used to identify your data)</small>
            </div>
          </div>
        </section>

        {/* Appearance Section */}
        <section className="settings-section">
          <h3>Appearance</h3>
          
          <div className="setting-item">
            <label>Theme</label>
            <div className="theme-selector">
              {['light', 'dark', 'calm'].map((themeOption) => (
                <button
                  key={themeOption}
                  className={`theme-button ${settings.theme === themeOption ? 'active' : ''}`}
                  onClick={() => handleChange('theme', themeOption)}
                >
                  {themeOption === 'light' && <Sun size={18} />}
                  {themeOption === 'dark' && <Moon size={18} />}
                  {themeOption === 'calm' && <Sliders size={18} />}
                  {themeOption.charAt(0).toUpperCase() + themeOption.slice(1)}
                </button>
              ))}
            </div>
          </div>

          <div className="setting-item">
            <label>Font Size</label>
            <select 
              value={settings.fontSize} 
              onChange={(e) => handleChange('fontSize', e.target.value)}
            >
              {['small', 'medium', 'large', 'x-large'].map((size) => (
                <option key={size} value={size}>
                  {size.charAt(0).toUpperCase() + size.slice(1)}
                </option>
              ))}
            </select>
          </div>

          <div className="setting-item">
            <label>Accent Color</label>
            <input 
              type="color" 
              value={settings.colorAccent}
              onChange={(e) => handleChange('colorAccent', e.target.value)}
            />
          </div>
        </section>


        {/* Data & Privacy Section */}
        <section className="settings-section">
          <h3>Data & Privacy</h3>
          
          

          
          {/* Action Buttons */}
          <div className="setting-actions">
            <button className="secondary-button" onClick={onShowHistory}>
              
              View Chat History
            </button>
            <button className="secondary-button export-button" onClick={handleDataExport}>
              
              Export My Data
            </button>
            <button className="danger-button" onClick={handleDeleteHistory}>
             
              Delete All History
            </button>
          </div>
        </section>
      </div>
    </div>
  );
};

export default UserSettings;