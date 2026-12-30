# ---------------------------------------------------------
# 🌿 Neon AI – Mental Health Companion (ENHANCED VERSION v2)
# ---------------------------------------------------------

from flask import Flask, request, jsonify
from flask_cors import CORS
from deep_translator import GoogleTranslator
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from langdetect import detect
from pathlib import Path
from datetime import datetime, timedelta
import torch
import json
import google.generativeai as genai
import os
import random

app = Flask(__name__)
CORS(app)

# ---------------------------------------------------------
# GOOGLE GEMINI CONFIGURATION
# ---------------------------------------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyAr5GtWPx_lZMSnsyxssZPGECitsrofXy0")
genai.configure(api_key=GEMINI_API_KEY)

# Configure Gemini model for mental health support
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

# ---------------------------------------------------------
# INSPIRATIONAL QUOTES
# ---------------------------------------------------------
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

# ---------------------------------------------------------
# MODELS
# ---------------------------------------------------------
sentiment_model = pipeline("sentiment-analysis")

EMO_MODEL = "j-hartmann/emotion-english-distilroberta-base"
emo_tokenizer = AutoTokenizer.from_pretrained(EMO_MODEL)
emo_model = AutoModelForSequenceClassification.from_pretrained(EMO_MODEL)

IRONY_MODEL = "cardiffnlp/twitter-roberta-base-irony"
irony_tokenizer = AutoTokenizer.from_pretrained(IRONY_MODEL)
irony_model = AutoModelForSequenceClassification.from_pretrained(IRONY_MODEL)

# ---------------------------------------------------------
# CONVERSATION CONTEXT MANAGEMENT
# ---------------------------------------------------------
conversation_contexts = {}

def get_conversation_context(session_id):
    if session_id not in conversation_contexts:
        conversation_contexts[session_id] = []
    return conversation_contexts[session_id]

def add_to_context(session_id, role, content, emotion=None):
    context = get_conversation_context(session_id)
    context.append({
        "role": role,
        "content": content,
        "emotion": emotion,
        "timestamp": datetime.now().isoformat()
    })
    # Keep only last 10 messages for context
    if len(context) > 10:
        context.pop(0)

# ---------------------------------------------------------
# UTILITIES
# ---------------------------------------------------------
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

# ---------------------------------------------------------
# WELLNESS
# ---------------------------------------------------------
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

# ---------------------------------------------------------
# WELLNESS SCORE CALCULATION
# ---------------------------------------------------------
def calculate_wellness_score(history_entries):
    """
    Calculate wellness score (0-100) based on multiple factors
    """
    if not history_entries:
        return {
            "score": 75,
            "level": "moderate",
            "color": "yellow",
            "message": "Start tracking to see your wellness score!",
            "factors": {}
        }
    
    # Get entries from last 7 days
    now = datetime.now()
    week_ago = now - timedelta(days=7)
    recent_entries = [
        e for e in history_entries 
        if datetime.fromisoformat(e["timestamp"]) > week_ago
    ]
    
    if not recent_entries:
        recent_entries = history_entries[-10:]  # Last 10 if no recent ones
    
    # Factor 1: Average Sentiment (40 points)
    sentiments = [e["sentiment"] for e in recent_entries]
    avg_sentiment = sum(sentiments) / len(sentiments)
    # Convert from [-1, 1] to [0, 40]
    sentiment_score = ((avg_sentiment + 1) / 2) * 40
    
    # Factor 2: Emotion Patterns (30 points)
    emotions = [e["emotion"] for e in recent_entries]
    positive_emotions = ["joy", "hopeful", "neutral", "surprised"]
    negative_emotions = ["lonely", "anxious", "frustrated", "sadness", "anger", "fear"]
    
    positive_count = sum(1 for e in emotions if e in positive_emotions)
    emotion_ratio = positive_count / len(emotions)
    emotion_score = emotion_ratio * 30
    
    # Factor 3: Conversation Frequency (15 points)
    # More check-ins = better self-awareness
    daily_checkins = len(recent_entries) / 7  # Average per day
    frequency_score = min(daily_checkins * 5, 15)  # Cap at 15 points
    
    # Factor 4: Risk Level Trend (15 points)
    risk_levels = [e.get("risk", "normal") for e in recent_entries]
    normal_risk_count = sum(1 for r in risk_levels if r == "normal")
    risk_ratio = normal_risk_count / len(risk_levels)
    risk_score = risk_ratio * 15
    
    # Calculate total score
    total_score = sentiment_score + emotion_score + frequency_score + risk_score
    total_score = max(0, min(100, total_score))  # Clamp between 0-100
    
    # Determine level and message
    if total_score >= 80:
        level = "thriving"
        color = "green"
        emoji = "💚"
        message = "You're doing great! Keep up the positive momentum."
    elif total_score >= 60:
        level = "moderate"
        color = "yellow"
        emoji = "💛"
        message = "You're managing well. Keep checking in with yourself."
    elif total_score >= 40:
        level = "needs_attention"
        color = "orange"
        emoji = "🧡"
        message = "Consider reaching out for support. You matter."
    else:
        level = "seek_support"
        color = "red"
        emoji = "❤️"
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

