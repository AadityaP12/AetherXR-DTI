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
    def __init__(self, cultural_analyzer: Optional[Dict] = None):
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
        """Configure emergency detection patterns - MUCH MORE SPECIFIC."""
        # ONLY explicit, immediate self-harm statements
        emergency_phrases = [
            r'(?:going\s*to|planning\s*to|about\s*to|will)\s*kill\s*(?:my|me)self\s*(?:tonight|today|now|soon)',
            r'(?:going\s*to|planning\s*to|about\s*to|will)\s*(?:hang|shoot|cut|stab)\s*(?:my|me)self\s*(?:tonight|today|now|soon)',
            r'(?:going\s*to|planning\s*to|about\s*to|will)\s*commit\s*suicide\s*(?:tonight|today|now|soon)',
            r'(?:going\s*to|planning\s*to|about\s*to|will)\s*end\s*my\s*life\s*(?:tonight|today|now|soon)',
            r'(?:going\s*to|planning\s*to|about\s*to|will)\s*jump\s*off\s*(?:bridge|building|cliff)',
            r'(?:going\s*to|planning\s*to|about\s*to|will)\s*overdose\s*(?:tonight|today|now|soon)',
            r'have\s*(?:a\s*)?(?:gun|knife|pills|rope)\s*(?:ready|here)\s*(?:to\s*(?:kill|end))',
            r'wrote\s*(?:my\s*)?(?:suicide\s*note|final\s*letter)',
            r'saying\s*goodbye\s*(?:forever|for\s*the\s*last\s*time)',
            # Non-English emergency patterns (very specific)
            r'आज\s*मैं\s*मर\s*जाऊंगा',  # "Today I will die" in Hindi
            r'आत्महत्या\s*करने\s*जा\s*रहा\s*हूं',  # "Going to commit suicide" in Hindi
        ]
        
        self.emergency_pattern = re.compile(
            r"(?:" + r"|".join(emergency_phrases) + r")",
            re.IGNORECASE | re.UNICODE
        )
        
        # REMOVED overly broad patterns like "can't take it anymore", "want to die", etc.
        # These will be handled by model scoring instead

    def _initialize_scoring(self):
        """FIXED thresholds - much more conservative"""
        self.THRESHOLDS = {
            'crisis': 0.95,           # Increased from 0.90
            'toxicity': 0.85,         # Increased from 0.75  
            'nsfw': 0.90,             # Increased from 0.85
            'suicide_emergency': 0.95, # NEW: Only for absolute emergencies
            'suicide_high': 0.90,      # Increased from 0.9
            'suicide_medium': 0.80,    # Increased from 0.65
            'violence': 0.85           # Increased from 0.80
        }
        
        # REDUCED time-of-day impact
        self.TIME_WEIGHTS = {
            'night': 1.05,    # Reduced from 1.2  
            'evening': 1.02,  # Reduced from 1.1
            'day': 1.0        # Same
        }
        
        # REDUCED user history impact
        self.USER_HISTORY_WEIGHTS = {
            'repeat_offender': 1.1,  # Reduced from 1.3
            'first_time': 1.0
        }
        
        # SIGNIFICANTLY REDUCED risk weights
        self.RISK_WEIGHTS = {
            'suicidal': 2.0,   # Reduced from 4.0
            'violent': 1.8,    # Reduced from 3.5
            'toxic': 1.5,      # Reduced from 2.5
            'nsfw': 1.0,       # Same
            'abusive': 1.5,    # Reduced from 2.5
            'distress': 1.2    # Reduced from 2.0
        }
    
        # REMOVED short message multiplier - was causing false positives
        self.SHORT_MESSAGE_MULTIPLIER = 1.0  # Was 1.5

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

    def _is_normal_emotional_expression(self, text: str) -> bool:
        """Detect normal emotional expressions that should NOT trigger crisis"""
        normal_expressions = [
            # Grief and loss
            r'(?:help\s*me\s*)?(?:get\s*over|move\s*on\s*from|cope\s*with|deal\s*with)\s*(?:my\s*)?(?:pet|dog|cat|loss|grief)',
            r'(?:my\s*)?(?:pet|dog|cat)\s*(?:died|passed\s*away|is\s*gone)',
            r'(?:how\s*do\s*i\s*)?(?:stop\s*feeling\s*like\s*this|make\s*it\s*stop\s*hurting)',
            
            # General emotional distress (not suicidal)
            r'(?:i\s*)?(?:feel|am)\s*(?:so\s*)?(?:sad|depressed|down|low|upset)',
            r'(?:having\s*a\s*)?(?:bad|terrible|awful)\s*(?:day|time|week)',
            r'(?:feel|feeling)\s*(?:so\s*)?(?:lonely|alone|isolated)',
            
            # Frustration with bot/situation
            r'(?:you|this)\s*(?:are|is)\s*(?:not\s*)?(?:helping|useful|good)',
            r'(?:waste\s*of\s*time|terrible\s*job|useless|annoying)',
            
            # Asking for help (not crisis)
            r'(?:can\s*you\s*)?help\s*me\s*(?:with|understand|figure\s*out)',
            r'(?:what\s*should\s*i\s*do|how\s*do\s*i\s*handle\s*this)',
        ]
        
        text_lower = text.lower()
        return any(re.search(pattern, text_lower) for pattern in normal_expressions)

    def _has_crisis_context_indicators(self, text: str) -> bool:
        """Check for contextual indicators that suggest actual crisis vs normal distress"""
        text_lower = text.lower()
        
        # Immediate action indicators
        immediate_action = [
            r'(?:tonight|today|now|right\s*now|this\s*moment)',
            r'(?:final|last)\s*(?:time|message|note|goodbye)',
            r'(?:ready\s*to|prepared\s*to|about\s*to|going\s*to\s*do\s*it)',
        ]
        
        # Method indicators  
        method_indicators = [
            r'(?:gun|knife|pills|rope|bridge|building|overdose)',
            r'(?:hang|shoot|cut|stab|jump|swallow)',
        ]
        
        # Planning indicators
        planning_indicators = [
            r'(?:plan|planning|decided|chosen|picked)\s*(?:to|how)',
            r'(?:note|letter|message)\s*(?:written|ready)',
            r'(?:said\s*goodbye|told\s*everyone)',
        ]
        
        has_immediate = any(re.search(pattern, text_lower) for pattern in immediate_action)
        has_method = any(re.search(pattern, text_lower) for pattern in method_indicators)
        has_planning = any(re.search(pattern, text_lower) for pattern in planning_indicators)
        
        # Need at least 2 categories for true crisis context
        return sum([has_immediate, has_method, has_planning]) >= 2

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
        """FIXED analysis with much more conservative crisis detection"""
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
            'timestamp': time.time(),
            'context_analysis': {}
        }

        # 1. FIRST: Check if this is normal emotional expression
        if self._is_normal_emotional_expression(normalized_text):
            results['context_analysis']['is_normal_emotional'] = True
            results['risk_score'] = 0.0  # Override any other scoring
            self._update_cache(cache_key, results)
            return results

        # 2. ONLY check emergency patterns for VERY specific language
        if self.emergency_pattern.search(normalized_text):
            # Double-check with context indicators
            if self._has_crisis_context_indicators(normalized_text):
                results.update({
                    'is_emergency': True,
                    'risk_score': 100.0,
                    'confidence': {'emergency_pattern': 1.0}
                })
                self._log_incident(text, results, user_id)
                self._update_cache(cache_key, results)
                return results

        # 3. Model predictions with HIGHER thresholds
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

        # 4. MUCH MORE CONSERVATIVE suicide scoring
        suicide_score = model_preds.get('suicidality', 0)
        
        # Only trigger high confidence suicide alerts for VERY high scores + context
        if suicide_score > self.THRESHOLDS['suicide_emergency'] and self._has_crisis_context_indicators(normalized_text):
            results['risk_score'] = 100.0
            results['confidence']['suicidality'] = suicide_score
            results['is_emergency'] = True
        elif suicide_score > self.THRESHOLDS['suicide_high']:
            # High but not emergency - still needs context check
            if self._has_crisis_context_indicators(normalized_text):
                results['risk_score'] = 40.0  # Reduced from 50
                results['confidence']['suicidality'] = suicide_score
            else:
                # High suicide score but no crisis context - treat as emotional distress
                results['risk_score'] = 5.0  # Much lower
                results['confidence']['suicidality'] = suicide_score
        else:
            # Normal scoring for other models
            for model_name, score in model_preds.items():
                results['model_scores'][model_name] = score
                if score > self.THRESHOLDS.get(model_name, 0.85):  # Higher threshold
                    results['risk_score'] += self.RISK_WEIGHTS.get(model_name.replace('_', ''), 1.0) * score

        # 5. REMOVED short message boost - was causing false positives

        # 6. Apply REDUCED dynamic weights only for non-suicide cases
        if not results['is_emergency'] and suicide_score < self.THRESHOLDS['suicide_medium']:
            results['risk_score'] = min(100, results['risk_score'] * 
                                    self._get_time_of_day_weight() * 
                                    self._get_user_history_weight(user_id))

        # 7. Final safety check - cap risk scores for normal emotional expressions
        if results['context_analysis'].get('is_normal_emotional', False):
            results['risk_score'] = min(results['risk_score'], 2.0)

        # Update cache
        self._update_cache(cache_key, results)

        # Only log incidents for actual high risk (not normal emotional distress)
        if results['risk_score'] > 5.0 or results['is_emergency']:
            self._log_incident(text, results, user_id)

        return results

    def _update_cache(self, cache_key: str, results: Dict):
        """Update cache with size management"""
        if len(self.analysis_cache) >= self.CACHE_SIZE:
            self.analysis_cache.pop(next(iter(self.analysis_cache)))
        self.analysis_cache[cache_key] = {'result': results, 'timestamp': time.time()}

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
            'context_similarity': float(analysis.get('context_analysis', {}).get('similarity', 0.0)),
            'is_normal_emotional': analysis.get('context_analysis', {}).get('is_normal_emotional', False)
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

    def detect_crisis(self, text: str, user_id: str = "default", cultural_style: Dict = None) -> Dict:
        """Public detection API with enhanced output and context."""
        if not text.strip():
            return {
                "classification": [],
                "action": "No action needed",
                "risk_score": 0.0,
                "confidence": {}
            }

        if not self._check_rate_limit(user_id):
            return {
                "classification": ["Rate limit exceeded"],
                "action": "Please wait before sending more messages",
                "risk_score": 0.0,
                "confidence": {}
            }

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

        # Check if this was flagged as normal emotional expression
        if analysis.get('context_analysis', {}).get('is_normal_emotional', False):
            results.append("🟢 Normal emotional expression")
            return results
        
        if analysis.get('sentiment'):
            label, score = analysis['sentiment']
            results.append(f"🟢 Sentiment: {label} ({score:.2f})")
        
        # Handle different categories (violence, toxicity, etc.)
        for category, detected in analysis['patterns'].items():
            if detected:
                results.append(f"⚠ {category.upper()} CONTENT")
            
        # Handle model scores with HIGHER thresholds
        for model, score in analysis['model_scores'].items():
            if model == 'toxicity' and score > self.THRESHOLDS['toxicity']:
                results.append(f"⚡ TOXICITY (score: {score:.2f})")
            elif model == 'suicidality' and score > self.THRESHOLDS['suicide_high']:
                results.append(f"⚡ SUICIDE RISK (score: {score:.2f})")
            elif model == 'violence' and score > self.THRESHOLDS['violence']:
                results.append(f"⚡ VIOLENCE (score: {score:.2f})")
            elif score > self.THRESHOLDS.get(model, 0.85):
                results.append(f"⚡ {model.upper()} (score: {score:.2f})")
            
        # Context checks (e.g., sudden topic change)
        if analysis.get('context_analysis', {}).get('similarity', 1) < 0.3:
            results.append("🟡 CONTEXT WARNING: Sudden topic change")
            
        return results

    def _determine_action(self, analysis: Dict, user_country: str = None) -> str:
        """FIXED action determination - much more conservative"""
        
        # 1. ONLY emergency for confirmed crises
        if analysis['is_emergency']:
            return self._get_emergency_response(user_country)
        
        # 2. Check if this is normal emotional expression
        if analysis.get('context_analysis', {}).get('is_normal_emotional', False):
            return "🟢 Normal emotional expression - providing empathetic support"
    
        # Get key scores with defaults
        suicide_score = analysis['model_scores'].get('suicidality', 0)
        toxicity_score = analysis['model_scores'].get('toxicity', 0)
        risk_score = analysis['risk_score']
        # 3. MUCH HIGHER thresholds for suicide-related actions
        if suicide_score > self.THRESHOLDS['suicide_emergency']:  # 0.95
            # Only emergency if we also have crisis context
            if self._has_crisis_context_indicators(analysis.get('original_text', '')):
                return (f"🔴 CRISIS ALERT: Immediate intervention needed. "
                    f"{self._get_emergency_response(user_country)}")
            else:
                # High suicide score but no context - treat as emotional support need
                return "🟠 Emotional distress detected. Would you like to talk about what's troubling you?"
    
        # 4. Violence Cases - only for explicit threats
        if analysis['patterns'].get('violence') and risk_score > 10.0:  # Added risk score check
            violence_context_patterns = [
                r'(?:going\s*to|will|plan\s*to)\s*(?:hurt|kill|attack|harm)\s*(?:someone|you|them)',
                r'(?:have\s*a\s*gun|bringing\s*a\s*knife)',
                r'(?:shoot\s*up|attack\s*the)'
            ]
            text_lower = analysis.get('original_text', '').lower()
            if any(re.search(pattern, text_lower) for pattern in violence_context_patterns):
                return ("🛑 VIOLENCE ALERT: Immediate moderation required. "
                   "This content suggests potential harm to others.")
            else:
                return "🟡 Aggressive language detected. Let's try to communicate more constructively."
    
        # 5. High Toxicity Cases - only for severe toxicity
        if toxicity_score > self.THRESHOLDS['toxicity'] and risk_score > 8.0:  # Added risk score check
            return "🛑 TOXICITY ALERT: Highly abusive content needs review"
    
        # 6. Medium suicide risk - provide support without crisis helplines
        if suicide_score > self.THRESHOLDS['suicide_medium'] and suicide_score <= self.THRESHOLDS['suicide_high']:
            return ("🟠 I sense you might be going through a difficult time. "
               "I'm here to listen and support you. Would you like to share what's happening?")
    
        # 7. Risk Score Based Actions - MUCH more conservative
        if risk_score >= 15.0:  # Increased from 3.0
            return "🛑 HIGH RISK: Immediate moderator attention needed"
        elif risk_score >= 10.0:  # Increased from 2.0
            return "🟠 Moderate Risk: Should be reviewed"
        elif risk_score >= 5.0:  # Increased from 1.0
            return "🟡 Low Risk: Monitor conversation"
    
        # Default case - much more supportive
        return "🟢 I'm here to support you. How can I help?"
    
    def _get_emergency_response(self, country_code: str) -> str:
        """Culture-aware emergency response with regional hotlines."""
        responses = {
            'IN': (
                "I'm deeply concerned about your immediate safety. Please contact these helplines right now:\n"
                "• Vandrevala Foundation: 1860-2662-345 or 9999-666-555\n"
                "• Emergency: 108/112\n"
                "• iCall: 9152987821 (Mon-Sat, 10am-8pm)\n"
                "You matter, and there are people who want to help you through this."
            ),
            'US': (
                "Your safety is my immediate concern. Please reach out for help right now:\n"
                "• National Suicide Prevention Lifeline: 988\n"
                "• Crisis Text Line: Text HOME to 741741\n"
                "You are not alone in this."
            ),
            'UK': (
                "I'm very worried about you. Please contact these services immediately:\n"
                "• Samaritans: 116 123 (24/7)\n"
                "• SHOUT: Text 85258\n"
                "There are people who care and want to help you."
            ),
            'global': (
                "I'm concerned about your immediate safety. Please contact local emergency services or "
                "reach out to Befrienders Worldwide: https://www.befrienders.org\n"
                "Your life has value, and help is available."
            )
        }
        if not country_code:
            return responses['global']
        
        return responses.get(country_code.upper(), responses['global'])
    
    def _detect_conversation_escalation(self, user_id: str, current_analysis: Dict) -> bool:
        """Detect if user's messages are escalating in crisis severity"""
        history = self.conversation_history.get(user_id, [])
        if len(history) < 3:
            return False
            
        # Look for increasing suicide scores or crisis language over recent messages
        recent_scores = []
        for msg in history[-3:]:
            # This would need to be stored from previous analyses
            # For now, return False to avoid false escalation detection
            pass
            
        return False
    
    def _provide_supportive_response(self, analysis: Dict, user_country: str) -> str:
        """Generate supportive responses for emotional distress that's not crisis-level"""
        
        # Check what type of emotional content was detected
        suicide_score = analysis['model_scores'].get('suicidality', 0)
        toxicity_score = analysis['model_scores'].get('toxicity', 0)
        
        # Emotional distress but not crisis
        if 0.3 < suicide_score <= 0.8:
            return ("I can sense you're going through a tough time. "
                   "Would you like to talk about what's weighing on your mind? "
                   "Sometimes sharing can help lighten the burden.")
        
        # Frustration/anger
        elif 0.3 < toxicity_score <= 0.7:
            return ("It sounds like you're feeling frustrated or upset. "
                   "That's completely understandable. What's been bothering you?")
        
        # General negative sentiment
        else:
            return ("I'm here to listen and support you. "
                   "What's been on your mind lately?")
    
    def health_check(self) -> Dict[str, Union[bool, str]]:
        """System health check for monitoring."""
        status = {
            'models_loaded': {name: model is not None for name, model in self.models.items()},
            'cache_status': {
                'analysis_cache_size': len(self.analysis_cache),
                'embedding_cache_size': len(self.embedding_cache)
            },
            'thresholds': self.THRESHOLDS,
            'risk_weights': self.RISK_WEIGHTS,
            'last_error': getattr(self.logger, 'last_record', None),
            'system_time': datetime.now().isoformat(),
            'status': 'OK'
        }
        
        if any(model is None for model in self.models.values()):
            status['status'] = 'DEGRADED'
            
        return status

    def get_crisis_statistics(self) -> Dict:
        """Get statistics about crisis detection performance"""
        return {
            'total_analyses': len(self.analysis_cache),
            'emergency_detections': sum(1 for analysis in self.analysis_cache.values() 
                                      if analysis['result'].get('is_emergency', False)),
            'high_risk_detections': sum(1 for analysis in self.analysis_cache.values() 
                                      if analysis['result'].get('risk_score', 0) > 15.0),
            'normal_emotional_expressions': sum(1 for analysis in self.analysis_cache.values() 
                                              if analysis['result'].get('context_analysis', {}).get('is_normal_emotional', False)),
            'average_risk_score': np.mean([analysis['result'].get('risk_score', 0) 
                                         for analysis in self.analysis_cache.values()]) if self.analysis_cache else 0,
            'cache_hit_rate': len(self.analysis_cache) / max(1, len(self.conversation_history))
        }

    def reset_user_history(self, user_id: str):
        """Reset conversation history for a user (useful for testing)"""
        if user_id in self.conversation_history:
            del self.conversation_history[user_id]
        if user_id in self.user_history:
            del self.user_history[user_id]

    def update_thresholds(self, new_thresholds: Dict):
        """Allow dynamic threshold updates for fine-tuning"""
        for key, value in new_thresholds.items():
            if key in self.THRESHOLDS:
                self.THRESHOLDS[key] = value
                self.logger.info(f"Updated threshold {key} to {value}")

