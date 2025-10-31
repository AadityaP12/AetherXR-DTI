from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import Path
import logging
import time
import torch
import asyncio
import json
import os
from contextlib import contextmanager
import traceback

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler("aetherxr_api.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# SQLite Database Configuration
DB_PATH = "aetherxr.db"

# Database connection context manager
@contextmanager
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # This allows dict-like access to rows
    try:
        yield conn
    finally:
        conn.close()

# Initialize SQLite Database
def init_sqlite():
    """Initialize SQLite database with required tables"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Add user_settings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT UNIQUE NOT NULL,
                    theme TEXT DEFAULT 'light',
                    font_size TEXT DEFAULT 'medium',
                    notifications BOOLEAN DEFAULT TRUE,
                    message_analysis BOOLEAN DEFAULT TRUE,
                    auto_save BOOLEAN DEFAULT FALSE,
                    show_mood_tracker BOOLEAN DEFAULT TRUE,
                    language TEXT DEFAULT 'english',
                    data_retention TEXT DEFAULT '30days',
                    color_accent TEXT DEFAULT '#6a11cb',
                    voice_responses BOOLEAN DEFAULT FALSE,
                    chat_speed TEXT DEFAULT 'normal',
                    accessibility_mode BOOLEAN DEFAULT FALSE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create index for user settings
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_settings_user ON user_settings(user_id)')
            
            conn.commit()
            logger.info("✅ SQLite database initialized successfully")
            
            # Create mood_logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mood_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    mood TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    note TEXT DEFAULT '',
                    timestamp TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create chat_logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS chat_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    user_message TEXT NOT NULL,
                    bot_response TEXT NOT NULL,
                    cultural_analysis TEXT,
                    crisis_analysis TEXT,
                    emotion_analysis TEXT,
                    risk_score REAL DEFAULT 0,
                    is_emergency BOOLEAN DEFAULT FALSE,
                    timestamp TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create user_patterns table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT UNIQUE NOT NULL,
                    last_updated TEXT NOT NULL,
                    period_days INTEGER DEFAULT 30,
                    total_interactions INTEGER DEFAULT 0,
                    total_mood_entries INTEGER DEFAULT 0,
                    avg_risk_score REAL DEFAULT 0,
                    emergency_count INTEGER DEFAULT 0,
                    avg_mood_score REAL DEFAULT 0,
                    mood_trend TEXT DEFAULT 'stable',
                    dominant_emotions TEXT,
                    cultural_preferences TEXT DEFAULT 'neutral',
                    interaction_frequency REAL DEFAULT 0,
                    concerning_patterns TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_mood_user_timestamp ON mood_logs(user_id, timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_user_timestamp ON chat_logs(user_id, timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_patterns_user ON user_patterns(user_id)')
            
            conn.commit()
            logger.info("✅ SQLite database initialized successfully")
            
            # Test the database
            cursor.execute("SELECT COUNT(*) as count FROM sqlite_master WHERE type='table'")
            table_count = cursor.fetchone()['count']
            logger.info(f"📊 Database has {table_count} tables")
            
            return True
            
    except Exception as e:
        logger.error(f"❌ SQLite initialization failed: {e}")
        return False

# Initialize SQLite
sqlite_connected = init_sqlite()

# External Modules (keeping your existing fallback implementations)
try:
    from cultural_adaptation import analyze_user_context as cultural_analyzer
except ImportError:
    logger.warning("Cultural adaptation module not found, using fallback")
    def cultural_analyzer(text):
        return {"cultural_style": "neutral", "adaptation_level": "standard"}

try:
    from crisis_detection import CrisisDetector
except ImportError:
    logger.warning("Crisis detection module not found, using fallback")
    class CrisisDetector:
        def detect_crisis(self, text, user_id, cultural_style):
            keywords = ["suicide", "kill myself", "end it all", "want to die"]
            is_crisis = any(keyword in text.lower() for keyword in keywords)
            return {
                "is_emergency": is_crisis,
                "risk_score": 8.0 if is_crisis else 2.0,
                "contact_info": "National Suicide Prevention Lifeline: 988" if is_crisis else "",
                "action": "immediate_intervention" if is_crisis else "monitor"
            }

try:
    from response_strategies import ResponseGenerator
except ImportError:
    logger.warning("Response generator module not found, using fallback")
    class ResponseGenerator:
        async def generate(self, text, cultural, crisis, context):
            if crisis.get("is_emergency"):
                return "I'm really concerned about you. Please reach out to a mental health professional or crisis helpline immediately. You're not alone in this."
            
            # Simple empathetic responses
            responses = {
                "sad": "I hear that you're going through a difficult time. It's okay to feel sad, and I'm here to listen.",
                "angry": "It sounds like you're feeling frustrated. Those feelings are valid. Would you like to talk about what's bothering you?",
                "anxious": "I understand you're feeling anxious. That can be really overwhelming. Let's take this one step at a time.",
                "happy": "I'm glad to hear you're feeling positive! What's been going well for you?",
                "default": "Thank you for sharing that with me. I'm here to listen and support you. How are you feeling right now?"
            }
            
            text_lower = text.lower()
            if any(word in text_lower for word in ["sad", "depressed", "down"]):
                return responses["sad"]
            elif any(word in text_lower for word in ["angry", "mad", "frustrated"]):
                return responses["angry"]
            elif any(word in text_lower for word in ["anxious", "worried", "nervous"]):
                return responses["anxious"]
            elif any(word in text_lower for word in ["happy", "good", "great", "excited"]):
                return responses["happy"]
            else:
                return responses["default"]
        
        async def generate_stream(self, text, cultural, crisis, context):
            response = await self.generate(text, cultural, crisis, context)
            for token in response.split():
                yield token + " "
                await asyncio.sleep(0.05)

try:
    from sentiment_model import analyze_emotion
except ImportError:
    logger.warning("Sentiment model not found, using fallback")
    def analyze_emotion(text):
        text_lower = text.lower()
        if any(word in text_lower for word in ["sad", "depressed", "down", "cry"]):
            return ("sadness", 0.8)
        elif any(word in text_lower for word in ["angry", "mad", "frustrated", "hate"]):
            return ("anger", 0.7)
        elif any(word in text_lower for word in ["anxious", "worried", "nervous", "scared"]):
            return ("anxiety", 0.75)
        elif any(word in text_lower for word in ["happy", "good", "great", "excited", "joy"]):
            return ("joy", 0.8)
        else:
            return ("neutral", 0.5)

# FastAPI App
app = FastAPI(title="AetherXR Mental Health API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Models
class TextRequest(BaseModel):
    text: str
    user_id: str
    context: Optional[Dict] = {}

class MoodInput(BaseModel):
    user_id: str
    mood: str
    mood_score: int
    note: Optional[str] = ""

class PatternAnalysisRequest(BaseModel):
    user_id: str
    days: int = 30

# Utility Functions
def log_chat(user_id, message, response, analysis):
    """Log chat interaction to SQLite database"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO chat_logs 
                (user_id, user_message, bot_response, cultural_analysis, crisis_analysis, 
                 emotion_analysis, risk_score, is_emergency, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                message,
                response,
                json.dumps(analysis.get("cultural_analysis")),
                json.dumps(analysis.get("crisis_analysis")),
                json.dumps(analysis.get("emotion_analysis")),
                analysis.get("crisis_analysis", {}).get("risk_score", 0),
                analysis.get("crisis_analysis", {}).get("is_emergency", False),
                datetime.utcnow().isoformat()
            ))
            conn.commit()
            logger.info(f"💬 Chat logged for user {user_id}")
            
    except Exception as e:
        logger.error(f"❌ Chat log failed: {e}")