# ---------------------------------------------------------
# GEMINI AI RESPONSE GENERATION
# ---------------------------------------------------------
def generate_gemini_response(user_message, emotion, sentiment, context, risk_level):
    """Generate empathetic response using Google Gemini"""
    
    # Build context summary
    context_summary = ""
    if context:
        recent_emotions = [msg.get("emotion", "neutral") for msg in context[-3:] if msg.get("emotion")]
        if recent_emotions:
            context_summary = f"Recent emotional state: {', '.join(recent_emotions)}. "
    
    # Create system prompt for mental health support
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
        # Fallback responses based on emotion
        fallback_responses = {
            "lonely": "I'm here with you. You're not alone. Would you like to talk about what's making you feel this way?",
            "anxious": "I hear you, and it's okay to feel anxious. Want to tell me what's on your mind?",
            "frustrated": "That sounds really challenging. I'm listening. What's been bothering you?",
            "hopeful": "That's wonderful to hear! What's bringing these positive feelings?",
            "sadness": "I'm sorry you're going through this. I'm here to listen. Want to share more?",
            "anger": "It sounds like something really upset you. I'm here if you want to talk about it.",
            "fear": "That must feel scary. You're safe here. Would it help to talk through it?",
        }
        return fallback_responses.get(emotion, "I'm here for you. How can I support you right now?")

# ---------------------------------------------------------
# HISTORY (CRASH-PROOF)
# ---------------------------------------------------------
HISTORY = Path("data/history.json")
HISTORY.parent.mkdir(exist_ok=True)

def load_history():
    try:
        if not HISTORY.exists():
            return []
        content = HISTORY.read_text(encoding="utf-8").strip()
        if not content:
            return []
        return json.loads(content)
    except:
        return []

def save(entry):
    data = load_history()
    data.append(entry)
    HISTORY.write_text(json.dumps(data[-300:], indent=2, ensure_ascii=False), encoding="utf-8")

# ---------------------------------------------------------
# ROUTES
# ---------------------------------------------------------
@app.route("/")
def home():
    return "🌿 Neon AI Backend Running (Enhanced with Gemini + Wellness Score)"

@app.route("/predict", methods=["POST"])
def predict():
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

    entry = {
        "timestamp": datetime.now().isoformat(),
        "text": text,
        "translated": translated,
        "language": lang,
        "emotion": emotion,
        "emotion_score": emo_score,
        "sentiment": sentiment,
        "sarcasm": sarcastic,
        "risk": risk
    }
    save(entry)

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
def chat():
    """Enhanced chat endpoint with Gemini AI"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    session_id = data.get("session_id", "default")
    
    if not text:
        return jsonify({"error": "Text required"}), 400

    # Analyze the user's message
    lang = detect_language(text)
    translated = translate_to_english(text)
    
    s = sentiment_model(translated)[0]
    sentiment = s["score"] if s["label"] == "POSITIVE" else -s["score"]
    
    raw_emotion, emo_score = detect_emotion(translated)
    emotion = EMOTION_MAP.get(raw_emotion.lower(), raw_emotion)
    
    risk = "elevated" if sentiment < -0.3 or emotion in ["lonely", "anxious", "frustrated", "sadness", "anger", "fear"] else "normal"
    
    # Get conversation context
    context = get_conversation_context(session_id)
    
    # Add user message to context
    add_to_context(session_id, "user", translated, emotion)
    
    # Generate response using Gemini
    ai_response = generate_gemini_response(translated, emotion, sentiment, context, risk)
    
    # Add AI response to context
    add_to_context(session_id, "assistant", ai_response)
    
    # Save to history
    entry = {
        "timestamp": datetime.now().isoformat(),
        "text": text,
        "translated": translated,
        "emotion": emotion,
        "sentiment": sentiment,
        "risk": risk,
        "ai_response": ai_response
    }
    save(entry)
    
    return jsonify({
        "response": ai_response,
        "emotion": emotion,
        "emotion_confidence": round(emo_score * 100, 2),
        "sentiment_score": sentiment,
        "risk": risk,
        "detected_language": lang
    })

@app.route("/history")
def history():
    return jsonify(load_history()[-50:])

@app.route("/wellness_score")
def wellness_score():
    """Calculate and return wellness score"""
    history_entries = load_history()
    score_data = calculate_wellness_score(history_entries)
    return jsonify(score_data)

@app.route("/quote")
def daily_quote():
    """Get a random inspirational quote"""
    quote = random.choice(MENTAL_HEALTH_QUOTES)
    return jsonify(quote)

@app.route("/clear_context/<session_id>", methods=["POST"])
def clear_context(session_id):
    """Clear conversation context for a session"""
    if session_id in conversation_contexts:
        conversation_contexts[session_id] = []
    return jsonify({"status": "Context cleared"})

# ---------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, port=5000)