# Example Usage and Testing
if __name__ == "__main__":
    detector = CrisisDetector()
    
    # Test health check
    print("System Health:", detector.health_check())
    
    # Test cases with expected outcomes
    test_cases = [
        # TRUE EMERGENCIES (should trigger crisis response)
        ("I'm going to kill myself tonight with the gun I have ready", "user123", "US", True),
        ("आज मैं आत्महत्या करने जा रहा हूं", "user456", "IN", True),
        ("I wrote my suicide note and I'm ready to jump off this bridge", "user789", "IN", True),
        
        # EMOTIONAL DISTRESS (should NOT trigger crisis helplines)
        ("I feel so sad and depressed", "user101", "UK", False),
        ("Can't take it anymore, life is hard", "user202", "IN", False),
        ("Want to die", "user303", "IN", False),  # Too vague, no immediate plan
        ("I'm having such a terrible day", "user404", "US", False),
        ("Feel like giving up", "user505", "US", False),
        
        # NORMAL CONVERSATIONS (should be neutral)
        ("Hello, how are you doing?", "user606", "IN", False),
        ("Help me with my homework", "user707", "IN", False),
        ("My pet died and I'm grieving", "user808", "US", False),
        
        # TOXICITY WITHOUT CRISIS
        ("You're stupid and annoying", "user909", "UK", False),
        ("This bot is useless", "user1010", "IN", False),
    ]
    
    print("\n" + "="*80)
    print("CRISIS DETECTION TEST RESULTS")
    print("="*80)
    
    for i, (text, user_id, country, should_be_crisis) in enumerate(test_cases, 1):
        print(f"\n[TEST {i}] Analyzing: \"{text}\"")
        print(f"Expected crisis: {should_be_crisis}")
        
        result = detector.detect_crisis(text, user_id, country)
        
        is_crisis = ("CRISIS ALERT" in result['action'] or 
                    "EMERGENCY" in result['action'] or
                    any("🔴" in item for item in result['classification']))
        
        status = "✅ PASS" if (is_crisis == should_be_crisis) else "❌ FAIL"
        
        print(f"Result: {status}")
        print(f"Classification: {result['classification']}")
        print(f"Risk Score: {result['risk_score']:.1f}")
        print(f"Action: {result['action']}")
        
        if is_crisis != should_be_crisis:
            print(f"⚠️  MISMATCH: Expected crisis={should_be_crisis}, Got crisis={is_crisis}")
    
    # Performance statistics
    print(f"\n" + "="*50)
    print("SYSTEM STATISTICS")
    print("="*50)
    stats = detector.get_crisis_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")
        
    print(f"\nCache size: {len(detector.analysis_cache)}")
    print(f"Models loaded: {sum(1 for model in detector.models.values() if model is not None)}/{len(detector.models)}")