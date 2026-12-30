# 🌿 Neon AI Mental Health Companion - Enhanced Version

## 📋 Overview
This is an enhanced version of your mental health companion with:
- ✅ **Voice Input** using Web Speech API (both analyze & conversation modes)
- ✅ **Google Gemini AI** for natural, empathetic conversations
- ✅ **Enhanced Emotion Detection** from voice transcriptions
- ✅ **Real-time Sentiment Analysis & Graphs**
- ✅ **Multi-language Support**
- ✅ **Conversation Context Management**

---

## 🚀 Setup Instructions

### 1. Backend Setup (Flask)

#### Install Python Dependencies
```bash
cd backend
pip install -r requirements.txt
```

#### Set up Gemini API Key
**Option A: Environment Variable (Recommended)**
```bash
# Windows
set GEMINI_API_KEY=your_api_key_here

# macOS/Linux
export GEMINI_API_KEY=your_api_key_here
```

**Option B: Direct in Code**
Edit `app.py` line 21:
```python
GEMINI_API_KEY = "your_actual_api_key_here"
```

#### Get Your Gemini API Key
1. Go to https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key

#### Run Flask Backend
```bash
python app.py
```
Backend will run on `http://localhost:5000`

---

### 2. Frontend Setup (React)

#### Install Node Dependencies
```bash
cd frontend
npm install react react-dom chart.js react-chartjs-2
```

#### Run React App
```bash
npm start
```
Frontend will run on `http://localhost:3000`

---

## 🎤 Voice Input Feature

### How It Works
- Click the **🎤 Voice** button to start recording
- Speak naturally about your feelings
- Click again to stop (or it will auto-stop after pause)
- Your speech is converted to text automatically
- Works in **both Analyze and Conversation modes**

### Browser Compatibility
- ✅ Chrome (Desktop & Mobile)
- ✅ Edge
- ✅ Safari (iOS 14.5+)
- ❌ Firefox (limited support)

### Troubleshooting Voice Input
If voice doesn't work:
1. Check microphone permissions in browser settings
2. Use HTTPS or localhost (required for mic access)
3. Try Chrome/Edge if using Firefox

---

## 🤖 Gemini AI Integration

### Features
- **Context-Aware Conversations**: Remembers last 10 messages
- **Empathetic Responses**: Validates emotions and provides support
- **Risk Detection**: Flags elevated risk and suggests professional help
- **Natural Language**: Feels like talking to a caring friend

### How It Works
1. User message analyzed for emotion & sentiment
2. Context from previous messages included
3. Gemini generates personalized empathetic response
4. Response considers user's emotional state and risk level

---

## 📊 Key Features

### Analyze Mode
1. Type or speak your feelings
2. Get instant emotion analysis
3. View sentiment score (-1 to +1)
4. Receive personalized wellness suggestions
5. See risk level assessment

### Conversation Mode
1. Chat naturally with AI companion
2. Voice or text input supported
3. AI remembers conversation context
4. Empathetic, human-like responses
5. Real-time emotion detection
6. Crisis support recommendations

### Sentiment Graph
- Visualizes emotional trends over time
- Shows last 20 entries
- Color-coded for easy reading
- Updates in real-time

---

## 🛡️ Safety Features

### Risk Detection
- **Normal**: Positive or neutral emotions
- **Elevated**: Negative emotions (lonely, anxious, frustrated, sad, angry, fearful)

### Crisis Support
- Elevated risk triggers supportive messages
- Encourages professional help when needed
- Provides gentle, non-judgmental support

---

## 🗂️ Project Structure

```
neon-ai-mental-health/
├── backend/
│   ├── app.py              # Enhanced Flask backend
│   ├── requirements.txt    # Python dependencies
│   └── data/
│       └── history.json    # Conversation history
│
├── frontend/
│   ├── src/
│   │   └── App.js         # Enhanced React frontend
│   ├── package.json
│   └── public/
│
└── README.md

### Technical Stack
- **Frontend**: React.js, Chart.js, Web Speech API
- **Backend**: Flask, Python
- **AI Models**: 
  - Emotion: `j-hartmann/emotion-english-distilroberta-base`
  - Sentiment: `distilbert-base-uncased-finetuned-sst-2-english`
  - Irony: `cardiffnlp/twitter-roberta-base-irony`
  - Conversation: Google Gemini 1.5 Flash
- **APIs**: Google Gemini API, Web Speech API

### Key Features to Highlight
1. Real-time voice emotion detection
2. Multi-modal input (text + voice)
3. Context-aware AI conversations
4. Mental health risk assessment
5. Multi-language support
6. Sentiment visualization
7. Privacy-focused design

### Innovation Points
- Integration of multiple AI models
- Voice-to-emotion pipeline
- Contextual conversation management
- Real-time sentiment tracking
- Empathetic AI responses

---

## 🔐 Privacy & Ethics

- Conversations stored locally only
- No data sent to third parties (except Gemini API for responses)
- Users informed app is not medical advice
- Crisis situations flagged for professional help
- Transparent about AI capabilities

---

## 🎯 Future Enhancements

1. **User Authentication** - Save history per user
2. **Export Reports** - Download sentiment analysis
3. **Mood Journal** - Daily mood tracking
4. **Breathing Exercises** - Guided meditation
5. **Resource Links** - Mental health hotlines
6. **Offline Mode** - Basic features without internet


## 🔒 Privacy & Ethics

### Data Protection
- Each user's data completely isolated
- No data sharing between users
- Passwords never stored in plain text
- Local database (no cloud)

### Compliance
- Suitable for academic/educational use
- Clear user consent (signup)
- Right to delete (account deletion possible)
- Data minimization (only essential fields)

---
---
