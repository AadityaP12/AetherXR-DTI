from typing import Dict
import torch
from transformers import pipeline, AutoTokenizer
import logging
import re
import json
import random
from functools import lru_cache

# Load slang registry from JSON
with open("C:/AetherXR/slang_registry_new.json", "r", encoding="utf-8-sig") as f:
    slang_registry = json.load(f)

# Initialize tokenizer
tokenizer = AutoTokenizer.from_pretrained("C:/AetherXR/models/googlegemma-2-2b-it")

# Setup logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

class ResponseGenerator:
    def __init__(self):
        self._load_models()
        self._setup_templates()
        self._setup_dynamic_slang()

    def _load_models(self):
        try:
            self.generator = pipeline(
                "text-generation",
                model="C:/AetherXR/models/googlegemma-2-2b-it",
                device=0 if torch.cuda.is_available() else -1,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
            )
        except Exception as e:
            logger.error(f"Failed to load generator: {e}")
            self.generator = None

    def _setup_templates(self):
        # Updated templates to be more culturally aware
        self.style_templates = {
            'aave': "Speak authentically and supportively. Keep it real but caring, fam.",
            'global': "Be neutral, warm, and adaptive to the user's needs.",
            'us': "Be direct, clear, and supportive with casual warmth, dude.",
            'uk': "Be polite, understanding, and gently supportive, mate.",
            'indian': "Be warm, respectful, and culturally sensitive, yaar."
        }

    def _setup_dynamic_slang(self):
        """Dynamically categorize slang by appropriateness and context"""
        # Words to completely exclude from mental health conversations
        offensive_words = {
            'nigga', 'nigger', 'sket', 'slag', 'tosser', 'muppet', 'wasteman',
            'lavde', 'oombuniya', 'ponomanu', 'sambaarikuraan', 'thupirupanga','punda','randi','bosdi','madarchod','behenchod'
        }
        
        # Categorize slang by emotional context and appropriateness
        self.contextual_slang = {}
        
        for region, words in slang_registry.items():
            self.contextual_slang[region] = {
                'supportive': [],      # For supportive responses
                'casual': [],          # For casual conversations  
                'empathetic': [],      # For emotional support
                'connectors': [],      # Sentence connectors/fillers
                'affirmatives': []     # Agreement/understanding words
            }
            
            # Categorize each word based on its nature
            for word in words:
                word_lower = word.lower()
                if word_lower in offensive_words or len(word) <= 2:
                    continue
                    
                # Categorize based on word patterns and meaning
                if region == 'indian':
                    if word_lower in ['yaar', 'bhai', 'dude', 'buddy']:
                        self.contextual_slang[region]['supportive'].append(word)
                    elif word_lower in ['haan', 'achha', 'theek hai', 'sahi']:
                        self.contextual_slang[region]['affirmatives'].append(word)
                    elif word_lower in ['bas', 'arey', 'arre', 'oye']:
                        self.contextual_slang[region]['connectors'].append(word)
                    elif word_lower in ['tension mat le', 'chill kar', 'relax kar']:
                        self.contextual_slang[region]['empathetic'].append(word)
                    else:
                        self.contextual_slang[region]['casual'].append(word)
                        
                elif region == 'uk':
                    if word_lower in ['mate', 'bruv', 'pal']:
                        self.contextual_slang[region]['supportive'].append(word)
                    elif word_lower in ['brilliant', 'lovely', 'proper']:
                        self.contextual_slang[region]['affirmatives'].append(word)
                    elif word_lower in ['innit', 'yeah', 'right']:
                        self.contextual_slang[region]['connectors'].append(word)
                    else:
                        self.contextual_slang[region]['casual'].append(word)
                        
                elif region == 'aave':
                    if word_lower in ['fam', 'bro', 'sis']:
                        self.contextual_slang[region]['supportive'].append(word)
                    elif word_lower in ['fr', 'facts', 'real talk']:
                        self.contextual_slang[region]['affirmatives'].append(word)
                    elif word_lower in ['tho', 'like', 'yo']:
                        self.contextual_slang[region]['connectors'].append(word)
                    else:
                        self.contextual_slang[region]['casual'].append(word)
                        
                elif region == 'us':
                    if word_lower in ['dude', 'buddy', 'man']:
                        self.contextual_slang[region]['supportive'].append(word)
                    elif word_lower in ['totally', 'absolutely', 'for sure']:
                        self.contextual_slang[region]['affirmatives'].append(word)
                    elif word_lower in ['like', 'you know', 'basically']:
                        self.contextual_slang[region]['connectors'].append(word)
                    else:
                        self.contextual_slang[region]['casual'].append(word)

    @lru_cache(maxsize=500)
    def _get_cultural_patterns(self, style: str) -> dict:
        """Get enhanced cultural adaptation patterns"""
        style_key = style.lower()
        
        if style_key not in self.contextual_slang:
            return {'replacements': [], 'contextual_words': {}, 'sentence_starters': []}
        
        # Enhanced replacements that feel more natural
        enhanced_replacements = {
            'indian': [
                ('\\byou know\\b', 'you know yaar'),
                ('\\bI understand\\b', 'I get it yaar'),
                ('\\byes\\b', 'haan'),
                ('\\bokay\\b', 'achha'),
                ('\\bthat sounds tough\\b', 'that sounds tough yaar'),
                ('\\bI hear you\\b', 'I hear you bhai')
            ],
            'uk': [
                ('\\bawesome\\b', 'brilliant'),
                ('\\bfriend\\b', 'mate'),
                ('\\bthat sounds hard\\b', 'that sounds proper hard'),
                ('\\bI understand\\b', 'I get you mate'),
                ('\\bgreat\\b', 'brilliant')
            ],
            'aave': [
                ('\\bI understand\\b', 'I feel you'),
                ('\\bthat\'s true\\b', 'that\'s facts'),
                ('\\breally\\b', 'fr'),
                ('\\bthough\\b', 'tho'),
                ('\\bI hear you\\b', 'I hear you fam')
            ],
            'us': [
                ('\\bI understand\\b', 'I get it dude'),
                ('\\bthat sounds tough\\b', 'that sounds really tough man'),
                ('\\bawesome\\b', 'totally awesome'),
                ('\\bI hear you\\b', 'I hear you buddy')
            ]
        }.get(style_key, [])

        # Sentence starters for more natural integration
        sentence_starters = {
            'indian': ['Arey yaar,', 'Bhai,', 'Listen yaar,'],
            'uk': ['Right mate,', 'Look bruv,', 'Listen mate,'],
            'aave': ['Real talk,', 'Yo fam,', 'Listen,'],
            'us': ['Dude,', 'Man,', 'Listen buddy,']
        }.get(style_key, [])

        return {
            'replacements': enhanced_replacements,
            'contextual_words': self.contextual_slang[style_key],
            'sentence_starters': sentence_starters
        }

    def _should_use_cultural_adaptation(self, message: str, cultural_context: Dict, crisis_context: Dict) -> bool:
        """FIXED: More inclusive decision making for cultural adaptation"""
        
        # NEVER adapt if user is in crisis
        if crisis_context.get('risk_score', 0) > 3.0 or crisis_context.get('is_emergency', False):
            return False
        
        # Don't adapt if user seems confused or asking for clarification
        clarification_words = ['what', 'mean', 'understand', 'confused', 'explain', 'huh', '?']
        if any(word in message.lower() for word in clarification_words):
            return False
        
        # Get cultural info
        user_style = cultural_context.get('cultural_style', 'global')
        confidence = cultural_context.get('confidence_score', 0)
        slang_detected = cultural_context.get('slang_detected', False)
        
        # FIXED: Much more inclusive conditions
        # Use cultural adaptation if:
        # 1. Slang was detected, OR
        # 2. Cultural style is identified with any reasonable confidence (lowered from 0.7 to 0.3), OR  
        # 3. User has used cultural markers in recent conversation
        
        if slang_detected and user_style != 'global':
            print(f"🎯 Cultural adaptation ENABLED: Slang detected for {user_style}")
            return True
            
        if user_style != 'global' and user_style != 'unknown' and confidence >= 0.3:  # LOWERED threshold
            print(f"🎯 Cultural adaptation ENABLED: Style {user_style} with confidence {confidence}")
            return True
            
        return False

    def _get_contextual_slang_word(self, context_type: str, style: str) -> str:
        """Get appropriate slang word for the context"""
        if style not in self.contextual_slang:
            return ""
            
        words = self.contextual_slang[style].get(context_type, [])
        return random.choice(words) if words else ""

    def _stylize_response(self, response: str, cultural_context: Dict, crisis_context: Dict, original_message: str) -> str:
        """ENHANCED: Much more dynamic cultural adaptation"""
        
        # Check if we should attempt cultural adaptation
        if not self._should_use_cultural_adaptation(original_message, cultural_context, crisis_context):
            print("❌ Cultural adaptation SKIPPED")
            return response
        
        style = cultural_context.get('cultural_style', 'global').lower()
        if style == 'global' or style == 'unknown':
            return response
        
        print(f"🔄 Applying cultural adaptation for style: {style}")
        
        rules = self._get_cultural_patterns(style)
        styled_text = response
        
        # Step 1: Apply enhanced word replacements
        for pattern, repl in rules['replacements']:
            if re.search(pattern, styled_text, flags=re.IGNORECASE):
                styled_text = re.sub(pattern, repl, styled_text, flags=re.IGNORECASE)
                print(f"✅ Applied replacement: {pattern} → {repl}")
        
        # Step 2: Add contextual sentence starter (30% chance for supportive responses)
        if (random.random() < 0.4 and 
            rules['sentence_starters'] and
            not styled_text.lower().startswith(('hi', 'hello', 'hey', 'i\'m sorry')) and
            any(supportive in response.lower() for supportive in ['understand', 'hear you', 'support', 'help'])):
            
            starter = random.choice(rules['sentence_starters'])
            styled_text = f"{starter} {styled_text.lower()[0].upper() + styled_text[1:]}"
            print(f"✅ Added sentence starter: {starter}")
        
        # Step 3: Add supportive connector words in appropriate places
        if random.random() < 0.6:  # 60% chance
            supportive_word = self._get_contextual_slang_word('supportive', style)
            if supportive_word:
                # Add at end of supportive sentences
                if any(word in styled_text.lower() for word in ['understand', 'here for you', 'support', 'help']):
                    if not styled_text.endswith('.'):
                        styled_text += f" {supportive_word}."
                    else:
                        styled_text = styled_text[:-1] + f" {supportive_word}."
                    print(f"✅ Added supportive word: {supportive_word}")
        
        # Step 4: Add affirmative words for understanding (40% chance)
        if random.random() < 0.4:
            affirmative = self._get_contextual_slang_word('affirmatives', style)
            if affirmative and 'understand' in styled_text.lower():
                styled_text = styled_text.replace('understand', f'understand - {affirmative}', 1)
                print(f"✅ Added affirmative: {affirmative}")
        
        # Step 5: Add casual connectors for flow (25% chance)
        if random.random() < 0.25:
            connector = self._get_contextual_slang_word('connectors', style)
            if connector and len(styled_text.split('.')) > 1:
                sentences = styled_text.split('.')
                if len(sentences) >= 2 and sentences[1].strip():
                    sentences[1] = f" {connector.capitalize()}, {sentences[1].strip()}"
                    styled_text = '.'.join(sentences)
                    print(f"✅ Added connector: {connector}")

        return self._normalize_punctuation(styled_text)

    def _normalize_punctuation(self, text: str) -> str:
        """Clean up punctuation without breaking the text"""
        # Fix spacing around punctuation
        text = re.sub(r'([,.!?])(\S)', r'\1 \2', text)
        text = re.sub(r'\s+([,.!?])', r'\1', text)
        # Remove multiple spaces
        text = re.sub(r'\s+', ' ', text)
        # Fix double periods
        text = re.sub(r'\.+', '.', text)
        return text.strip()

    def _detect_repeated_themes(self, messages: list) -> set:
        theme_keywords = {
            'relationship': [
                'girl', 'boyfriend', 'girlfriend', 'partner', 'relationship',
                'bf', 'gf', 'bae', 'lover', 'crush', 'love panra', 'kadhal', 'kaadhal', 'love aa iruku'
            ],
            'family_conflict': [  # NEW: Added family conflict detection
                'parents', 'family', 'fight', 'argument', 'mom', 'dad', 'amma', 'appa',
                'ghar mein', 'family fight', 'parents fight', 'family problem'
            ],
            'sadness': [
                'sad', 'depressed', 'unhappy', 'miserable','sogam','mudiyala','mudila','ennala mudiyala',
                'dukhi', 'rona aa raha', 'heart break', 'broken', 'azhudhu', 'azhuraen', 'azhuraanga'
            ],
            'anxiety': [
                'anxious', 'nervous', 'worried', 'stressed',
                'ghabra raha', 'dar lag raha', 'tension', 'bayam', 'stress aa iruku', 'gabra gaya', 'mind disturbed','bayama','bayama iruku'
            ],
            'anger': [
                'angry', 'mad', 'furious', 'rage',
                'gussa', 'kaduppu', 'kovam', 'irritated', 'fire aa iruken', 'gaandu', 'verupu','verupaa','verupa','kadupu','kadupa'
            ]
        }

        mentioned_themes = set()
        for msg in messages:
            if isinstance(msg, dict):
                text = msg.get('text', '').lower()
            else:
                text = str(msg).lower()
            for theme, keywords in theme_keywords.items():
                if any(keyword in text for keyword in keywords):
                    mentioned_themes.add(theme)
        return mentioned_themes

    def _should_use_contextual_response(self, mood: str, score: int, repeated_themes: set, message: str) -> bool:
        """Determine if we should use a contextual response instead of generating new text"""
        if score and score <= 2:  # Low mood scores
            if 'relationship' in repeated_themes and 'trust_issues' in repeated_themes:
                return True
            if 'rejection' in repeated_themes and len(repeated_themes) >= 2:
                return True
        
        message_lower = message.lower().strip()
        generic_responses = ['hi', 'hello', 'hey', 'sup', 'whats up', 'nothing', 'idk', 'ok', 'yeah', 'no']
        if any(msg in message_lower for msg in generic_responses) and len(message.split()) <= 3:
            return False
            
        return False

    def _get_contextual_response(self, mood: str, score: int, repeated_themes: set) -> str:
        """Generate contextual responses for specific scenarios"""
        if score <= 2:
            if 'family_conflict' in repeated_themes:  # NEW: Handle family conflicts
                return "Family fights can be really tough and emotionally draining. It's hard when the people closest to you are the source of stress."
            elif 'relationship' in repeated_themes or 'trust_issues' in repeated_themes:
                return "I remember you mentioned some struggles with getting close to people. It's okay to feel this way — would you like to unpack that more?"
            elif 'rejection' in repeated_themes:
                return "You've gone through some difficult experiences. I'm here for you — want to talk more about how that's been affecting you?"
            else:
                return "I notice you've been feeling down recently. Would you like to talk about what's been bothering you?"
        elif score == 3:
            return "How are you feeling about this situation?"
        else:
            return "It's great to hear you're feeling positive! Tell me more about what's going well."

    def _postprocess(self, text: str, prompt: str) -> str:
        """Clean generated text more aggressively"""
        if prompt in text:
            text = text.replace(prompt, "")
            
        # Remove everything after the first complete response
        sentences = text.split('.')
        if len(sentences) > 2:
            text = '. '.join(sentences[:2]) + '.'
            
        junk_phrases = [
            "<|im_end|>", "**Response:**", "###", "Response:",
            "User said:", "User:", "AI:", "Assistant:",
            "**aetherxr:**", "**AetherXR:**", "Aetherxr:", "AetherXR:", 
            "**aetherxr**", "**AetherXR**", "**", "Note:", "Example:",
            "Additional context:", "[answer]", "option", "possible"
        ]
        
        for junk in junk_phrases:
            text = text.replace(junk, "")
            
        # Get first meaningful sentence
        text_lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
        if text_lines:
            # Take first line that's not empty and seems like a response
            for line in text_lines[:3]:
                if len(line) > 10 and not line.startswith("**"):
                    return line
        
        return text.strip()[:200]  # Limit length

    def _emergency_response(self, culture: Dict) -> str:
        """Emergency responses - NO cultural adaptation for safety"""
        return ("I'm really concerned about you right now. Please reach out for immediate help:\n"
                "• Crisis Text Line: Text HOME to 741741\n"
                "• National Suicide Prevention: 988\n"
                "You don't have to go through this alone.")

    def _fallback_response(self, culture: Dict, message: str) -> str:
        """Simple, clear fallback responses"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['what', 'mean', 'understand', 'confused']):
            return "I'm sorry, let me clarify. What specifically would you like me to explain?"
        elif any(word in message_lower for word in ['how', 'feeling', 'are you']):
            return "I'm here to support you. How are you feeling right now?"
        else:
            return "I understand. Could you tell me more about what's on your mind?"

    def _build_prompt(self, message: str, culture: Dict, crisis: Dict, history: Dict) -> str:
        """Enhanced prompt building with cultural awareness"""
        style = culture.get('cultural_style', 'neutral')
        template = self.style_templates.get(style, self.style_templates['global'])
        
        # Enhanced recent context
        recent_context = ""
        if history.get('last_3_messages'):
            last_msg = history['last_3_messages'][-1]
            if isinstance(last_msg, dict):
                recent_context = f"Previous context: {last_msg.get('text', '')[:100]}"
            else:
                recent_context = f"Previous context: {str(last_msg)[:100]}"

        # Enhanced prompt with cultural awareness
        prompt = (
            f"You are AetherXR, a supportive mental health assistant.\n"
            f"User's cultural style: {style} ({template})\n"
            f"{recent_context}\n"
            f'User message: "{message}"\n\n'
            f"Respond with genuine empathy and understanding. Be natural, supportive, and culturally aware. "
            f"Focus on emotional support and avoid repeating the user's exact words.\n"
            f"Keep response under 150 words and make it conversational.\n"
            f"Response:"
        )
        return prompt

    async def generate(self, message: str, cultural_context: Dict, crisis_context: Dict, user_context: Dict) -> str:
        """Main generation method with enhanced cultural adaptation"""
          # Handle emergency situations first
        if crisis_context.get('is_emergency') or 'suicidal' in crisis_context.get('categories', []):
            return self._emergency_response(cultural_context)
        
    # Handle specific categories
        categories = crisis_context.get('categories', [])
        risk_score = crisis_context.get('risk_score', 0)
    
    # Category-specific responses
        if 'nsfw' in categories:
            return "I notice your message contains content that might not be appropriate. Let's keep our conversation respectful and focused on mental health support."
    
        if 'toxic' in categories and risk_score > 3.0:
            return "I want to maintain a supportive environment. Could we reframe this conversation in a more constructive way?"
    
        if 'violent' in categories:
            return "I'm concerned about the mention of violence. If you're feeling unsafe or having thoughts of harming others, please reach out to appropriate support services."
        
        print(f"🔍 Cultural Context: {cultural_context}")  # Debug info
        
        # Handle emergency situations first
        if crisis_context.get('is_emergency') or crisis_context.get('risk_score', 0) >= 4.0:
            return self._emergency_response(cultural_context)

        # Get context information
        recent_messages = user_context.get("last_3_messages", [])
        mood = user_context.get("recent_mood")
        score = user_context.get("mood_score")
        repeated_themes = self._detect_repeated_themes(recent_messages + [message])

        # Check if we should use a contextual response
        if self._should_use_contextual_response(mood, score, repeated_themes, message):
            base_response = self._get_contextual_response(mood, score, repeated_themes)
        else:
            # Generate AI response
            try:
                if self.generator:
                    prompt = self._build_prompt(message, cultural_context, crisis_context, {
                        **user_context,
                        "repeated_themes": repeated_themes
                    })
                    
                    # Generation settings optimized for cultural responses
                    response = self.generator(
                        prompt,
                        max_new_tokens=120,  # Slightly increased for cultural adaptation
                        temperature=0.85,     # Increased for more natural variation
                        do_sample=True,
                        top_p=0.9,
                        repetition_penalty=1.2,
                        eos_token_id=tokenizer.eos_token_id,
                        pad_token_id=tokenizer.eos_token_id
                    )[0]['generated_text']

                    base_response = self._postprocess(response, prompt)
                else:
                    base_response = self._fallback_response(cultural_context, message)
                    
            except Exception as e:
                logger.error(f"Generation failed: {e}")
                base_response = self._fallback_response(cultural_context, message)

        # Apply enhanced cultural adaptation
        final_response = self._stylize_response(
            base_response, 
            cultural_context, 
            crisis_context, 
            message
        )

        print(f"📝 Final Response: {final_response}")  # Debug info

        # Add crisis resources if needed
        risk_score = crisis_context.get('risk_score', 0)
        if risk_score >= 3.0:
            resource_suggestion = "\n\n💙 I'm here to support you. You can also check out our Resources section (click the Resources button above) for additional help and support options."
            return final_response + resource_suggestion
        elif risk_score >= 2.0:
            resource_note = "\n\nI'm here to support you. Would you like me to share some helpful resources, or you can check our Resources section above?"
            return final_response + resource_note

        return final_response