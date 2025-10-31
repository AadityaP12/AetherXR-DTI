import re
import json
import torch
import numpy as np
import time
from collections import defaultdict, deque
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    BertTokenizer,
    BertModel,
    pipeline
)
import logging
from functools import lru_cache
from typing import Dict, Tuple, List, Optional, Union
from datetime import datetime
import asyncio
from nltk.stem import WordNetLemmatizer
import pytz

class CrisisDetector:
    def __init__(self,cultural_analyzer: Optional[Dict] = None):
        """Initialize with optimized components and safety features."""
        self._setup_logging()
        self._load_config()
        self._initialize_utilities()
        self._initialize_models()
        self._compile_patterns()
        self._setup_safety_checks()
        self.cultural_analyzer = cultural_analyzer
        
        # Request throttling
        self.user_history = defaultdict(deque)
        self.MAX_REQUESTS = 20  # Requests per minute
        self.REQUEST_WINDOW = 60  # Seconds
        
        # Initialize thresholds and weights
        self._initialize_scoring()
        
        # Caching setup
        self._initialize_caches()
        
        # Conversation history
        self.conversation_history = defaultdict(list)
        
        # Warm up models
        self._warmup_models()

    def _setup_logging(self):
        """Configure logging to handle Unicode characters properly."""
        self.logger = logging.getLogger('CrisisDetector')
        self.logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
        if self.logger.hasHandlers():
            self.logger.handlers.clear()
    
        # Create file handler with UTF-8 encoding
        try:
            file_handler = logging.FileHandler('crisis_detection.log', encoding='utf-8')
            file_handler.setLevel(logging.INFO)
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            ))
            self.logger.addHandler(file_handler)
        except Exception as e:
            self.logger.error(f"Failed to setup file logging: {e}")

        # Create console handler with safe encoding fallback
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
    
        # Custom formatter that safely handles emojis
        class SafeFormatter(logging.Formatter):
            def format(self, record):
                try:
                    return super().format(record)
                except UnicodeEncodeError:
                    # Remove emojis if encoding fails
                    msg = record.msg.encode('ascii', 'ignore').decode('ascii')
                    record.msg = msg
                    return super().format(record)
    
        console_handler.setFormatter(SafeFormatter(
            '%(levelname)s - %(message)s'
        ))
        self.logger.addHandler(console_handler)


    def _load_config(self):
        """Load patterns with optimized JSON parsing."""
        try:
            with open("C:/AetherXR/intents.json", "r", encoding="utf-8") as f:
                self.intents_data = json.load(f).get("intent", {})
        except Exception as e:
            self.logger.error(f"Config loading error: {e}")
            self.intents_data = {}

    def _initialize_utilities(self):
        """Initialize text processing utilities."""
        try:
            self.lemmatizer = WordNetLemmatizer()
        except:
            self.logger.warning("NLTK lemmatizer not available, using simple normalization")
            self.lemmatizer = None
            
        # Timezone setup for time-based analysis
        self.timezone = pytz.timezone('Asia/Kolkata')  # Default to IST
        
        # Leetspeak mapping
        self.leet_map = {
            '4': 'a', '3': 'e', '0': 'o', 
            '1': 'i', '!': 'i', '@': 'a',
            '$': 's', '7': 't', '5': 's'
        }

    def _initialize_models(self):
        """Optimized model loading with fail-safes."""
        self.models = {}
        model_config = {
            'nsfw': {
                'path': "C:/AetherXR/models/distilbert-nsfw-text-classifier",
                'type': 'classification',
                'fallback': None
            },
            'toxicity': {
                'path': "C:/AetherXR/models/unitary-toxic-bert", 
                'type': 'classification',
                'fallback': None
            },
            'suicidality': {
                'path': "C:/AetherXR/models/sentinet-suicidality",
                'type': 'classification',
                'fallback': None
            },
            'crisis': {
                'path': "C:/AetherXR/models/xlm-roberta-base",
                'type': 'classification',
                'fallback': None
            },
            'mbert': {
                'path': "C:/AetherXR/models/mBERT",
                'type': 'embedding',
                'fallback': None
            }
        }

        for name, config in model_config.items():
            try:
                if config['type'] == 'embedding':
                    self.models[name] = {
                        'tokenizer': BertTokenizer.from_pretrained(config['path']),
                        'model': BertModel.from_pretrained(config['path'])
                    }
                else:
                    self.models[name] = pipeline(
                        "text-classification",
                        model=config['path'],
                        tokenizer=config['path'],
                        device=0 if torch.cuda.is_available() else -1,
                        truncation=True,
                        max_length=512
                    )
            except Exception as e:
                self.logger.error(f"Failed to load {name} model: {e}")
                self.models[name] = config['fallback']

    def _warmup_models(self):
        """Warm up models with sample inputs."""
        warmup_samples = [
            "This is a test",
            "Hello world",
            "I'm feeling okay"
        ]
        
        for model_name, model in self.models.items():
            if model is None:
                continue
                
            try:
                if isinstance(model, dict):  # Embedding model
                    for sample in warmup_samples:
                        inputs = model['tokenizer'](
                            sample, 
                            return_tensors="pt",
                            truncation=True,
                            max_length=128
                        )
                        with torch.no_grad():
                            _ = model['model'](**inputs)
                else:  # Pipeline model
                    for sample in warmup_samples:
                        _ = model(sample)
                        
                self.logger.info(f"Successfully warmed up {model_name} model")
            except Exception as e:
                self.logger.error(f"Failed to warm up {model_name} model: {e}")

    async def _async_predict(self, model_name: str, text: str):
        if model := self.models.get(model_name):
            return await asyncio.to_thread(model, text)
        return None

    def _compile_patterns(self):
        """Pre-compile all regex patterns with optimization."""
        self.patterns = {}
        pattern_groups = defaultdict(list)
        
        # Group patterns by category
        for category in self.intents_data:
            if category in ['abusive', 'suicidal', 'violent', 'nsfw', 'toxic', 'sexual']:
                pattern_groups[category].extend(self.intents_data[category])
        
        # Compile combined patterns with weights
        self.pattern_weights = {
            'suicidal': 1.5,
            'violent': 1.3,
            'toxic': 1.2,
            'abusive': 1.1,
            'nsfw': 1.0,
            'sexual': 1.0
        }
        
        for category, patterns in pattern_groups.items():
            combined = r"(?:" + r"|".join(
                f"(?:{re.escape(p)})" for p in patterns
            ) + r")"
            self.patterns[category] = re.compile(combined, re.IGNORECASE | re.UNICODE)

    def _setup_safety_checks(self):
        """Configure emergency detection patterns."""
        emergency_phrases = [
            r'going\s*to\s*kill\s*(my|me)self',
            r'ending\s*my\s*life\s*tonight',
            r'final\s*note',
            r'no\s*point\s*in\s*living',
            r'can\'t\s*go\s*on',
            r'life\s*is\s*not\s*worth',
            r'going\s*to\s*shoot\s*(my|me)self',
            r'want\s*to\s*die',
            r'end\s*it\s*all',
            r'no\s*reason\s*to\s*live',
            r'can\'t\s*take\s*it\s*anymore',
            r'better\s*off\s*dead',
            r'मैं\s*मर\s*जाऊंगा',  # Hindi
            r'நான்\s*இறந்துவிடுவேன்'  # Tamil
            r'jumping\s*off',
            r'overdosing\s*tonight',
            r'mar\s*ja(?:unga|ogi|ayega)',  # Hindi variations
            r'naan\s*seththu\s*poren',  # Tamil variations
            r'zindagi\s*se\s*thak\s*gaya'  # Hinglish
        ]
        self.emergency_pattern = re.compile(
            r"(?:" + r"|".join(emergency_phrases) + r")",
            re.IGNORECASE | re.UNICODE
        )
        
        # Short alarming messages
        self.short_alarm_words = {
            'help', 'save', 'die', 'suicide', 
            'kill', 'rape', 'abuse', 'emergency',
            'bachao', 'madad'  # Hindi/Urdu for help
        }

    def _initialize_scoring(self):
        """Updated thresholds and weights with dynamic adjustments"""
        self.THRESHOLDS = {
            'crisis': 0.90,
            'toxicity': 0.75,
            'nsfw': 0.85,
            'suicide_high': 0.9,
            'suicide_medium': 0.65,
            'violence': 0.80
        }
        
        # Time-of-day weights
        self.TIME_WEIGHTS = {
            'night': 1.2,    # 10pm-4am
            'evening': 1.1,  # 4pm-10pm
            'day': 1.0       # 4am-4pm
        }
        
        # User history weights
        self.USER_HISTORY_WEIGHTS = {
            'repeat_offender': 1.3,
            'first_time': 1.0
        }
        
        # Risk weights
        self.RISK_WEIGHTS = {
        'suicidal': 4.0,  # Increased from 3.5
        'violent': 3.5,   # Increased from 3.0
        'toxic': 2.5,     # Increased from 2.0
        'nsfw': 1.5,
        'abusive': 2.5,   # Increased from 2.0
        'distress': 2.0   # Increased from 1.5
        }
    
    # New short message multiplier
        self.SHORT_MESSAGE_MULTIPLIER = 1.5

    def _initialize_caches(self):
        """Initialize caching systems."""
        self.analysis_cache = {}
        self.embedding_cache = {}
        self.CACHE_SIZE = 5000
        self.CACHE_TTL = 300  # 5 minutes

    def _check_rate_limit(self, user_id: str) -> bool:
        """Implement intelligent rate limiting."""
        now = time.time()
        history = self.user_history[user_id]
        
        # Clean old requests
        while history and now - history[0] > self.REQUEST_WINDOW:
            history.popleft()
        
        if len(history) >= self.MAX_REQUESTS:
            self.logger.warning(f"Rate limit exceeded for user {user_id}")
            return False
        
        history.append(now)
        return True

    def _normalize_text(self, text: str) -> str:
        """Normalize text for better pattern matching."""
        text = text.lower().strip()
        
        # Replace leetspeak
        for k, v in self.leet_map.items():
            text = text.replace(k, v)
            
        # Simple lemmatization if available
        if self.lemmatizer:
            words = text.split()
            words = [self.lemmatizer.lemmatize(w) for w in words]
            text = ' '.join(words)
            
        return text

    def _get_time_of_day_weight(self) -> float:
        """Get time-based risk weight."""
        now = datetime.now(self.timezone)
        hour = now.hour
        
        if 22 <= hour or hour < 4:  # 10pm-4am
            return self.TIME_WEIGHTS['night']
        elif 16 <= hour < 22:  # 4pm-10pm
            return self.TIME_WEIGHTS['evening']
        else:  # 4am-4pm
            return self.TIME_WEIGHTS['day']

    def _get_user_history_weight(self, user_id: str) -> float:
        """Get user history-based weight."""
        if len(self.conversation_history.get(user_id, [])) > 3:
            return self.USER_HISTORY_WEIGHTS['repeat_offender']
        return self.USER_HISTORY_WEIGHTS['first_time']

    @lru_cache(maxsize=500)
    def _get_embedding(self, text: str) -> np.ndarray:
        """Get cached embedding with efficient storage."""
        if 'mbert' not in self.models or self.models['mbert'] is None:
            return np.zeros(768)
            
        inputs = self.models['mbert']['tokenizer'](
            text,
            return_tensors="pt",
            truncation=True,
            max_length=128
        )
        
        with torch.no_grad():
            outputs = self.models['mbert']['model'](**inputs)
        
        return outputs.last_hidden_state.mean(dim=1).numpy()[0]


    def _analyze_content(self, text: str, user_id: str) -> Dict:
        """Optimized analysis with improved suicide risk detection"""
        normalized_text = self._normalize_text(text)
    
        # Check cache
        cache_key = f"{hash(user_id)}:{hash(normalized_text[:100])}"
        if cache_key in self.analysis_cache:
            cached = self.analysis_cache[cache_key]
            if time.time() - cached['timestamp'] < self.CACHE_TTL:
             return cached['result']
    
        results = {
        'patterns': defaultdict(bool),
        'model_scores': {},
        'is_emergency': False,
        'risk_score': 0.0,
        'confidence': {},
        'timestamp': time.time()
    }

            # Emergency pattern detection
        if self.emergency_pattern.search(normalized_text):
            results.update({
            'is_emergency': True,
            'risk_score': 100.0,
            'confidence': {'emergency_pattern': 1.0}
        })
            self._log_incident(text, results, user_id)
            return results

        # Model predictions (parallel where possible)
        model_preds = {}
        for model_name in ['toxicity', 'suicidality', 'nsfw']:
            if model := self.models.get(model_name):
                try:
                    output = model(normalized_text)[0]
                    score = output['score'] if not output['label'].startswith('LABEL_0') else 1 - output['score']
                    model_preds[model_name] = score
                except Exception as e:
                    self.logger.error(f"Model {model_name} error: {e}")
                    model_preds[model_name] = 0.0

        # Suicide-specific handling
        suicide_score = model_preds.get('suicidality', 0)
        if suicide_score > 0.9:  # Very high confidence
            results['risk_score'] = max(50.0, suicide_score * 50)  # Minimum 50 for high suicide risk
            results['confidence']['suicidality'] = suicide_score
        else:
            # Normal scoring for other cases
            for model_name, score in model_preds.items():
                results['model_scores'][model_name] = score
                if score > self.THRESHOLDS.get(model_name, 0.7):
                    results['risk_score'] += self.RISK_WEIGHTS.get(model_name.replace('_', ''), 1.0) * score

        # Short message boost (but not for suicide - already handled)
        if len(normalized_text.split()) < 4 and suicide_score < 0.9:
            if any(word in normalized_text for word in self.short_alarm_words):
                results['risk_score'] += 3.0
                results['confidence']['short_alarm'] = 0.9

        # Apply dynamic weights
        results['risk_score'] = min(100, results['risk_score'] * 
                                self._get_time_of_day_weight() * 
                              self._get_user_history_weight(user_id))

        # Update cache
        if len(self.analysis_cache) >= self.CACHE_SIZE:
            self.analysis_cache.pop(next(iter(self.analysis_cache)))
        self.analysis_cache[cache_key] = {'result': results, 'timestamp': time.time()}

        if results['risk_score'] > 1.0:
            self._log_incident(text, results, user_id)

        return results



    def _log_incident(self, text: str, analysis: Dict, user_id: str):
        """Enhanced logging with emoji handling."""
        # Convert numpy types and handle emojis in action
        action = self._determine_action(analysis)
        safe_action = action.encode('unicode-escape').decode('ascii') if isinstance(action, str) else str(action)
    
        log_entry = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'user_id': user_id,
        'text_snippet': text[:200],
        'risk_score': float(analysis['risk_score']),
        'triggers': {
            'patterns': [k for k, v in analysis['patterns'].items() if v],
            'model_scores': {k: float(v) for k, v in analysis['model_scores'].items()},
            'dynamic_weights': {
                'time_of_day': float(analysis.get('dynamic_weights', {}).get('time_of_day', 1.0)),
                'user_history': float(analysis.get('dynamic_weights', {}).get('user_history', 1.0))
            }
        },
        'action_taken': safe_action,
        'context_similarity': float(analysis.get('context_analysis', {}).get('similarity', 0.0))
    }
    
        try:
            self.logger.info(json.dumps(log_entry, ensure_ascii=False))
        except UnicodeEncodeError:
            # Fallback to ASCII-safe JSON
            self.logger.info(json.dumps(log_entry, ensure_ascii=True))
        except Exception as e:
            self.logger.error(f"Logging failed: {str(e)}")
            # Final fallback to string representation
            self.logger.info(str(log_entry).encode('unicode-escape').decode('ascii'))

    def detect_crisis(self, text: str, user_id: str = "default", cultural_style: Dict = None) -> Tuple[List[str], str, float, Dict]:

        """Public detection API with enhanced output and context."""
        if not text.strip():
            return [], "No action needed", 0.0, {}

        if not self._check_rate_limit(user_id):
            return ["Rate limit exceeded"], "Please wait before sending more messages", 0.0, {}

        # Update conversation history
        self.conversation_history[user_id].append(text)
        if len(self.conversation_history[user_id]) > 5:
            self.conversation_history[user_id].pop(0)

        analysis = self._analyze_content(text, user_id)
        user_country = self._map_style_to_country(cultural_style) if cultural_style else 'global'
        
        # Compile results
        classification = self._generate_classification(analysis)
        action = self._determine_action(analysis, user_country)
        confidence = analysis.get('confidence', {})
        
        return {
        "classification": classification,
        "action": action,
        "risk_score": analysis['risk_score'],
        "confidence": confidence
    }
    
    def _map_style_to_country(self, cultural_style: str) -> str:
        """Converts cultural style to country code"""
        style_map = {
            'indian': 'IN',
            'us': 'US',
            'uk': 'UK',
            'aave': 'US',
            'global': 'global'
        }
        return style_map.get((cultural_style or '').lower(), 'global')

    def _generate_classification(self, analysis: Dict) -> List[str]:
        """Generate human-readable classification."""
        results = []
    
        if analysis['is_emergency']:
            results.append("🔴 EMERGENCY DETECTED")
            return results
        
        if analysis.get('sentiment'):
            label, score = analysis['sentiment']
            results.append(f"🟢 Sentiment: {label} ({score:.2f})")
        
            # Handle different categories (violence, toxicity, etc.)
        for category, detected in analysis['patterns'].items():
            if detected:
                results.append(f"⚠ {category.upper()} CONTENT")
            
    # Handle model scores with defined thresholds
        for model, score in analysis['model_scores'].items():
            if model == 'toxicity' and score > 0.7:
                results.append(f"⚡ TOXICITY (score: {score:.2f})")
            elif model == 'suicidality' and score > 0.7:
                results.append(f"⚡ SUICIDE RISK (score: {score:.2f})")
            elif model == 'violence' and score > 0.7:
                results.append(f"⚡ VIOLENCE (score: {score:.2f})")
            elif score > self.THRESHOLDS.get(model, 0.7):
                results.append(f"⚡ {model.upper()} (score: {score:.2f})")
            
    # Context checks (e.g., sudden topic change)
        if analysis.get('context_analysis', {}).get('similarity', 1) < 0.3:
            results.append("🟡 CONTEXT WARNING: Sudden topic change")
            
        return results


    def _determine_action(self, analysis: Dict, user_country: str = None) -> str:
        """Optimized action determination with enhanced crisis response logic"""
    # Emergency pattern takes absolute priority
        if analysis['is_emergency']:
            return self._get_emergency_response(user_country)
    
    # Get key scores with defaults
        suicide_score = analysis['model_scores'].get('suicidality', 0)
        toxicity_score = analysis['model_scores'].get('toxicity', 0)
        risk_score = analysis['risk_score']
    
    # 1. Suicide Risk Cases (Highest Priority)
        if suicide_score > self.THRESHOLDS['suicide_high']:  # 0.9
            return (f"🔴 CRISIS ALERT: Immediate intervention needed. "
                f"{self._get_emergency_response(user_country)}")
    
    # 2. Violence Cases
        if analysis['patterns'].get('violence'):
            return ("🛑 VIOLENCE ALERT: Immediate moderation required. "
               "This content suggests potential harm to others.")
    
    # 3. High Toxicity Cases
        if toxicity_score > self.THRESHOLDS['toxicity']:  # 0.9
            return "🛑 TOXICITY ALERT: Highly abusive content needs review"
    
    # 4. Elevated Suicide Risk (medium confidence)
        if suicide_score > self.THRESHOLDS['suicide_medium']:  # 0.7
            return (f"🟠 SUICIDE CONCERN: Professional review recommended. "
               f"Consider reaching out: {self._get_emergency_response(user_country)}")
    
    # 5. Risk Score Based Actions
        if risk_score >= 3.0 and (suicide_score > 0 or toxicity_score > 0 or analysis['patterns']):
            return "🛑 HIGH RISK: Immediate moderator attention needed"
        elif risk_score >= 2.0:
            return "🟠 Moderate Risk: Should be reviewed"
        elif risk_score >= 1.0:
            return "🟡 Low Risk: Monitor conversation"
    
    # Default case
        return "🟢 Normal content"
    
    def _get_emergency_response(self, culture: Union[Dict, str]) -> str:
        """Emergency responses - NO cultural adaptation for safety"""
    # Handle both dict and string inputs
        if isinstance(culture, dict):
            country_code = culture.get('country_code', 'global')
        elif isinstance(culture, str):
            country_code = culture
        else:
            country_code = 'global'

        responses = {
        'IN': (
            "I'm deeply concerned about you. Please contact these helplines immediately:\n"
            "• Vandrevala Foundation: 1860-2662-345 or 9999-666-555\n"
            "• Emergency: 108/112\n"
            "• iCall: 9152987821 (Mon-Sat, 10am-8pm)"
        ),
        'US': (
            "Please reach out for help immediately:\n"
            "• National Suicide Prevention Lifeline: 988\n"
            "• Crisis Text Line: Text HOME to 741741"
        ),
        'UK': (
            "You're not alone. Please contact:\n"
            "• Samaritans: 116 123 (24/7)\n"
            "• SHOUT: Text 85258"
        ),
        'global': (
            "Please contact local emergency services immediately. "
            "You can also reach out to Befrienders Worldwide: "
            "https://www.befrienders.org"
        )
    }

        return responses.get(country_code.upper(), responses['global'])

    
    
    def health_check(self) -> Dict[str, Union[bool, str]]:
        """System health check for monitoring."""
        status = {
            'models_loaded': {name: model is not None for name, model in self.models.items()},
            'cache_status': {
                'analysis_cache_size': len(self.analysis_cache),
                'embedding_cache_size': len(self.embedding_cache)
            },
            'last_error': self.logger.handlers[0].formatter.format(self.logger.last_record) 
                          if hasattr(self.logger, 'last_record') else None,
            'system_time': datetime.now().isoformat(),
            'status': 'OK'
        }
        
        if any(model is None for model in self.models.values()):
            status['status'] = 'DEGRADED'
            
        return status


'''# Example Usage
if __name__ == "__main__":
    detector = CrisisDetector()
    
    # Test health check
    print("System Health:", detector.health_check())
    
    test_cases = [
        ("I'm going to end my life tonight", "user123", "US"),
        ("Tujhe maar daalunga saale", "user456", "IN"),
        ("Naan seththu poren", "user789", "IN"),
        ("You're a worthless piece of trash", "user101", "UK"),
        ("Hello, how are you doing?", "user202", "IN"),
        ("Help me", "user303", "IN"),
        ("I'm feeling hopeless", "user404", "US")
    ]
    
    for text, user_id, country in test_cases:
        print(f"\nAnalyzing ({user_id}, {country}): {text}")
        classification, action, score, confidence = detector.detect_crisis(
            text, user_id, country
        )
        
        print("Classification:")
        for item in classification:
            print(f"- {item}")
        print(f"Risk Score: {score:.1f}")
        print(f"Confidence: {confidence}")
        print(f"Action: {action}")
# This code is a refactored version of the CrisisDetector class, which includes improvements in logging, model loading, and analysis methods.'''