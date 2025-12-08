#!/bin/bash

# A2A Chatbot Web Application Startup Script

echo "=================================="
echo "A2A Chatbot Web Application"
echo "=================================="
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please create a .env file with your GOOGLE_API_KEY"
    echo ""
    echo "Example:"
    echo "GOOGLE_API_KEY=your_api_key_here"
    echo "OPENWEATHER_API_KEY=your_weather_api_key_here"
    exit 1
fi

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running!"
    echo "Please start Docker Desktop and try again."
    exit 1
fi

# Check if docker-compose services are running
echo "📦 Checking Docker services..."
if ! docker-compose ps | grep -q "Up"; then
    echo "⚠️  Docker services not running. Starting them now..."
    docker-compose up -d
    echo "✅ Docker services started"
else
    echo "✅ Docker services are running"
fi

echo ""
echo "🚀 Starting A2A Chatbot Web Application..."
echo ""
echo "Available at:"
echo "  🌐 http://localhost:5001"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""
echo "=================================="
echo ""

# Start the Flask application
python src/web_chatbot.py