def update_user_patterns(user_id: str):
    """Update user patterns based on recent chat and mood data"""
    try:
        since = datetime.utcnow() - timedelta(days=30)
        since_iso = since.isoformat()
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get recent chats
            cursor.execute('''
                SELECT * FROM chat_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, since_iso))
            chats = [dict(row) for row in cursor.fetchall()]
            
            # Get recent moods
            cursor.execute('''
                SELECT * FROM mood_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, since_iso))
            moods = [dict(row) for row in cursor.fetchall()]
            
            if not chats and not moods:
                return

            def avg(lst): return sum(lst) / max(len(lst), 1)
            
            # Calculate patterns
            avg_risk_score = avg([c.get("risk_score", 0) for c in chats])
            emergency_count = sum(1 for c in chats if c.get("is_emergency"))
            avg_mood_score = avg([m.get("score", 3) for m in moods])
            mood_trend = calc_mood_trend(moods)
            dominant_emotions = get_top_emotions(chats)
            cultural_preferences = get_top_culture(chats)
            interaction_frequency = len(chats) / 30
            concerning_patterns = detect_issues(chats, moods)
            
            # Update or insert pattern data
            cursor.execute('''
                INSERT OR REPLACE INTO user_patterns 
                (user_id, last_updated, period_days, total_interactions, total_mood_entries,
                 avg_risk_score, emergency_count, avg_mood_score, mood_trend, dominant_emotions,
                 cultural_preferences, interaction_frequency, concerning_patterns, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                datetime.utcnow().isoformat(),
                30,
                len(chats),
                len(moods),
                avg_risk_score,
                emergency_count,
                avg_mood_score,
                mood_trend,
                json.dumps(dominant_emotions),
                cultural_preferences,
                interaction_frequency,
                json.dumps(concerning_patterns),
                datetime.utcnow().isoformat()
            ))
            conn.commit()
            logger.info(f"📊 Patterns updated for user {user_id}")

    except Exception as e:
        logger.error(f"❌ Failed to update patterns: {e}")

def calc_mood_trend(moods):
    """Calculate mood trend from mood data"""
    if len(moods) < 2:
        return "insufficient_data"
    
    moods_sorted = sorted(moods, key=lambda x: x["timestamp"])
    half = len(moods_sorted) // 2
    early = sum(m.get("score", 3) for m in moods_sorted[:half]) / max(1, half)
    recent = sum(m.get("score", 3) for m in moods_sorted[half:]) / max(1, len(moods_sorted) - half)
    delta = recent - early
    
    return "improving" if delta > 0.5 else "declining" if delta < -0.5 else "stable"

def get_top_emotions(chats):
    """Get top emotions from chat data"""
    from collections import Counter
    emotions = []
    for chat in chats:
        if chat.get("emotion_analysis"):
            try:
                emotion_data = json.loads(chat["emotion_analysis"]) if isinstance(chat["emotion_analysis"], str) else chat["emotion_analysis"]
                if emotion_data and emotion_data.get("emotion"):
                    emotions.append(emotion_data["emotion"])
            except (json.JSONDecodeError, TypeError):
                continue
    
    return Counter(emotions).most_common(3)

def get_top_culture(chats):
    """Get dominant cultural preference from chat data"""
    from collections import Counter
    styles = []
    for chat in chats:
        if chat.get("cultural_analysis"):
            try:
                cultural_data = json.loads(chat["cultural_analysis"]) if isinstance(chat["cultural_analysis"], str) else chat["cultural_analysis"]
                if cultural_data and cultural_data.get("cultural_style"):
                    styles.append(cultural_data["cultural_style"])
            except (json.JSONDecodeError, TypeError):
                continue
    
    return Counter(styles).most_common(1)[0][0] if styles else "neutral"

def detect_issues(chats, moods):
    """Detect concerning patterns in user behavior"""
    issues = []
    
    if sum(1 for c in chats if c.get("risk_score", 0) > 5) > 3:
        issues.append("frequent_high_risk_conversations")
    
    if moods and sum(1 for m in moods if m.get("score", 3) <= 2) > 0.6 * len(moods):
        issues.append("consistently_low_mood")
    
    if any(c.get("is_emergency") for c in chats):
        issues.append("emergency_situations_detected")
    
    recent_chats = [c for c in chats if datetime.fromisoformat(c["timestamp"]) > datetime.utcnow() - timedelta(days=7)]
    if len(chats) > 7 and len(recent_chats) == 0:
        issues.append("sudden_interaction_drop")
    
    return issues

# Core System Class
class AetherXRSystem:
    def __init__(self):
        self.crisis_detector = CrisisDetector()
        self.response_gen = ResponseGenerator()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"🚀 Using device: {self.device}")

    async def process_message(self, request: TextRequest) -> Dict:
        start = time.time()
    
        try:
            logger.info(f"Processing message: {request.text[:50]}...")
        
        # Cultural analysis
            cultural = cultural_analyzer(request.text)
            logger.info(f"Cultural analysis complete: {cultural}")
        
        # Crisis detection
            crisis = self.crisis_detector.detect_crisis(
            request.text, 
            request.user_id, 
            cultural.get("cultural_style")
        )
            logger.info(f"Crisis analysis complete: risk_score={crisis.get('risk_score', 0)}")
        
        # Emotion analysis
            emotion, score = analyze_emotion(request.text)
            logger.info(f"Emotion analysis complete: {emotion} ({score})")
        
        # Response generation
            response = await self.response_gen.generate(
            request.text, 
            cultural, 
            crisis, 
            request.context
        )
            logger.info(f"Response generated: {response[:50]}...")

            analysis = {
            "response": response,
            "cultural_analysis": cultural,
            "crisis_analysis": crisis,
            "emotion_analysis": {"emotion": emotion, "score": score},
            "metadata": {"processing_time": f"{time.time() - start:.2f}s"}
        }

            log_chat(request.user_id, request.text, response, analysis)
            update_user_patterns(request.user_id)

            return analysis
        
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Return a safe fallback response
            return {
            "response": "I'm here to help. Can you tell me more about how you're feeling?",
            "cultural_analysis": {"cultural_style": "global"},
            "crisis_analysis": {
                "categories": ["support_needed"],
                "risk_score": 5.0,
                "confidence": {},
                "action": "Provide supportive response"
            },
            "emotion_analysis": {"emotion": "neutral", "score": 0.5},
            "metadata": {"processing_time": f"{time.time() - start:.2f}s", "error": str(e)}
        }

    async def generate_response_stream(self, request: TextRequest):
        cultural = cultural_analyzer(request.text)
        crisis = self.crisis_detector.detect_crisis(request.text, request.user_id, cultural.get("cultural_style"))
        async for token in self.response_gen.generate_stream(request.text, cultural, crisis, request.context):
            yield token

system = AetherXRSystem()

# === ROUTES ===
@app.post("/analyze")
async def analyze(request: TextRequest):
    return await system.process_message(request)

@app.post("/stream")
async def stream(request: TextRequest):
    return StreamingResponse(system.generate_response_stream(request), media_type="text/plain")

@app.post("/user_mood")
async def receive_user_mood(request: MoodInput):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO mood_logs (user_id, mood, score, note, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                request.user_id,
                request.mood,
                request.mood_score,
                request.note,
                datetime.utcnow().isoformat()
            ))
            conn.commit()
        
        update_user_patterns(request.user_id)
        logger.info(f"😊 Mood saved for user {request.user_id}")
        return {"status": "success", "message": "Mood saved"}
        
    except Exception as e:
        logger.error(f"❌ Error saving mood: {e}")
        raise HTTPException(status_code=500, detail="Failed to save mood")

@app.get("/user_patterns/{user_id}")
async def get_patterns(user_id: str):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM user_patterns WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            
            if row:
                data = dict(row)
                # Parse JSON fields
                try:
                    data['dominant_emotions'] = json.loads(data['dominant_emotions']) if data['dominant_emotions'] else []
                    data['concerning_patterns'] = json.loads(data['concerning_patterns']) if data['concerning_patterns'] else []
                except json.JSONDecodeError:
                    data['dominant_emotions'] = []
                    data['concerning_patterns'] = []
                
                return data
        
        return {"message": "No patterns found"}
        
    except Exception as e:
        logger.error(f"❌ Error getting patterns: {e}")
        return {"message": "No patterns found"}

@app.post("/analyze_patterns")
async def analyze_patterns(request: PatternAnalysisRequest):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM user_patterns WHERE user_id = ?', (request.user_id,))
            row = cursor.fetchone()
            
            if not row:
                return {"message": "No patterns available"}
            
            data = dict(row)
            insights = []
            
            if data.get("mood_trend") == "declining":
                insights.append({
                    "category": "mood", 
                    "message": "Your mood appears to be declining recently", 
                    "severity": "medium"
                })
            
            if data.get("avg_risk_score", 0) > 3:
                insights.append({
                    "category": "risk", 
                    "message": "Some concerning conversations detected", 
                    "severity": "high"
                })
            
            if data.get("emergency_count", 0) > 0:
                insights.append({
                    "category": "emergency", 
                    "message": "Emergency situations were detected", 
                    "severity": "critical"
                })
            
            return {"insights": insights, "pattern_data": data}
        
    except Exception as e:
        logger.error(f"❌ Error analyzing patterns: {e}")
        return {"message": "No patterns available"}

@app.get("/health")
def health_check():
    db_status = "connected" if sqlite_connected else "disconnected"
    db_size = "unknown"
    
    try:
        if os.path.exists(DB_PATH):
            db_size = f"{os.path.getsize(DB_PATH) / 1024:.2f} KB"
    except:
        pass
    
    return {
        "status": "healthy",
        "database": f"SQLite {db_status}",
        "database_size": db_size,
        "database_path": DB_PATH,
        "timestamp": time.time()
    }

@app.get("/user_history/{user_id}")
async def get_user_history(user_id: str, days: int = 7):
    """Fetch chat + mood history for a given user from the last `days` days."""
    try:
        start_time = datetime.utcnow() - timedelta(days=days)
        start_time_iso = start_time.isoformat()

        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get chat logs
            cursor.execute('''
                SELECT * FROM chat_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, start_time_iso))
            chat_logs = [dict(row) for row in cursor.fetchall()]
            
            # Get mood logs
            cursor.execute('''
                SELECT * FROM mood_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, start_time_iso))
            mood_logs = [dict(row) for row in cursor.fetchall()]
            
            # Parse JSON fields in chat logs
            for chat in chat_logs:
                for field in ['cultural_analysis', 'crisis_analysis', 'emotion_analysis']:
                    if chat.get(field):
                        try:
                            chat[field] = json.loads(chat[field]) if isinstance(chat[field], str) else chat[field]
                        except json.JSONDecodeError:
                            chat[field] = {}

        return {
            "user_id": user_id,
            "chat_history": chat_logs,
            "mood_history": mood_logs,
            "days_covered": days
        }

    except Exception as e:
        logger.error(f"❌ Error fetching history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history")

@app.delete("/delete_history/{user_id}")
async def delete_history(user_id: str):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Count records before deletion
            cursor.execute('SELECT COUNT(*) as count FROM chat_logs WHERE user_id = ?', (user_id,))
            chat_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM mood_logs WHERE user_id = ?', (user_id,))
            mood_count = cursor.fetchone()['count']
            
            if chat_count == 0 and mood_count == 0:
                raise HTTPException(status_code=404, detail="No chat or mood history found for user")
            
            # Delete records
            cursor.execute('DELETE FROM chat_logs WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM mood_logs WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM user_patterns WHERE user_id = ?', (user_id,))
            
            conn.commit()

            return {
                "status": "success",
                "chat_deleted": chat_count,
                "mood_deleted": mood_count,
                "message": f"Deleted {chat_count + mood_count} total records"
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error deleting history: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete history")

@app.get("/test_db")
async def test_db_connection():
    """Test endpoint to check SQLite database functionality"""
    if not sqlite_connected:
        return {
            "status": "error",
            "message": "SQLite database not initialized"
        }
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Test basic operations
            test_timestamp = datetime.utcnow().isoformat()
            
            # Insert test record
            cursor.execute('''
                INSERT INTO chat_logs 
                (user_id, user_message, bot_response, timestamp)
                VALUES (?, ?, ?, ?)
            ''', ("test_user", "test message", "test response", test_timestamp))
            
            # Read it back
            cursor.execute('''
                SELECT * FROM chat_logs 
                WHERE user_id = ? AND timestamp = ?
            ''', ("test_user", test_timestamp))
            found = cursor.fetchone()
            
            # Clean up
            cursor.execute('''
                DELETE FROM chat_logs 
                WHERE user_id = ? AND timestamp = ?
            ''', ("test_user", test_timestamp))
            
            conn.commit()
            
            # Get table info
            cursor.execute('''
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
            ''')
            tables = [row['name'] for row in cursor.fetchall()]
            
            return {
                "status": "success",
                "message": "SQLite database is working properly",
                "test_result": "CRUD operations successful",
                "tables": tables,
                "database_path": DB_PATH
            }
            
    except Exception as e:
        return {
            "status": "error",
            "message": f"SQLite operations failed: {e}"
        }

# Database statistics endpoint
@app.get("/db_stats")
async def get_db_stats():
    """Get database statistics"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Count records in each table
            cursor.execute('SELECT COUNT(*) as count FROM chat_logs')
            chat_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM mood_logs')
            mood_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM user_patterns')
            patterns_count = cursor.fetchone()['count']
            
            # Count unique users
            cursor.execute('SELECT COUNT(DISTINCT user_id) as count FROM chat_logs')
            unique_users_chat = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(DISTINCT user_id) as count FROM mood_logs')
            unique_users_mood = cursor.fetchone()['count']
            
            # Get database file size
            db_size = 0
            if os.path.exists(DB_PATH):
                db_size = os.path.getsize(DB_PATH)
            
            return {
                "database_path": DB_PATH,
                "database_size_bytes": db_size,
                "database_size_kb": round(db_size / 1024, 2),
                "tables": {
                    "chat_logs": chat_count,
                    "mood_logs": mood_count,
                    "user_patterns": patterns_count
                },
                "unique_users": {
                    "chat_users": unique_users_chat,
                    "mood_users": unique_users_mood
                }
            }
            
    except Exception as e:
        logger.error(f"❌ Error getting DB stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get database statistics")
    # Add these new endpoints to your app.py file (around line 400, before the existing endpoints)
    

@app.get("/user_mood_history/{user_id}")
async def get_user_mood_history(user_id: str, days: int = 365):
    """Fetch mood history for a given user from the last `days` days."""
    try:
        start_time = datetime.utcnow() - timedelta(days=days)
        start_time_iso = start_time.isoformat()

        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get mood logs
            cursor.execute('''
                SELECT * FROM mood_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, start_time_iso))
            mood_logs = [dict(row) for row in cursor.fetchall()]

        return {
            "user_id": user_id,
            "mood_history": mood_logs,
            "days_covered": days,
            "total_entries": len(mood_logs)
        }

    except Exception as e:
        logger.error(f"❌ Error fetching mood history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve mood history")

