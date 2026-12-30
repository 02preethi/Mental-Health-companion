
# Neon AI – Mental Health Companion 


from flask import Flask, request, jsonify, session
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from deep_translator import GoogleTranslator
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from langdetect import detect
from datetime import datetime, timedelta
import torch
import google.generativeai as genai
import os
import random
import secrets

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mental_health.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

CORS(app, supports_credentials=True, origins=["http://localhost:3000"])

db = SQLAlchemy(app)

# DATABASE MODELS
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    conversations = db.relationship('Conversation', backref='user', lazy=True, cascade='all, delete-orphan')
    sessions = db.relationship('Session', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat()
        }

class Conversation(db.Model):
    __tablename__ = 'conversations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    translated_text = db.Column(db.Text)
    language = db.Column(db.String(10))
    emotion = db.Column(db.String(50))
    emotion_score = db.Column(db.Float)
    sentiment = db.Column(db.Float)
    sarcasm = db.Column(db.Boolean, default=False)
    risk = db.Column(db.String(20))
    ai_response = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'text': self.text,
            'translated': self.translated_text,
            'language': self.language,
            'emotion': self.emotion,
            'emotion_score': self.emotion_score,
            'sentiment': self.sentiment,
            'sarcasm': self.sarcasm,
            'risk': self.risk,
            'ai_response': self.ai_response,
            'timestamp': self.timestamp.isoformat()
        }

class Session(db.Model):
    __tablename__ = 'sessions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_id = db.Column(db.String(100), unique=True, nullable=False)
    context = db.Column(db.Text)  # JSON string
    last_active = db.Column(db.DateTime, default=datetime.utcnow)


with app.app_context():
    db.create_all()

# GOOGLE GEMINI api
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyAr5GtWPx_lZMSnsyxssZPGECitsrofXy0")
genai.configure(api_key=GEMINI_API_KEY)

generation_config = {
    "temperature": 0.7,
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 200,
}

safety_settings = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
]

gemini_model = genai.GenerativeModel(
    model_name="gemini-1.5-flash",
    generation_config=generation_config,
    safety_settings=safety_settings,
)

# INSPIRATIONAL QUOTES

MENTAL_HEALTH_QUOTES = [
    {"quote": "Your mental health is a priority, not a luxury.", "author": "Anonymous"},
    {"quote": "It's okay to not be okay. It's not okay to stay that way.", "author": "Anonymous"},
    {"quote": "Healing takes time, and asking for help is a courageous step.", "author": "Mariska Hargitay"},
    {"quote": "You don't have to be positive all the time. It's perfectly okay to feel sad, angry, annoyed, frustrated, scared, or anxious.", "author": "Lori Deschene"},
    {"quote": "Mental health is not a destination, but a process. It's about how you drive, not where you're going.", "author": "Noam Shpancer"},
    {"quote": "You are not your illness. You have an individual story to tell.", "author": "Julian Seifter"},
    {"quote": "Self-care is how you take your power back.", "author": "Lalah Delia"},
    {"quote": "There is hope, even when your brain tells you there isn't.", "author": "John Green"},
    {"quote": "Sometimes the people around you won't understand your journey. They don't need to, it's not for them.", "author": "Joubert Botha"},
    {"quote": "Your present circumstances don't determine where you can go; they merely determine where you start.", "author": "Nido Qubein"},
    {"quote": "Recovery is not one and done. It is a lifelong journey that takes place one day, one step at a time.", "author": "Anonymous"},
    {"quote": "Be patient with yourself. Self-growth is tender; it's holy ground.", "author": "Stephen Covey"},
    {"quote": "You are allowed to be both a masterpiece and a work in progress simultaneously.", "author": "Sophia Bush"},
    {"quote": "Talk to yourself like you would to someone you love.", "author": "Brené Brown"},
    {"quote": "The only way out is through.", "author": "Robert Frost"},
    {"quote": "Happiness can be found even in the darkest of times, if one only remembers to turn on the light.", "author": "Albus Dumbledore"},
    {"quote": "Take a deep breath. It's just a bad day, not a bad life.", "author": "Anonymous"},
    {"quote": "You are stronger than you think.", "author": "Anonymous"},
    {"quote": "Progress, not perfection.", "author": "Anonymous"},
    {"quote": "One small positive thought can change your whole day.", "author": "Anonymous"},
]


# MODELS

sentiment_model = pipeline("sentiment-analysis")

