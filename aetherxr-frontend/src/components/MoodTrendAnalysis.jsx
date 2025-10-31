import React, { useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { TrendingUp, TrendingDown, Minus, ArrowRight, RefreshCw } from 'lucide-react';

const MoodTrendAnalysis = ({ trendData, onContinue, moodHistory = [], userId }) => {
  const [chartColors, setChartColors] = useState({
    line: '#6a11cb',
    point: '#2575fc',
    grid: '#e1e4e8',
    text: '#333'
  });
  const [loading, setLoading] = useState(false);
  const [localTrendData, setLocalTrendData] = useState(trendData);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Get CSS custom properties for theme-aware colors
    const getThemeColors = () => {
      const computedStyle = getComputedStyle(document.documentElement);
      return {
        line: computedStyle.getPropertyValue('--chart-line-color').trim() || '#6a11cb',
        point: computedStyle.getPropertyValue('--chart-point-color').trim() || '#2575fc',
        grid: computedStyle.getPropertyValue('--border-color').trim() || '#e1e4e8',
        text: computedStyle.getPropertyValue('--text-color').trim() || '#333'
      };
    };

    setChartColors(getThemeColors());

    // Listen for theme changes
    const observer = new MutationObserver(() => {
      setChartColors(getThemeColors());
    });

    observer.observe(document.body, {
      attributes: true,
      attributeFilter: ['data-theme']
    });

    return () => observer.disconnect();
  }, []);

  // Fetch mood trends if not provided or user ID exists but no data
  useEffect(() => {
    const fetchMoodTrends = async () => {
      // Skip if we already have valid trend data
      if (localTrendData && localTrendData.totalDaysTracked > 0) {
        return;
      }

      // If no userId, try to generate trends from moodHistory
      if (!userId && moodHistory.length > 0) {
        console.log('Generating trends from mood history...');
        const generatedTrends = generateTrendsFromHistory(moodHistory);
        setLocalTrendData(generatedTrends);
        return;
      }

      // If userId exists but no trend data, fetch from API
      if (userId) {
        setLoading(true);
        setError(null);

        try {
          const response = await fetch(`/mood_trends/${userId}?days=30`);
          
          if (response.ok) {
            const data = await response.json();
            setLocalTrendData(data.trend_data);
          } else {
            console.warn('Failed to fetch mood trends from API, generating from history...');
            // Fallback to generating from history
            if (moodHistory.length > 0) {
              const generatedTrends = generateTrendsFromHistory(moodHistory);
              setLocalTrendData(generatedTrends);
            }
          }
        } catch (err) {
          console.error('Error fetching mood trends:', err);
          setError('Failed to load mood trends');
          // Fallback to generating from history
          if (moodHistory.length > 0) {
            const generatedTrends = generateTrendsFromHistory(moodHistory);
            setLocalTrendData(generatedTrends);
          }
        } finally {
          setLoading(false);
        }
      }
    };

    fetchMoodTrends();
  }, [userId, moodHistory]);

  // Function to generate trend data from mood history
  const generateTrendsFromHistory = (history) => {
    if (!history || history.length === 0) {
      return null;
    }

    console.log('Mood history for trend generation:', history);

    // Sort by timestamp
    const sortedHistory = [...history].sort((a, b) => 
      new Date(a.timestamp) - new Date(b.timestamp)
    );

    // Get unique daily moods (latest mood per day)
    const moodByDate = {};
    sortedHistory.forEach(entry => {
      const dateKey = new Date(entry.timestamp).toDateString();
      if (!moodByDate[dateKey] || new Date(entry.timestamp) > new Date(moodByDate[dateKey].timestamp)) {
        moodByDate[dateKey] = entry;
      }
    });

    const uniqueDailyMoods = Object.values(moodByDate);
    const totalDaysTracked = uniqueDailyMoods.length;

    if (totalDaysTracked === 0) {
      return null;
    }

    // Calculate average score
    const scores = uniqueDailyMoods.map(entry => entry.mood_score || entry.score || 3);
    const averageScore = scores.reduce((sum, score) => sum + score, 0) / scores.length;

    // Count low and high days
    const lowDays = scores.filter(score => score <= 2).length;
    const highDays = scores.filter(score => score >= 4).length;

    // Determine trend
    let trend = 'stable';
    if (scores.length >= 3) {
      const firstHalf = scores.slice(0, Math.floor(scores.length / 2));
      const secondHalf = scores.slice(Math.floor(scores.length / 2));
      
      const firstHalfAvg = firstHalf.reduce((sum, score) => sum + score, 0) / firstHalf.length;
      const secondHalfAvg = secondHalf.reduce((sum, score) => sum + score, 0) / secondHalf.length;
      
      if (secondHalfAvg > firstHalfAvg + 0.3) {
        trend = 'improving';
      } else if (secondHalfAvg < firstHalfAvg - 0.3) {
        trend = 'declining';
      }
    }

    return {
      totalDaysTracked,
      averageScore,
      lowDays,
      highDays,
      trend,
      uniqueDailyMoods: uniqueDailyMoods.slice(-7) // Last 7 days for chart
    };
  };

  // Manual refresh function
  const refreshTrends = async () => {
    if (!userId) {
      // If no userId, regenerate from mood history
      if (moodHistory.length > 0) {
        const generatedTrends = generateTrendsFromHistory(moodHistory);
        setLocalTrendData(generatedTrends);
      }
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`/mood_trends/${userId}?days=30&refresh=true`);
      
      if (response.ok) {
        const data = await response.json();
        setLocalTrendData(data.trend_data);
      } else {
        setError('Failed to refresh mood trends');
      }
    } catch (err) {
      console.error('Error refreshing mood trends:', err);
      setError('Failed to refresh mood trends');
    } finally {
      setLoading(false);
    }
  };

  // Fixed: Ensure onContinue is properly handled
  const handleContinue = () => {
    console.log('Continue button clicked');
    console.log('onContinue type:', typeof onContinue);
    console.log('onContinue value:', onContinue);
    
    if (onContinue && typeof onContinue === 'function') {
      try {
        onContinue();
      } catch (error) {
        console.error('Error calling onContinue:', error);
      }
    } else {
      console.error('onContinue is not a function or is undefined:', onContinue);
      // Fallback: Try to navigate to chat manually
      window.dispatchEvent(new CustomEvent('navigateToChat'));
    }
  };

  // Show loading state
  if (loading) {
    return (
      <div className="mood-trend">
        <div className="mood-trend-content">
          <div style={{ textAlign: 'center', padding: '40px' }}>
            <RefreshCw className="animate-spin" size={40} style={{ color: 'var(--primary-color)', margin: '0 auto 20px' }} />
            <h2>Loading your mood trends...</h2>
            <p>Analyzing your mood patterns</p>
          </div>
        </div>
      </div>
    );
  }

  // Show error state with option to retry
  if (error) {
    return (
      <div className="mood-trend">
        <div className="mood-trend-content">
          <h2>Unable to Load Mood Trends</h2>
          <p style={{ color: 'var(--danger-color)', marginBottom: '20px' }}>{error}</p>
          <div style={{ display: 'flex', gap: '10px', justifyContent: 'center' }}>
            <button 
              className="back-to-chat-btn" 
              onClick={refreshTrends}
              type="button"
              style={{ backgroundColor: 'var(--primary-color)' }}
            >
              <RefreshCw size={20} />
              Try Again
            </button>
            <button 
              className="back-to-chat-btn" 
              onClick={handleContinue}
              type="button"
            >
              <ArrowRight size={20} />
              Continue to Chat
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Check if we have valid trend data or mood history
  const hasValidData = (localTrendData && localTrendData.totalDaysTracked > 0) || 
                       (moodHistory && moodHistory.length > 0);

  // Show welcome message if no data at all
  if (!hasValidData) {
    return (
      <div className="mood-trend">
        <div className="mood-trend-content">
          <h2>Welcome Back!</h2>
          <p>Start tracking your mood to see trends and insights.</p>
          <button 
            className="back-to-chat-btn" 
            onClick={handleContinue}
            type="button"
          >
            <ArrowRight size={20} />
            Continue to Chat
          </button>
        </div>
      </div>
    );
  }

  // Use localTrendData or generate from moodHistory
  const currentTrendData = localTrendData || generateTrendsFromHistory(moodHistory);

  if (!currentTrendData) {
    return (
      <div className="mood-trend">
        <div className="mood-trend-content">
          <h2>No Mood Data Available</h2>
          <p>Unable to generate mood trends. Please track some moods first.</p>
          <button 
            className="back-to-chat-btn" 
            onClick={handleContinue}
            type="button"
          >
            <ArrowRight size={20} />
            Continue to Chat
          </button>
        </div>
      </div>
    );
  }

  console.log('Current trend data:', currentTrendData);

  // Get unique daily moods for chart
  const uniqueDailyMoods = currentTrendData.uniqueDailyMoods || (() => {
    const moodByDate = {};
    moodHistory.forEach(entry => {
      const dateKey = new Date(entry.timestamp).toDateString();
      if (!moodByDate[dateKey] || new Date(entry.timestamp) > new Date(moodByDate[dateKey].timestamp)) {
        moodByDate[dateKey] = entry;
      }
    });
    return Object.values(moodByDate).sort((a, b) => 
      new Date(a.timestamp) - new Date(b.timestamp)
    ).slice(-7);
  })();

  // Prepare chart data from unique daily moods
  const chartData = uniqueDailyMoods.map((entry, index) => ({
    day: `Day ${index + 1}`,
    mood: entry.mood_score || entry.score || 3,
    date: new Date(entry.timestamp).toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric' 
    })
  }));

  console.log('Chart data:', chartData);

  const getTrendIcon = () => {
    switch (currentTrendData.trend) {
      case 'improving':
        return <TrendingUp className="insight-positive" size={20} />;
      case 'declining':
        return <TrendingDown className="insight-warning" size={20} />;
      default:
        return <Minus size={20} />;
    }
  };

  const getTrendMessage = () => {
    const { trend, averageScore, lowDays, highDays, totalDaysTracked } = currentTrendData;
    
    // More intelligent message logic based on actual patterns
    if (lowDays >= 3 && totalDaysTracked >= 5) {
      return {
        type: 'warning',
        message: `I notice you've had ${lowDays} challenging days out of ${totalDaysTracked} days tracked recently. Remember, it's okay to have difficult days.`,
        showSupport: true
      };
    } else if (highDays >= 4 && totalDaysTracked >= 5) {
      return {
        type: 'positive',
        message: `Wonderful! You've been feeling great for ${highDays} out of ${totalDaysTracked} days recently. Keep up the positive momentum!`,
        showCheer: true
      };
    } else if (trend === 'improving') {
      return {
        type: 'positive',
        message: `Great news! Your mood has been improving with an average score of ${averageScore.toFixed(1)}/5.`
      };
    } else if (trend === 'declining') {
      return {
        type: 'warning',
        message: `Your mood has been declining recently with an average score of ${averageScore.toFixed(1)}/5.`,
        showSupport: true
      };
    } else {
      return {
        type: 'neutral',
        message: `Your mood has been stable with an average score of ${averageScore.toFixed(1)}/5 over ${totalDaysTracked} days.`
      };
    }
  };

  const trendMessage = getTrendMessage();

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div 
          style={{
            backgroundColor: 'var(--bubble-bot)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
            padding: '10px',
            color: 'var(--text-color)',
            boxShadow: '0 4px 12px var(--shadow-color)'
          }}
        >
          <p style={{ margin: 0, fontWeight: 'bold' }}>{data.date}</p>
          <p style={{ margin: 0, color: chartColors.line }}>
            Mood: {data.mood}/5
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="mood-trend">
      <div className="mood-trend-content-wide">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
          <h2 style={{ color: 'var(--primary-color)', margin: 0 }}>
            Your Mood Trends
          </h2>
          <button 
            onClick={refreshTrends}
            style={{
              background: 'none',
              border: 'none',
              color: 'var(--primary-color)',
              cursor: 'pointer',
              padding: '5px',
              borderRadius: '4px'
            }}
            title="Refresh trends"
            type="button"
          >
            <RefreshCw size={16} />
          </button>
        </div>
        
        <p style={{ color: 'var(--light-text)', marginBottom: '20px' }}>
          Here's how your mood has been over the past {currentTrendData.totalDaysTracked} days
        </p>

        <div className="mood-chart-wide">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
              <CartesianGrid 
                strokeDasharray="3 3" 
                stroke={chartColors.grid}
                opacity={0.3}
              />
              <XAxis 
                dataKey="date" 
                stroke={chartColors.text}
                fontSize={12}
              />
              <YAxis 
                domain={[1, 5]} 
                stroke={chartColors.text}
                fontSize={12}
              />
              <Tooltip content={<CustomTooltip />} />
              <Line
                type="monotone"
                dataKey="mood"
                stroke={chartColors.line}
                strokeWidth={3}
                dot={{ 
                  fill: chartColors.point, 
                  strokeWidth: 2, 
                  r: 6,
                  stroke: chartColors.line
                }}
                activeDot={{ 
                  r: 8, 
                  fill: chartColors.point,
                  stroke: chartColors.line,
                  strokeWidth: 2
                }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="mood-insights">
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '15px' }}>
            {getTrendIcon()}
            <span style={{ fontWeight: 'bold', fontSize: '1.1em' }}>
              Mood Analysis
            </span>
          </div>
          <p className={`insight-${trendMessage.type}`} style={{ marginBottom: '15px' }}>
            {trendMessage.message}
          </p>
          
          {/* Only show one contextual message based on the dominant pattern */}
          {trendMessage.showSupport && (
            <div style={{ 
              marginTop: '15px', 
              padding: '15px', 
              backgroundColor: 'rgba(255, 71, 87, 0.1)', 
              borderRadius: '8px',
              borderLeft: '4px solid var(--danger-color)'
            }}>
              <p style={{ color: 'var(--danger-color)', fontWeight: '500', margin: 0 }}>
                💙 I'm here to support you through this. Remember that difficult feelings are temporary, and you're not alone.
              </p>
            </div>
          )}
          
          {trendMessage.showCheer && (
            <div style={{ 
              marginTop: '15px', 
              padding: '15px', 
              backgroundColor: 'rgba(46, 213, 115, 0.1)', 
              borderRadius: '8px',
              borderLeft: '4px solid var(--success-color)'
            }}>
              <p style={{ color: 'var(--success-color)', fontWeight: '500', margin: 0 }}>
                🌟 It's wonderful to see you thriving! What's been contributing to your positive mood lately?
              </p>
            </div>
          )}
        </div>

        <button 
          className="back-to-chat-btn" 
          onClick={handleContinue} 
          style={{ marginTop: '20px' }}
          type="button"
        >
          <ArrowRight size={20} />
          Let's Chat
        </button>
      </div>
    </div>
  );
};

export default MoodTrendAnalysis;