@app.get("/user_settings/{user_id}")
async def get_user_settings(user_id: str):
    """Get user settings - for now return default settings since we don't store them in DB yet"""
    try:
        # You can extend this later to store user settings in database
        # For now, return default settings structure
        default_settings = {
            "theme": "calm",
            "fontSize": "large", 
            "notifications": True,
            "messageAnalysis": True,
            "autoSave": False,
            "showMoodTracker": True,
            "language": "english",
            "dataRetention": "30days",
            "colorAccent": "#6a11cb",
            "voiceResponses": False,
            "chatSpeed": "normal",
            "accessibilityMode": False
        }
        
        return {
            "user_id": user_id,
            "settings": default_settings
        }
        
    except Exception as e:
        logger.error(f"❌ Error fetching user settings: {e}")
        return {"user_id": user_id, "settings": {}}

@app.get("/export_user_data/{user_id}")
async def export_user_data(user_id: str):
    """Export comprehensive user data for download"""
    try:
        # Fetch all user data
        start_time = datetime.utcnow() - timedelta(days=365)  # Get full year of data
        start_time_iso = start_time.isoformat()

        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get chat logs
            cursor.execute('''
                SELECT * FROM chat_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, start_time_iso))
            chat_logs = [dict(row) for row in cursor.fetchall()]
            
            # Get mood logs  
            cursor.execute('''
                SELECT * FROM mood_logs 
                WHERE user_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            ''', (user_id, start_time_iso))
            mood_logs = [dict(row) for row in cursor.fetchall()]
            
            # Get user patterns
            cursor.execute('''
                SELECT * FROM user_patterns 
                WHERE user_id = ?
            ''', (user_id,))
            patterns_row = cursor.fetchone()
            patterns_data = dict(patterns_row) if patterns_row else {}
            
            # Parse JSON fields in chat logs
            for chat in chat_logs:
                for field in ['cultural_analysis', 'crisis_analysis', 'emotion_analysis']:
                    if chat.get(field):
                        try:
                            chat[field] = json.loads(chat[field]) if isinstance(chat[field], str) else chat[field]
                        except json.JSONDecodeError:
                            chat[field] = {}
            
            # Parse JSON fields in patterns
            if patterns_data:
                try:
                    if patterns_data.get('dominant_emotions'):
                        patterns_data['dominant_emotions'] = json.loads(patterns_data['dominant_emotions'])
                    if patterns_data.get('concerning_patterns'):
                        patterns_data['concerning_patterns'] = json.loads(patterns_data['concerning_patterns'])
                except json.JSONDecodeError:
                    pass

        # Default user settings (you can enhance this later)
        default_settings = {
            "theme": "calm",
            "fontSize": "large", 
            "notifications": True,
            "messageAnalysis": True,
            "autoSave": False,
            "showMoodTracker": True,
            "language": "english",
            "dataRetention": "30days",
            "colorAccent": "#6a11cb",
            "voiceResponses": False,
            "chatSpeed": "normal",
            "accessibilityMode": False
        }

        # Prepare comprehensive export data
        export_data = {
            "user_id": user_id,
            "export_timestamp": datetime.utcnow().isoformat(),
            "export_version": "1.0",
            "user_settings": default_settings,
            "chat_history": chat_logs,
            "mood_history": mood_logs,
            "user_patterns": patterns_data,
            "mood_statistics": {
                "total_entries": len(mood_logs),
                "date_range": {
                    "first_entry": mood_logs[-1]["timestamp"] if mood_logs else None,
                    "last_entry": mood_logs[0]["timestamp"] if mood_logs else None
                }
            },
            "chat_statistics": {
                "total_messages": len(chat_logs),
                "date_range": {
                    "first_message": chat_logs[-1]["timestamp"] if chat_logs else None,
                    "last_message": chat_logs[0]["timestamp"] if chat_logs else None
                }
            },
            "summary": {
                "total_messages": len(chat_logs),
                "total_mood_entries": len(mood_logs),
                "account_created": datetime.utcnow().isoformat(),  # You can store this properly later
                "data_export_date": datetime.utcnow().isoformat()
            }
        }

        return export_data

    except Exception as e:
        logger.error(f"❌ Error exporting user data: {e}")
        raise HTTPException(status_code=500, detail="Failed to export user data")
    # Add new Pydantic models
class UserSettingsModel(BaseModel):
    user_id: str
    theme: str = 'light'
    fontSize: str = 'medium'
    notifications: bool = True
    messageAnalysis: bool = True
    autoSave: bool = False
    showMoodTracker: bool = True
    language: str = 'english'
    dataRetention: str = '30days'
    colorAccent: str = '#6a11cb'
    voiceResponses: bool = False
    chatSpeed: str = 'normal'
    accessibilityMode: bool = False

# Core data retention functions
def get_retention_cutoff_date(retention_period: str) -> datetime:
    """Calculate cutoff date based on retention period"""
    now = datetime.utcnow()
    
    if retention_period == 'session':
        # For session, we'll use 24 hours as a practical session length
        return now - timedelta(hours=24)
    elif retention_period == '7days':
        return now - timedelta(days=7)
    elif retention_period == '30days':
        return now - timedelta(days=30)
    elif retention_period == '90days':
        return now - timedelta(days=90)
    elif retention_period == '1year':
        return now - timedelta(days=365)
    else:
        # Default to 30 days if invalid period
        return now - timedelta(days=30)

def get_user_retention_setting(user_id: str) -> str:
    """Get user's data retention preference"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT data_retention FROM user_settings WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            
            if result:
                return result['data_retention']
            else:
                # Default retention period
                return '30days'
                
    except Exception as e:
        logger.error(f"❌ Error getting retention setting for user {user_id}: {e}")
        return '30days'

def apply_data_retention_for_user(user_id: str):
    """Apply data retention policy for a specific user"""
    try:
        retention_period = get_user_retention_setting(user_id)
        cutoff_date = get_retention_cutoff_date(retention_period)
        cutoff_iso = cutoff_date.isoformat()
        
        logger.info(f"🧹 Applying {retention_period} retention for user {user_id}, deleting data before {cutoff_iso}")
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Count records that will be deleted
            cursor.execute('SELECT COUNT(*) as count FROM chat_logs WHERE user_id = ? AND timestamp < ?', 
                         (user_id, cutoff_iso))
            chat_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM mood_logs WHERE user_id = ? AND timestamp < ?', 
                         (user_id, cutoff_iso))
            mood_count = cursor.fetchone()['count']
            
            if chat_count > 0 or mood_count > 0:
                # Delete old records
                cursor.execute('DELETE FROM chat_logs WHERE user_id = ? AND timestamp < ?', 
                             (user_id, cutoff_iso))
                cursor.execute('DELETE FROM mood_logs WHERE user_id = ? AND timestamp < ?', 
                             (user_id, cutoff_iso))
                
                conn.commit()
                
                logger.info(f"✅ Deleted {chat_count} chat records and {mood_count} mood records for user {user_id}")
                
                # Update user patterns after cleanup
                update_user_patterns(user_id)
                
                return {
                    "user_id": user_id,
                    "retention_period": retention_period,
                    "chat_deleted": chat_count,
                    "mood_deleted": mood_count,
                    "cutoff_date": cutoff_iso
                }
            else:
                logger.info(f"📭 No old data to delete for user {user_id}")
                return {
                    "user_id": user_id,
                    "retention_period": retention_period,
                    "chat_deleted": 0,
                    "mood_deleted": 0,
                    "message": "No old data to delete"
                }
                
    except Exception as e:
        logger.error(f"❌ Error applying retention for user {user_id}: {e}")
        return {"error": str(e)}

def apply_data_retention_all_users():
    """Apply data retention policy for all users"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get all users with settings
            cursor.execute('SELECT DISTINCT user_id FROM user_settings')
            users_with_settings = [row['user_id'] for row in cursor.fetchall()]
            
            # Get all users from chat/mood logs who might not have settings yet
            cursor.execute('SELECT DISTINCT user_id FROM chat_logs UNION SELECT DISTINCT user_id FROM mood_logs')
            all_users = [row['user_id'] for row in cursor.fetchall()]
            
            # Combine and deduplicate
            all_unique_users = list(set(users_with_settings + all_users))
            
            results = []
            for user_id in all_unique_users:
                result = apply_data_retention_for_user(user_id)
                results.append(result)
            
            total_chat_deleted = sum(r.get('chat_deleted', 0) for r in results)
            total_mood_deleted = sum(r.get('mood_deleted', 0) for r in results)
            
            logger.info(f"🧹 Retention cleanup complete: {total_chat_deleted} chat records, {total_mood_deleted} mood records deleted across {len(all_unique_users)} users")
            
            return {
                "total_users_processed": len(all_unique_users),
                "total_chat_deleted": total_chat_deleted,
                "total_mood_deleted": total_mood_deleted,
                "user_results": results
            }
            
    except Exception as e:
        logger.error(f"❌ Error in bulk retention cleanup: {e}")
        return {"error": str(e)}

# Background task for automatic cleanup
async def data_retention_cleanup_task():
    """Background task that runs data retention cleanup periodically"""
    while True:
        try:
            logger.info("🔄 Starting scheduled data retention cleanup...")
            result = apply_data_retention_all_users()
            
            if 'error' not in result:
                logger.info(f"✅ Scheduled cleanup completed: {result['total_chat_deleted']} chat + {result['total_mood_deleted']} mood records cleaned")
            else:
                logger.error(f"❌ Scheduled cleanup failed: {result['error']}")
                
        except Exception as e:
            logger.error(f"❌ Error in cleanup task: {e}")
        
        # Wait 24 hours before next cleanup
        await asyncio.sleep(24 * 60 * 60)

# API Routes for data retention management

@app.post("/save_user_settings")
async def save_user_settings(settings: UserSettingsModel):
    """Save user settings including data retention preference"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Insert or update user settings
            cursor.execute('''
                INSERT OR REPLACE INTO user_settings 
                (user_id, theme, font_size, notifications, message_analysis, auto_save,
                 show_mood_tracker, language, data_retention, color_accent, voice_responses,
                 chat_speed, accessibility_mode, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                settings.user_id,
                settings.theme,
                settings.fontSize,
                settings.notifications,
                settings.messageAnalysis,
                settings.autoSave,
                settings.showMoodTracker,
                settings.language,
                settings.dataRetention,
                settings.colorAccent,
                settings.voiceResponses,
                settings.chatSpeed,
                settings.accessibilityMode,
                datetime.utcnow().isoformat()
            ))
            
            conn.commit()
            
            # Apply new retention policy immediately if it changed
            apply_data_retention_for_user(settings.user_id)
            
            logger.info(f"💾 Settings saved for user {settings.user_id} with retention: {settings.dataRetention}")
            
            return {
                "status": "success",
                "message": "Settings saved successfully",
                "data_retention_applied": True
            }
            
    except Exception as e:
        logger.error(f"❌ Error saving settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to save settings")