EMO_MODEL = "j-hartmann/emotion-english-distilroberta-base"
emo_tokenizer = AutoTokenizer.from_pretrained(EMO_MODEL)
emo_model = AutoModelForSequenceClassification.from_pretrained(EMO_MODEL)

IRONY_MODEL = "cardiffnlp/twitter-roberta-base-irony"
irony_tokenizer = AutoTokenizer.from_pretrained(IRONY_MODEL)
irony_model = AutoModelForSequenceClassification.from_pretrained(IRONY_MODEL)


# UTILITIES

def detect_emotion(text):
    inputs = emo_tokenizer(text, return_tensors="pt", truncation=True)
    outputs = emo_model(**inputs)
    scores = torch.softmax(outputs.logits, dim=1).detach()[0]
    idx = int(scores.argmax())
    return emo_model.config.id2label[idx], float(scores[idx])

def detect_sarcasm(text):
    inputs = irony_tokenizer(text, return_tensors="pt", truncation=True)
    outputs = irony_model(**inputs)
    scores = torch.softmax(outputs.logits, dim=1).detach()[0]
    prob = float(scores[1])
    return prob > 0.55, prob

def detect_language(text):
    try:
        return detect(text)
    except:
        return "unknown"

def translate_to_english(text):
    try:
        t = GoogleTranslator(source="auto", target="en").translate(text)
        return t if t else text
    except:
        return text

def get_current_user():
    """Get currently logged in user"""
    user_id = session.get('user_id')
    if user_id:
        return User.query.get(user_id)
    return None

def login_required(f):
    """Decorator to require login"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated_function

# WELLNESS

SUGGESTIONS = {
    "lonely": ["Talk to someone you trust.", "Take a short walk.", "Listen to calming music."],
    "anxious": ["Try slow breathing.", "Ground yourself with 5-4-3-2-1 technique.", "Practice progressive muscle relaxation."],
    "frustrated": ["Take a short break.", "Break tasks into small steps.", "Try journaling your thoughts."],
    "hopeful": ["Set a small goal.", "Focus on something positive.", "Share your joy with someone."],
    "neutral": ["Take a mindful pause.", "Check in with yourself.", "Practice gratitude."],
    "surprised": ["Reflect on what caused this feeling.", "Take a moment to process."],
    "joy": ["Celebrate this moment!", "Share your happiness.", "Remember this feeling."],
    "sadness": ["It's okay to feel sad.", "Reach out to a friend.", "Be gentle with yourself."],
    "anger": ["Take deep breaths.", "Step away if you need to.", "Express your feelings safely."],
    "fear": ["Ground yourself in the present.", "Talk to someone supportive.", "Remember you're safe."]
}

def wellness_suggestions(e):
    return SUGGESTIONS.get(e, ["Take a deep breath.", "Be kind to yourself."])

EMOTION_MAP = {
    "joy": "joy",
    "optimism": "hopeful",
    "sadness": "sadness",
    "anger": "anger",
    "fear": "fear",
    "disgust": "frustrated",
    "surprise": "surprised",
    "neutral": "neutral"
}

# WELLNESS SCORE CALCULATION
def calculate_wellness_score(user_id):
    """Calculate wellness score for a user"""
    # entries are taken from the last 7 days
    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_entries = Conversation.query.filter(
        Conversation.user_id == user_id,
        Conversation.timestamp > week_ago
    ).all()
    
    if not recent_entries:
        # Get last 10 entries if no recent ones
        recent_entries = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc()).limit(10).all()
    
    if not recent_entries:
        return {
            "score": 75,
            "level": "moderate",
            "color": "yellow",
            "emoji": "💛",
            "message": "Start tracking to see your wellness score!",
            "factors": {}
        }
    
    #  Average Sentiment (40)
    sentiments = [e.sentiment for e in recent_entries if e.sentiment is not None]
    avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0
    sentiment_score = ((avg_sentiment + 1) / 2) * 40
    
    # Emotion Patterns (30)
    emotions = [e.emotion for e in recent_entries if e.emotion]
    positive_emotions = ["joy", "hopeful", "neutral", "surprised"]
    positive_count = sum(1 for e in emotions if e in positive_emotions)
    emotion_ratio = positive_count / len(emotions) if emotions else 0.5
    emotion_score = emotion_ratio * 30
    
    #  Conversation Frequency (15)
    daily_checkins = len(recent_entries) / 7
    frequency_score = min(daily_checkins * 5, 15)
    
    # Risk Level Trend (15)
    risk_levels = [e.risk for e in recent_entries if e.risk]
    normal_risk_count = sum(1 for r in risk_levels if r == "normal")
    risk_ratio = normal_risk_count / len(risk_levels) if risk_levels else 0.5
    risk_score = risk_ratio * 15
    
    #total score
    total_score = sentiment_score + emotion_score + frequency_score + risk_score
    total_score = max(0, min(100, total_score))
    
    # Determine level
    if total_score >= 80:
        level, color, emoji = "thriving", "green", "💚"
        message = "You're doing great! Keep up the positive momentum."
    elif total_score >= 60:
        level, color, emoji = "moderate", "yellow", "💛"
        message = "You're managing well. Keep checking in with yourself."
    elif total_score >= 40:
        level, color, emoji = "needs_attention", "orange", "🧡"
        message = "Consider reaching out for support. You matter."
    else:
        level, color, emoji = "seek_support", "red", "❤️"
        message = "Please consider talking to a mental health professional."
    
    return {
        "score": round(total_score, 1),
        "level": level,
        "color": color,
        "emoji": emoji,
        "message": message,
        "factors": {
            "sentiment": round(sentiment_score, 1),
            "emotions": round(emotion_score, 1),
            "frequency": round(frequency_score, 1),
            "risk": round(risk_score, 1)
        },
        "insights": {
            "avg_sentiment": round(avg_sentiment, 2),
            "positive_ratio": round(emotion_ratio * 100, 1),
            "daily_checkins": round(daily_checkins, 1),
            "entries_analyzed": len(recent_entries)
        }
    }


# GEMINI AI RESPONSE
def generate_gemini_response(user_message, emotion, sentiment, context, risk_level):
    """Generate empathetic response using Google Gemini"""
    context_summary = ""
    if context:
        recent_emotions = [msg.get("emotion", "neutral") for msg in context[-3:] if msg.get("emotion")]
        if recent_emotions:
            context_summary = f"Recent emotional state: {', '.join(recent_emotions)}. "
    
    system_prompt = f"""You are a compassionate mental health companion AI. Your role is to provide empathetic, supportive responses.

