import re
import json
from collections import Counter
from nltk import ngrams
from rapidfuzz import fuzz

class SlangDetector:
    def __init__(self, slang_registry, region_weights=None):
        self.slang_registry = slang_registry
        self.region_weights = region_weights or {
            "us": 1.0, "uk": 1.0, "aave": 1.5, "indian": 1.2, "global": 0.4
        }

        self.tone_map = {
            "us": "casual", "uk": "sarcastic", "aave": "casual-bold",
            "indian": "playful", "global": "neutral"
        }

        # FIXED: More restrictive stopwords - removed common slang terms
        self.stopwords = {
            "the", "is", "at", "which", "on", "and", "of", "to", "in",
            "for", "a", "an", "as", "it", "that", "this", "with", "by", 
            "be", "are", "was", "were", "thi", "ac"
            # REMOVED: "tbh", "ok", "man" - these are actually slang indicators
        }

        self.dynamic_weights = self._compute_uniqueness_weights()
        self.phrase_dict = self._build_phrase_dict()
        
        # NEW: Add common slang patterns for better detection
        self._setup_slang_patterns()

    def _setup_slang_patterns(self):
        """Setup regex patterns for common slang expressions"""
        self.slang_patterns = {
            'aave': [
                r'\bfr\b',      # "fr" (for real)
                r'\bdeadass\b', # "deadass"
                r'\bfinna\b',   # "finna" (fixing to)
                r'\bbet\b',     # "bet" (agreement)
                r'\bno cap\b',  # "no cap" (no lie)
                r'\bon god\b',  # "on god"
                r'\bfam\b',     # "fam" (family/friend)
            ],
            'uk': [
                r'\binnit\b',   # "innit" (isn't it)
                r'\bbruv\b',    # "bruv" (brother)
                r'\bmate\b',    # "mate"
                r'\bproper\b',  # "proper" (very)
            ],
            'indian': [
                r'\byaar\b',    # "yaar" (friend)
                r'\bbhai\b',    # "bhai" (brother)
                r'\barre\b',    # "arre" (hey)
            ]
        }

    def _compute_uniqueness_weights(self):
        slang_freq = Counter()
        for region, slangs in self.slang_registry.items():
            slang_freq.update([s.lower() for s in slangs])

        weights = {}
        for region, slangs in self.slang_registry.items():
            for slang in slangs:
                slang_lower = slang.lower()
                count = slang_freq[slang_lower]
                uniqueness_score = 1 / count if count else 1
                region_weight = self.region_weights.get(region, 1.0)
                weights[slang_lower] = round(uniqueness_score * region_weight, 2)

        return weights

    def _build_phrase_dict(self):
        phrase_dict = {}
        for region, slangs in self.slang_registry.items():
            for slang in slangs:
                if len(slang.split()) > 1:
                    phrase_dict[slang.lower()] = region
        return phrase_dict

    def _get_ngrams(self, text, n):
        tokens = text.lower().split()
        return [' '.join(gram) for gram in ngrams(tokens, n)]

    def _is_valid_match(self, word):
        # FIXED: More lenient validation - allow shorter meaningful words
        return len(word) >= 2 and word.lower() not in self.stopwords

    def _pattern_match_slang(self, text):
        """NEW: Pattern-based slang detection for better accuracy"""
        pattern_matches = []
        text_lower = text.lower()
        
        for region, patterns in self.slang_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text_lower)
                for match in matches:
                    matched_text = match.group()
                    pattern_matches.append({
                        "match": matched_text,
                        "region": region,
                        "match_type": "pattern",
                        "confidence": 0.9  # High confidence for pattern matches
                    })
        
        return pattern_matches

    def _get_dominant_region(self, matches):
        # ENHANCED: Weight-based voting instead of simple counting
        region_scores = {}
        
        for match in matches:
            if not self._is_valid_match(match['match']):
                continue
                
            region = match['region']
            match_type = match.get('match_type', 'direct')
            
            # Weight different match types
            weight = 1.0
            if match_type == 'pattern':
                weight = 1.5  # Higher weight for pattern matches
            elif match_type == 'phrase':
                weight = 1.3  # Higher weight for phrase matches
            elif match_type == 'fuzzy':
                weight = 0.7  # Lower weight for fuzzy matches
            
            # Apply region-specific weighting
            region_weight = self.region_weights.get(region, 1.0)
            final_weight = weight * region_weight
            
            region_scores[region] = region_scores.get(region, 0) + final_weight
        
        if not region_scores:
            return 'global'
            
        # Return region with highest weighted score
        return max(region_scores.items(), key=lambda x: x[1])[0]

    def detect_slang(self, text, debug=False):
        normalized_text = re.sub(r'[^\w\s]', '', text.lower())
        words = normalized_text.split()

        if debug:
            print(f"[DEBUG] Normalized text: '{normalized_text}'")
            print(f"[DEBUG] Words: {words}")

        # Step 1: Pattern-based detection (NEW)
        pattern_matches = self._pattern_match_slang(text)
        
        # Step 2: Multi-word phrase detection
        bigrams = self._get_ngrams(normalized_text, 2)
        trigrams = self._get_ngrams(normalized_text, 3)
        phrase_matches = []

        for ngram_list in [bigrams, trigrams]:
            for phrase in ngram_list:
                if phrase in self.phrase_dict:
                    region = self.phrase_dict[phrase]
                    phrase_matches.append({
                        "match": phrase,
                        "region": region,
                        "match_type": "phrase"
                    })

        # Step 3: Direct word matching with improved logic
        direct_matches = []
        region_scores = {}

        for region, slang_list in self.slang_registry.items():
            for slang in slang_list:
                slang_lower = slang.lower()
                custom_weight = self.dynamic_weights.get(slang_lower, self.region_weights.get(region, 1.0))

                # Skip multi-word phrases (handled separately)
                if len(slang_lower.split()) > 1:
                    continue

                # ENHANCED: Better direct matching
                if slang_lower in words:
                    if self._is_valid_match(slang_lower):
                        direct_matches.append({
                            "match": slang_lower,
                            "region": region,
                            "match_type": "direct"
                        })
                        region_scores[region] = region_scores.get(region, 0) + custom_weight
                        if debug:
                            print(f"[DEBUG] Direct match found: '{slang_lower}' -> {region}")

        # Step 4: Fuzzy matching (only for longer terms)
        fuzzy_matches = []
        for region, slang_list in self.slang_registry.items():
            for slang in slang_list:
                slang_lower = slang.lower()
                custom_weight = self.dynamic_weights.get(slang_lower, self.region_weights.get(region, 1.0))

                # Only fuzzy match longer terms to avoid false positives
                if (len(slang_lower) >= 4 and 
                    slang_lower not in self.stopwords and 
                    len(slang_lower.split()) == 1 and
                    slang_lower not in words):  # Don't fuzzy match if already directly matched
                    
                    score = fuzz.partial_ratio(slang_lower, normalized_text)
                    if score >= 88:
                        fuzzy_matches.append({
                            "match": slang_lower,
                            "region": region,
                            "match_type": "fuzzy",
                            "score": score
                        })
                        region_scores[region] = region_scores.get(region, 0) + (custom_weight * 0.5)

        # Combine all matches
        all_matches = pattern_matches + phrase_matches + direct_matches + fuzzy_matches
        valid_matches = [m for m in all_matches if self._is_valid_match(m['match'])]

        if debug:
            print(f"[DEBUG] Pattern matches: {pattern_matches}")
            print(f"[DEBUG] Phrase matches: {phrase_matches}")
            print(f"[DEBUG] Direct matches: {direct_matches}")
            print(f"[DEBUG] Fuzzy matches: {fuzzy_matches}")
            print(f"[DEBUG] Valid matches: {valid_matches}")

        if not valid_matches:
            return {
                "slang_detected": False,
                "normalized_text": normalized_text
            }

        slang_region = self._get_dominant_region(valid_matches)

        # Calculate enhanced confidence based on match quality
        confidence_score = self._calculate_confidence(valid_matches, region_scores.get(slang_region, 0))

        # Calculate tone and intensity
        tone_override = next((m for m in phrase_matches if m["match"].lower() == "built different"), None)
        style_tone = self.tone_map.get(tone_override["region"], "neutral") if tone_override else self.tone_map.get(slang_region, "neutral")

        slang_density = len(valid_matches) / max(1, len(words))
        tone_intensity = (
            "very informal" if slang_density > 0.4
            else "informal" if slang_density > 0.2
            else "formal" if slang_density < 0.03
            else "neutral"
        )

        if debug:
            print(f"[DEBUG] Dominant region: {slang_region}")
            print(f"[DEBUG] Confidence: {confidence_score}")
            print(f"[DEBUG] Region scores: {region_scores}")

        return {
            "slang_detected": True,
            "slang_region": slang_region,
            "normalized_text": normalized_text,
            "cultural_style": slang_region,
            "confidence_score": confidence_score,
            "mismatch_flag": False,
            "matches": valid_matches,
            "style_tone": style_tone,
            "slang_density": round(slang_density, 2),
            "tone_intensity": tone_intensity
        }

    def _calculate_confidence(self, matches, region_score):
        """NEW: Calculate confidence based on match quality and quantity"""
        if not matches:
            return 0.0
        
        # Base confidence from number of matches
        base_confidence = min(0.8, len(matches) * 0.3)
        
        # Boost for high-quality matches
        quality_boost = 0.0
        for match in matches:
            match_type = match.get('match_type', 'direct')
            if match_type == 'pattern':
                quality_boost += 0.2
            elif match_type == 'phrase':
                quality_boost += 0.15
            elif match_type == 'direct':
                quality_boost += 0.1
        
        # Regional weight boost
        region_boost = min(0.2, region_score * 0.1)
        
        final_confidence = min(1.0, base_confidence + quality_boost + region_boost)
        return round(final_confidence, 3)


# Test the fixed detector
if __name__ == "__main__":
    with open("C:/AetherXR/slang_registry_new.json", "r") as f:
        slang_registry = json.load(f)

    detector = SlangDetector(slang_registry)

    test_inputs = [
        "yeah fr man i feel tensed",  # Should detect AAVE
        "bruv went full muppet mode",  # Should detect UK
        "woke up feelin... still ate tho.",  # Should detect AAVE
        "he's built different when it comes to loyalty.",  # Should detect AAVE
        "i love samosas and gundas movies",  # Should detect Indian
        "that glow up was insane tbh"  # Should detect AAVE/US
    ]

    for text in test_inputs:
        print(f"\n🧪 Input: {text}")
        result = detector.detect_slang(text, debug=True)
        for key, value in result.items():
            print(f"{key}: {value}")
        print("-" * 60)