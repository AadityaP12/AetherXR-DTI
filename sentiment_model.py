from transformers import pipeline
from functools import lru_cache
import logging
from typing import Tuple
import torch

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pre-initialize model (moved outside function for better performance)
try:
    sentiment_model_dir = "C:/AetherXR/models/sentiment_analysis"
    sentiment_analyzer = pipeline(
        "text-classification", 
        model=sentiment_model_dir, 
        tokenizer=sentiment_model_dir,
        device="cuda" if torch.cuda.is_available() else "cpu",
        truncation=True,
        max_length=512
    )
    logger.info("✅ Sentiment Model loaded successfully!")
except Exception as e:
    logger.error(f"❌ Failed to load Sentiment Model: {e}")
    sentiment_analyzer = None

# Optimized emotion mapping (pre-processed for faster lookup)
EMOTION_MAPPING = {
    "neutral": "Neutral",
    "joy": "Happiness",
    "excitement": "Happiness",
    "relief": "Happiness",
    "sadness": "Sadness",
    "loneliness": "Sadness",
    "grief": "Sadness",
    "frustration": "Anger",
    "resentment": "Anger",
    "rage": "Anger",
    "worry": "Fear/Anxiety",
    "nervousness": "Fear/Anxiety",
    "panic": "Fear/Anxiety",
    "hopelessness": "Despair/Hopelessness",
    "despair": "Despair/Hopelessness",
    "suicidal": "Despair/Hopelessness",
    "disgust": "Disgust",
    "envy": "Envy",
    "embarrassment": "Embarrassment"
}

# Common neutral phrases cache
COMMON_NEUTRAL_PHRASES = {
    "hello", "hi", "ok", "okay", "thanks", "thank you", 
    "goodbye", "bye", "yes", "no", "maybe", "i see"
}

@lru_cache(maxsize=100)
def analyze_emotion(user_message: str) -> Tuple[str, float]:
    """
    Optimized emotion analysis with caching and pre-processing.
    
    Args:
        user_message: Input text to analyze
        
    Returns:
        Tuple of (emotion_label, confidence_score)
    """
    # Early return for empty or very short messages
    if not user_message.strip():
        return "Neutral", 0.0

    # Check for key violent/aggressive terms
    aggressive_terms = ["kill", "hurt", "death", "suicide", "attack", "fight"]
    if any(term in user_message.lower() for term in aggressive_terms):
        return "Anger", 0.95  # High confidence for aggressive language
        
    # Fast check for common neutral phrases
    lower_msg = user_message.lower().strip()
    if any(phrase in lower_msg for phrase in COMMON_NEUTRAL_PHRASES):
        return "Neutral", 0.95  # High confidence for known neutral phrases
    
    # Return default if model failed to load
    if not sentiment_analyzer:
        return "Neutral", 0.0
    
    try:
        # Batch processing would be better here if analyzing multiple messages
        result = sentiment_analyzer(user_message)[0]
        detected_label = result['label'].lower()
        confidence = result['score']
        
        # Direct dictionary lookup (O(1) complexity)
        emotion = EMOTION_MAPPING.get(detected_label, "Neutral")
        
        # Adjust confidence for less common emotions
        if emotion in ["Despair/Hopelessness", "Suicidal"]:
            confidence *= 1.2  # Boost confidence for critical emotions
        elif emotion == "Neutral":
            confidence *= 0.9  # Slightly reduce for neutral
            
        return emotion, min(confidence, 1.0)  # Cap confidence at 1.0
        
    except Exception as e:
        logger.error(f"Sentiment analysis error: {e}", exc_info=True)
        return "Neutral", 0.0


# Warm-up the cache (optional, can be done during initialization)
if sentiment_analyzer:
    analyze_emotion("hello")
    analyze_emotion("i'm so happy")
    analyze_emotion("this is terrible")