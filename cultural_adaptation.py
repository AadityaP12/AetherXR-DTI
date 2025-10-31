import re
import json
from sentence_transformers import SentenceTransformer, util
import torch
import pandas as pd
from slang_detection import SlangDetector  # ✅ Your advanced slang detection module
from functools import lru_cache

# ✅ Load fine-tuned cultural similarity model
culture_model_path = "C:/AetherXR/culture_similarity_model"
culture_model = SentenceTransformer(culture_model_path)
print("✅ Fine-tuned Cultural Similarity Model loaded.")

# ✅ Load reference styles from JSON
with open("C:/AetherXR/reference_styles_cleaned.json", "r", encoding="utf-8") as f:
    reference_styles = json.load(f)
print("✅ Loaded regional slang reference styles.")

'''# ✅ Load emoji map
with open("C:/AetherXR/emoji_map.json", "r", encoding="utf-8") as f:
    emoji_map = json.load(f)'''

with open("C:/AetherXR/slang_registry_new.json", "r", encoding="utf-8-sig") as f:
    slang_registry = json.load(f)

# ✅ Initialize SlangDetector (custom module)
slang_detector = SlangDetector(
    slang_registry=slang_registry,
    
)


# --- ✨ Normalize Emojis ---

def normalize_emojis(text):
    return text  # placeholder for future emoji handling


# --- ✨ Cultural Style Inference ---
def infer_cultural_style(text, threshold=0.45):
    input_embedding = culture_model.encode(text, convert_to_tensor=True)
    region_scores = []

    for region, examples in reference_styles.items():
        if not examples:
            continue
        example_embeddings = culture_model.encode(examples, convert_to_tensor=True)
        similarities = util.pytorch_cos_sim(input_embedding, example_embeddings)[0]
        max_score = torch.max(similarities).item()
        region_scores.append((region, max_score))

    # Sort scores descending
    sorted_scores = sorted(region_scores, key=lambda x: x[1], reverse=True)
    top_region, top_score = sorted_scores[0] if sorted_scores else ("none", 0.0)

    if top_score < 0.3:
        return "ambiguous", top_score
    elif top_score < threshold and len(sorted_scores) > 1:
        return sorted_scores[1][0], top_score
    else:
        return top_region, top_score
    
# ✅ Cached wrapper (safe to cache strings, not tensors)
@lru_cache(maxsize=500)
def cached_infer_cultural_style(text):
    return infer_cultural_style(text)
    
def calculate_confidence(slang_density, match_count):
    if slang_density >= 0.2 or match_count >= 3:
        return 1.0
    elif slang_density >= 0.1 or match_count == 2:
        return 0.75
    elif slang_density > 0.05 or match_count == 1:
        return 0.5
    return 0.0



# --- 🔍 Main Context Analyzer ---
def analyze_user_context(text):
    # Step 1: Slang Detection (hybrid system)
    slang_profile = slang_detector.detect_slang(text)

    # Check if slang is detected
    if not slang_profile["slang_detected"]:
        slang_profile["slang_region"] = "none"
        slang_profile["style_tone"] = "neutral"
        slang_profile["cultural_style"] = "neutral"
        slang_profile["confidence_score"] = 0.0
        slang_profile["mismatch_flag"] = False
        slang_profile["slang_density"] = 0.0
        #slang_profile["tone_intensity"] = "neutral"
        slang_profile["matches"] = []  # Add empty list for "matches"
    else:
        # ✅ Add this block to calculate confidence dynamically
        slang_density = slang_profile.get("slang_density", 0)
        valid_matches = slang_profile.get("matches", [])
        slang_profile["confidence_score"] = calculate_confidence(slang_density, len(valid_matches))
    
    # Extract other context details (if applicable)
    slang_region = slang_profile["slang_region"]
    style_tone = slang_profile["style_tone"]
    cultural_style = slang_profile["cultural_style"]
    confidence_score = slang_profile["confidence_score"]
    #tone_intensity = slang_profile["tone_intensity"]
    
    print(f"Slang Region: {slang_region}")
    print(f"Style Tone: {style_tone}")
    print(f"Cultural Style: {cultural_style}")
    print(f"Confidence Score: {confidence_score}")
    #print(f"Tone Intensity: {tone_intensity}")
    print(f"Slang Density: {slang_profile['slang_density']}")
    print(f"Matches: {slang_profile['matches']}")

    # Step 2: Normalize emojis
    normalized_text = text.lower()

    # Step 3: Infer cultural style
    if slang_region == "none":
        inferred_style, confidence_score = cached_infer_cultural_style(normalized_text)
        cultural_style = inferred_style
    else:
        confidence_score = slang_profile["confidence_score"]
        cultural_style = slang_region

    


    # Step 4: Final style decision logic
    slang_region = slang_profile["slang_region"]
    if slang_region != "none":
        final_style = slang_region
    elif cultural_style != "none":
        final_style = cultural_style
    else:
        final_style = "unknown"

    mismatch_flag = (
        slang_region != cultural_style and
        slang_region != "none" and
        cultural_style != "none" and
        (confidence_score < 0.85 or slang_profile["confidence_score"] < 0.85)
    )
    if mismatch_flag:
        print("⚠️ Cultural Mismatch Detected!")
    elif cultural_style == "ambiguous":
        print("❓ Could not determine cultural style confidently.")
    else:
        print("✅ Cultural match seems reliable.")



    return {
        "slang_detected": slang_profile["slang_detected"],
        "slang_region": slang_region,
        "normalized_text": normalized_text,
        "cultural_style": final_style,
        "confidence_score": round(confidence_score, 3),
        "mismatch_flag": mismatch_flag,
        "tone": slang_profile.get("tone", "neutral"),
        #"tone_intensity": slang_profile.get("tone_intensity", "neutral"),
        "slang_density": slang_profile.get("slang_density", 0),
        "matches": slang_profile.get("matches", [])
    }


'''# --- 🧪 Quick Test Mode ---
if __name__ == "__main__":
    while True:
        print("\n--- Cultural Context Analyzer ---")
        print("Type 'exit' to quit.")
        user_input = input("👤 You: ")
        if user_input.lower() == "exit":
            break
        profile = analyze_user_context(user_input)
        print("\n🧠 Cultural Context:")
        for k, v in profile.items():
            print(f"{k}: {v}")'''
