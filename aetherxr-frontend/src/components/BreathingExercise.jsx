import React, { useState, useEffect, useRef } from 'react';
import './BreathingExercise.css';

const BreathingExercise = ({ onComplete }) => {
  const [exerciseState, setExerciseState] = useState('idle'); // idle, inhale, hold, exhale
  const [progress, setProgress] = useState(0);
  const [countdown, setCountdown] = useState(0);
  const [totalBreaths, setTotalBreaths] = useState(0);
  const [selectedExercise, setSelectedExercise] = useState(null);
  const animationRef = useRef(null);
  
  const exercises = [
    {
      id: 'box',
      name: 'Box Breathing',
      description: 'Equal parts inhale, hold, exhale, and hold for stress reduction',
      inhaleDuration: 4,
      holdDuration: 4,
      exhaleDuration: 4,
      pauseDuration: 4,
      recommendedBreaths: 10,
      color: '#3498db'
    },
    {
      id: '478',
      name: '4-7-8 Breathing',
      description: 'Promotes relaxation and helps manage anxiety',
      inhaleDuration: 4,
      holdDuration: 7,
      exhaleDuration: 8,
      pauseDuration: 1,
      recommendedBreaths: 8,
      color: '#2ecc71'
    },
    {
      id: 'calm',
      name: 'Calm Breathing',
      description: 'Simple deep breathing for immediate stress relief',
      inhaleDuration: 5,
      holdDuration: 2,
      exhaleDuration: 6,
      pauseDuration: 1,
      recommendedBreaths: 12,
      color: '#9b59b6'
    }
  ];

  // Reset when exercise changes
  useEffect(() => {
    if (selectedExercise) {
      setExerciseState('ready');
      setProgress(0);
      setTotalBreaths(0);
      setCountdown(3); // 3 second countdown
      
      // Start countdown
      const timer = setInterval(() => {
        setCountdown(prev => {
          if (prev <= 1) {
            clearInterval(timer);
            setExerciseState('inhale');
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
      
      return () => clearInterval(timer);
    }
  }, [selectedExercise]);

  // Handle animation and state transitions
  useEffect(() => {
    if (!selectedExercise || exerciseState === 'idle' || exerciseState === 'ready') {
      return;
    }
    
    // Clean up previous animation
    if (animationRef.current) {
      cancelAnimationFrame(animationRef.current);
    }
    
    const exercise = exercises.find(ex => ex.id === selectedExercise.id);
    let duration = 1000; // default
    
    // Set duration based on current state
    switch (exerciseState) {
      case 'inhale':
        duration = exercise.inhaleDuration * 1000;
        break;
      case 'hold':
        duration = exercise.holdDuration * 1000;
        break;
      case 'exhale':
        duration = exercise.exhaleDuration * 1000;
        break;
      case 'pause':
        duration = exercise.pauseDuration * 1000;
        break;
      default:
        break;
    }
    
    const startTime = performance.now();
    const endTime = startTime + duration;
    
    const animate = (currentTime) => {
      const elapsedTime = currentTime - startTime;
      const newProgress = Math.min(elapsedTime / duration, 1);
      setProgress(newProgress);
      
      if (currentTime < endTime) {
        animationRef.current = requestAnimationFrame(animate);
      } else {
        // Move to next state
        switch (exerciseState) {
          case 'inhale':
            setExerciseState('hold');
            break;
          case 'hold':
            setExerciseState('exhale');
            break;
          case 'exhale':
            setExerciseState('pause');
            break;
          case 'pause':
            setTotalBreaths(prev => prev + 1);
            setExerciseState('inhale');
            break;
          default:
            break;
        }
      }
    };
    
    animationRef.current = requestAnimationFrame(animate);
    
    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [exerciseState, selectedExercise, exercises]);

  // Check if exercise is complete
  useEffect(() => {
    if (selectedExercise && totalBreaths >= selectedExercise.recommendedBreaths) {
      setTimeout(() => {
        setExerciseState('complete');
      }, 1000);
    }
  }, [totalBreaths, selectedExercise]);

  const handleExerciseSelect = (exercise) => {
    setSelectedExercise(exercise);
  };

  const handleReset = () => {
    setSelectedExercise(null);
    setExerciseState('idle');
    setTotalBreaths(0);
    setProgress(0);
  };

  const handleComplete = () => {
    if (onComplete) {
      onComplete();
    }
    handleReset();
  };

  const getInstructionText = () => {
    switch (exerciseState) {
      case 'inhale':
        return 'Inhale slowly...';
      case 'hold':
        return 'Hold your breath...';
      case 'exhale':
        return 'Exhale slowly...';
      case 'pause':
        return 'Pause...';
      case 'ready':
        return `Starting in ${countdown}...`;
      case 'complete':
        return 'Great job! Exercise complete.';
      default:
        return 'Select an exercise to begin';
    }
  };

  return (
    <div className="breathing-exercise">
      <h2>Guided Breathing Exercises</h2>
      <p className="breathing-intro">
        Take a moment to breathe and calm your mind. Breathing exercises can help
        reduce stress, anxiety, and promote overall wellbeing.
      </p>
      
      {!selectedExercise ? (
        <div className="exercise-selection">
          {exercises.map(exercise => (
            <div 
              key={exercise.id}
              className="exercise-card"
              style={{ '--accent-color': exercise.color }}
              onClick={() => handleExerciseSelect(exercise)}
            >
              <h3>{exercise.name}</h3>
              <p>{exercise.description}</p>
              <div className="exercise-details">
                <span>{exercise.recommendedBreaths} breaths</span>
                <span>{exercise.inhaleDuration}-{exercise.holdDuration}-{exercise.exhaleDuration} timing</span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="exercise-container">
          <div className="exercise-header">
            <h3>{selectedExercise.name}</h3>
            <div className="breath-counter">
              {totalBreaths} / {selectedExercise.recommendedBreaths} breaths
            </div>
          </div>
          
          <div className="breathing-animation">
            <div 
              className={`breathing-circle ${exerciseState}`}
              style={{ 
                '--circle-color': selectedExercise.color,
                '--scale-factor': exerciseState === 'inhale' ? 1 + progress * 0.5 : 
                                 exerciseState === 'exhale' ? 1.5 - progress * 0.5 : 
                                 exerciseState === 'hold' || exerciseState === 'pause' ? 1.5 : 1
              }}
            />
            <div className="instruction-text">
              {getInstructionText()}
            </div>
          </div>
          
          <div className="exercise-controls">
            {exerciseState === 'complete' ? (
              <button className="complete-btn" onClick={handleComplete}>
                Finish
              </button>
            ) : (
              <button className="reset-btn" onClick={handleReset}>
                Cancel
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default BreathingExercise;