@app.get("/user_settings/{user_id}")
async def get_user_settings(user_id: str):
    """Get user settings from database"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM user_settings WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            
            if result:
                settings_data = dict(result)
                # Convert to frontend format
                settings = {
                    "theme": settings_data.get("theme", "light"),
                    "fontSize": settings_data.get("font_size", "medium"),
                    "notifications": bool(settings_data.get("notifications", True)),
                    "messageAnalysis": bool(settings_data.get("message_analysis", True)),
                    "autoSave": bool(settings_data.get("auto_save", False)),
                    "showMoodTracker": bool(settings_data.get("show_mood_tracker", True)),
                    "language": settings_data.get("language", "english"),
                    "dataRetention": settings_data.get("data_retention", "30days"),
                    "colorAccent": settings_data.get("color_accent", "#6a11cb"),
                    "voiceResponses": bool(settings_data.get("voice_responses", False)),
                    "chatSpeed": settings_data.get("chat_speed", "normal"),
                    "accessibilityMode": bool(settings_data.get("accessibility_mode", False))
                }
            else:
                # Return default settings
                settings = {
                    "theme": "light",
                    "fontSize": "medium",
                    "notifications": True,
                    "messageAnalysis": True,
                    "autoSave": False,
                    "showMoodTracker": True,
                    "language": "english",
                    "dataRetention": "30days",
                    "colorAccent": "#6a11cb",
                    "voiceResponses": False,
                    "chatSpeed": "normal",
                    "accessibilityMode": False
                }
                
        return {
            "user_id": user_id,
            "settings": settings
        }
        
    except Exception as e:
        logger.error(f"❌ Error fetching user settings: {e}")
        # Return default settings on error
        return {
            "user_id": user_id,
            "settings": {
                "theme": "light",
                "fontSize": "medium",
                "notifications": True,
                "messageAnalysis": True,
                "autoSave": False,
                "showMoodTracker": True,
                "language": "english",
                "dataRetention": "30days",
                "colorAccent": "#6a11cb",
                "voiceResponses": False,
                "chatSpeed": "normal",
                "accessibilityMode": False
            }
        }

@app.post("/apply_retention/{user_id}")
async def apply_retention_now(user_id: str):
    """Manually trigger data retention cleanup for a specific user"""
    try:
        result = apply_data_retention_for_user(user_id)
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
            
        return {
            "status": "success",
            "message": f"Data retention applied for user {user_id}",
            "details": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error applying retention: {e}")
        raise HTTPException(status_code=500, detail="Failed to apply data retention")

@app.post("/cleanup_all_users")
async def cleanup_all_users():
    """Manually trigger data retention cleanup for all users (admin endpoint)"""
    try:
        result = apply_data_retention_all_users()
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
            
        return {
            "status": "success",
            "message": "Data retention applied for all users",
            "details": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error in bulk cleanup: {e}")
        raise HTTPException(status_code=500, detail="Failed to apply bulk data retention")

@app.get("/retention_status/{user_id}")
async def get_retention_status(user_id: str):
    """Get data retention status and statistics for a user"""
    try:
        retention_period = get_user_retention_setting(user_id)
        cutoff_date = get_retention_cutoff_date(retention_period)
        cutoff_iso = cutoff_date.isoformat()
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Count current records
            cursor.execute('SELECT COUNT(*) as count FROM chat_logs WHERE user_id = ?', (user_id,))
            total_chat = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM mood_logs WHERE user_id = ?', (user_id,))
            total_mood = cursor.fetchone()['count']
            
            # Count records within retention period
            cursor.execute('SELECT COUNT(*) as count FROM chat_logs WHERE user_id = ? AND timestamp >= ?', 
                         (user_id, cutoff_iso))
            active_chat = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM mood_logs WHERE user_id = ? AND timestamp >= ?', 
                         (user_id, cutoff_iso))
            active_mood = cursor.fetchone()['count']
            
            # Get oldest records
            cursor.execute('SELECT MIN(timestamp) as oldest FROM chat_logs WHERE user_id = ?', (user_id,))
            oldest_chat = cursor.fetchone()['oldest']
            
            cursor.execute('SELECT MIN(timestamp) as oldest FROM mood_logs WHERE user_id = ?', (user_id,))
            oldest_mood = cursor.fetchone()['oldest']
        
        return {
            "user_id": user_id,
            "retention_period": retention_period,
            "cutoff_date": cutoff_iso,
            "data_summary": {
                "chat_records": {
                    "total": total_chat,
                    "within_retention": active_chat,
                    "eligible_for_cleanup": total_chat - active_chat,
                    "oldest_record": oldest_chat
                },
                "mood_records": {
                    "total": total_mood,
                    "within_retention": active_mood,
                    "eligible_for_cleanup": total_mood - active_mood,
                    "oldest_record": oldest_mood
                }
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting retention status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get retention status")
    
@app.get("/deletion_schedule/{user_id}")
async def get_deletion_schedule(user_id: str):
    """Get upcoming deletion dates for user's data"""
    try:
        retention_period = get_user_retention_setting(user_id)
        retention_days = get_retention_days_from_period(retention_period)
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get recent records that will be deleted soon
            cursor.execute('''
                SELECT timestamp, 'chat' as type FROM chat_logs 
                WHERE user_id = ? 
                UNION ALL
                SELECT timestamp, 'mood' as type FROM mood_logs 
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT 100
            ''', (user_id, user_id))
            
            records = cursor.fetchall()
            deletion_schedule = []
            
            for record in records:
                record_date = datetime.fromisoformat(record['timestamp'])
                deletion_date = record_date + timedelta(days=retention_days)
                days_until_deletion = (deletion_date - datetime.utcnow()).days
                
                if days_until_deletion <= 7 and days_until_deletion > 0:  # Warn 7 days before
                    deletion_schedule.append({
                        'record_type': record['type'],
                        'record_date': record['timestamp'],
                        'deletion_date': deletion_date.isoformat(),
                        'days_until_deletion': days_until_deletion
                    })
        
        return {
            "user_id": user_id,
            "retention_period": retention_period,
            "upcoming_deletions": deletion_schedule,
            "total_records_expiring_soon": len(deletion_schedule)
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting deletion schedule: {e}")
        raise HTTPException(status_code=500, detail="Failed to get deletion schedule")

def get_retention_days_from_period(period: str) -> int:
    """Convert retention period to days"""
    if period == 'session':
        return 1
    elif period == '7days':
        return 7
    elif period == '30days':
        return 30
    elif period == '90days':
        return 90
    elif period == '1year':
        return 365
    else:
        return 30
    

# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("🚀 AetherXR API starting up...")
    if sqlite_connected:
        logger.info("📊 SQLite database ready")
        
        # Start background data retention cleanup task
        asyncio.create_task(data_retention_cleanup_task())
        logger.info("🧹 Data retention cleanup task started")
    else:
        logger.error("❌ Database initialization failed")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)