Current situation:
- User's emotion: {emotion}
- Sentiment score: {sentiment:.2f} (range: -1 to 1)
- Risk level: {risk_level}
{context_summary}

Guidelines:
1. Be warm, empathetic, and non-judgmental
2. Keep responses concise (2-3 sentences max)
3. Validate their feelings
4. Ask gentle follow-up questions when appropriate
5. If risk is elevated, show extra care and encourage professional support
6. Use natural, conversational language
7. Don't give medical advice
8. Be supportive but realistic

User message: "{user_message}"

Respond with empathy and care:"""

    try:
        response = gemini_model.generate_content(system_prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Gemini API error: {e}")
        fallback_responses = {
            "lonely": "I'm here with you. You're not alone. Would you like to talk about what's making you feel this way?",
            "anxious": "I hear you, and it's okay to feel anxious. Want to tell me what's on your mind?",
            "frustrated": "That sounds really challenging. I'm listening. What's been bothering you?",
            "hopeful": "That's wonderful to hear! What's bringing these positive feelings?",
            "sadness": "I'm sorry you're going through this. I'm here to listen. Want to share more?",
        }
        return fallback_responses.get(emotion, "I'm here for you. How can I support you right now?")


# AUTHENTICATION ROUTES

@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json()
    username = data.get("username", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")
    
    if not username or not email or not password:
        return jsonify({"error": "All fields required"}), 400
    
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists"}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists"}), 400
    
    user = User(username=username, email=email)
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    session['user_id'] = user.id
    
    return jsonify({
        "message": "Account created successfully",
        "user": user.to_dict()
    }), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    
    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400
    
    user = User.query.filter_by(username=username).first()
    
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid username or password"}), 401
    
    session['user_id'] = user.id
    
    return jsonify({
        "message": "Login successful",
        "user": user.to_dict()
    }), 200

@app.route("/api/logout", methods=["POST"])
@login_required
def logout():
    session.pop('user_id', None)
    return jsonify({"message": "Logged out successfully"}), 200

@app.route("/api/me")
@login_required
def get_current_user_info():
    user = get_current_user()
    return jsonify({"user": user.to_dict()}), 200


# MAIN ROUTES

@app.route("/")
def home():
    return "🌿 Neon AI Backend Running"

@app.route("/predict", methods=["POST"])
@login_required
def predict():
    user = get_current_user()
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    
    if not text:
        return jsonify({"error": "Text required"}), 400

    lang = detect_language(text)
    translated = translate_to_english(text)
    is_multi = lang not in ["en", "unknown"]

    s = sentiment_model(translated)[0]
    sentiment = s["score"] if s["label"] == "POSITIVE" else -s["score"]

    raw_emotion, emo_score = detect_emotion(translated)
    emotion = EMOTION_MAP.get(raw_emotion.lower(), raw_emotion)

    sarcastic, sarcasm_prob = detect_sarcasm(translated)

    risk = "elevated" if sentiment < -0.3 or emotion in ["lonely", "anxious", "frustrated", "sadness", "anger", "fear"] else "normal"

    # database
    conversation = Conversation(
        user_id=user.id,
        text=text,
        translated_text=translated,
        language=lang,
        emotion=emotion,
        emotion_score=emo_score,
        sentiment=sentiment,
        sarcasm=sarcastic,
        risk=risk
    )
    db.session.add(conversation)
    db.session.commit()

    return jsonify({
        "translated_text": translated,
        "detected_language": lang,
        "is_multilingual": is_multi,
        "emotion": emotion,
        "emotion_confidence": round(emo_score * 100, 2),
        "sentiment_score": sentiment,
        "sarcasm": sarcastic,
        "risk": risk,
        "suggestions": wellness_suggestions(emotion)
    })

@app.route("/chat", methods=["POST"])
@login_required
def chat():
    user = get_current_user()
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    session_id = data.get("session_id", "default")
    
    if not text:
        return jsonify({"error": "Text required"}), 400

    # Analyze message
    lang = detect_language(text)
    translated = translate_to_english(text)
    
    s = sentiment_model(translated)[0]
    sentiment = s["score"] if s["label"] == "POSITIVE" else -s["score"]
    
    raw_emotion, emo_score = detect_emotion(translated)
    emotion = EMOTION_MAP.get(raw_emotion.lower(), raw_emotion)
    
    risk = "elevated" if sentiment < -0.3 or emotion in ["lonely", "anxious", "frustrated", "sadness", "anger", "fear"] else "normal"
    
    user_session = Session.query.filter_by(user_id=user.id, session_id=session_id).first()
    if not user_session:
        user_session = Session(user_id=user.id, session_id=session_id, context="[]")
        db.session.add(user_session)
    

    import json
    context = json.loads(user_session.context) if user_session.context else []
    
    ai_response = generate_gemini_response(translated, emotion, sentiment, context, risk)
    
    
    context.append({
        "role": "user",
        "content": translated,
        "emotion": emotion,
        "timestamp": datetime.utcnow().isoformat()
    })
    context.append({
        "role": "assistant",
        "content": ai_response,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    #last 10 messages
    if len(context) > 10:
        context = context[-10:]
    
    user_session.context = json.dumps(context)
    user_session.last_active = datetime.utcnow()
    
    
    conversation = Conversation(
        user_id=user.id,
        text=text,
        translated_text=translated,
        emotion=emotion,
        sentiment=sentiment,
        risk=risk,
        ai_response=ai_response
    )
    db.session.add(conversation)
    db.session.commit()
    
    return jsonify({
        "response": ai_response,
        "emotion": emotion,
        "emotion_confidence": round(emo_score * 100, 2),
        "sentiment_score": sentiment,
        "risk": risk,
        "detected_language": lang
    })

@app.route("/history")
@login_required
def history():
    user = get_current_user()
    conversations = Conversation.query.filter_by(user_id=user.id)\
        .order_by(Conversation.timestamp.desc()).limit(50).all()
    return jsonify([c.to_dict() for c in conversations])

@app.route("/wellness_score")
@login_required
def wellness_score():
    user = get_current_user()
    score_data = calculate_wellness_score(user.id)
    return jsonify(score_data)

@app.route("/quote")
def daily_quote():
    quote = random.choice(MENTAL_HEALTH_QUOTES)
    return jsonify(quote)

@app.route("/clear_context/<session_id>", methods=["POST"])
@login_required
def clear_context(session_id):
    user = get_current_user()
    user_session = Session.query.filter_by(user_id=user.id, session_id=session_id).first()
    if user_session:
        user_session.context = "[]"
        db.session.commit()
    return jsonify({"status": "Context cleared"})

if __name__ == "__main__":
    app.run(debug=True, port=5000)