# 🚀 Quick Start Guide - A2A Web Chatbot

## Get Started in 3 Minutes

### Step 1: Prerequisites ✅
Make sure you have:
- Docker Desktop running
- Python 3.8+ installed
- Google API Key (get free at https://makersuite.google.com/app/apikey)

### Step 2: Setup 🔧

```bash
# 1. Clone and navigate to the project
cd /path/to/MCP

# 2. Start Docker services
docker-compose up -d

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Create .env file with your API key
echo "GOOGLE_API_KEY=your_key_here" > .env
echo "OPENWEATHER_API_KEY=your_weather_key" >> .env
```

### Step 3: Launch 🚀

**Option A: Easy Way (Recommended)**
```bash
./start_web_app.sh
```

**Option B: Manual**
```bash
python src/web_chatbot.py
```

### Step 4: Open Browser 🌐
Navigate to: **http://localhost:5001**

---

## What You Can Do 💡

### Try These Queries:

#### 1. Team Management
```
Who is in Alpha Team?
```

#### 2. Food Preferences
```
What are the dietary restrictions of Sarah's team?
```

#### 3. Trip Planning
```
Plan a weekend trip to Paris for 4 people
```

#### 4. Analytics
```
What are the most popular destinations?
```

#### 5. Complex Multi-Agent Query
```
Get all members of Alpha Team, check their food preferences, 
and plan a 3-day trip to Goa considering their dietary restrictions
```

---

## How It Works 🧠

Your query goes through:
1. **Orchestrator** - Analyzes your request
2. **Specialized Agents** - Work in parallel:
   - 👥 **Team Agent** - Neo4j database
   - 🍽️ **Food Agent** - PostgreSQL database
   - ✈️ **Travel Agent** - Weather API & recommendations
   - 📊 **Analytics Agent** - VictoriaLogs
3. **Response** - Combined intelligent answer

---

## Features 🎯

- ✅ Beautiful gradient UI
- ✅ Real-time typing indicators
- ✅ Session management
- ✅ Mobile responsive
- ✅ Multiple concurrent users
- ✅ Secure sessions
- ✅ Error handling

---

## Troubleshooting 🔧

### "Port already in use"
```bash
# Kill existing process
lsof -ti:5001 | xargs kill -9

# Or change port in web_chatbot.py
```

### "GOOGLE_API_KEY not found"
```bash
# Make sure .env exists
ls -la .env

# Check contents
cat .env
```

### "Docker not running"
```bash
# Check Docker status
docker ps

# Restart if needed
docker-compose restart
```

### "Import errors"
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

---

## Advanced Usage 🚀

### Running Multiple Instances
```bash
# Terminal 1: Debug version (port 5000)
python src/web_app.py

# Terminal 2: User version (port 5001)
python src/web_chatbot.py

# Terminal 3: CLI version
python src/a2a_chatbot.py
```

### Custom Configuration
Edit `src/web_chatbot.py`:
```python
# Change port
app.run(host='0.0.0.0', port=YOUR_PORT, debug=True)

# Disable debug mode for production
app.run(host='0.0.0.0', port=5001, debug=False)
```

---

## Production Deployment 🏭

### Using Gunicorn (Recommended)
```bash
# Install Gunicorn
pip install gunicorn

# Run with 4 workers
gunicorn -w 4 -b 0.0.0.0:5001 src.web_chatbot:app

# With async workers
gunicorn -k gevent -w 4 -b 0.0.0.0:5001 src.web_chatbot:app
```

### Environment Variables for Production
```bash
# .env
GOOGLE_API_KEY=your_production_key
OPENWEATHER_API_KEY=your_weather_key
FLASK_ENV=production
SECRET_KEY=your_secret_key_here
```

---

## Architecture Overview 📐

```
┌─────────────────┐
│   User Browser  │
└────────┬────────┘
         │ HTTP
┌────────▼────────┐
│  Flask Server   │ (Port 5001)
│ (web_chatbot)   │
└────────┬────────┘
         │
┌────────▼────────┐
│ ChatbotManager  │
│ (a2a_chatbot_   │
│     core)       │
└────────┬────────┘
         │
    ┌────┴────┬────────┬────────┐
    │         │        │        │
┌───▼──┐  ┌──▼──┐  ┌──▼──┐  ┌──▼──┐
│ Team │  │Food │  │Travel│ │Analyt│
│Agent │  │Agent│  │Agent │ │Agent │
└──────┘  └─────┘  └──────┘ └──────┘
```

---

## Files Created 📁

New files for the web application:
- `src/web_chatbot.py` - Flask application
- `src/a2a_chatbot_core.py` - Core chatbot logic
- `templates/chatbot.html` - Chat UI
- `start_web_app.sh` - Startup script
- `WEB_APP_README.md` - Detailed docs
- `WEB_APP_IMPLEMENTATION.md` - Technical details
- `APP_COMPARISON.md` - Compare both web apps

---

## Next Steps 📚

1. **Read the docs**: `WEB_APP_README.md`
2. **Understand architecture**: `WEB_APP_IMPLEMENTATION.md`
3. **Compare versions**: `APP_COMPARISON.md`
4. **Main README**: `README.md`

---

## Support 💬

- Check logs: Look at terminal output for errors
- Read docs: Complete guides in repository
- Test CLI: Try `python src/a2a_chatbot.py` first
- Verify services: `docker-compose ps`

---

## Success Checklist ✅

- [ ] Docker running (`docker ps`)
- [ ] Databases started (`docker-compose ps`)
- [ ] Python dependencies installed (`pip list`)
- [ ] .env file created with API keys
- [ ] Web server running (`python src/web_chatbot.py`)
- [ ] Browser open to `http://localhost:5001`
- [ ] First query tested successfully

---

**You're all set! Start chatting and planning amazing trips! 🎉**
