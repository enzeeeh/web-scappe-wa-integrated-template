#!/bin/bash
set -e

echo "🔧 Generic Web Scraper - Development Setup"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    echo "   Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    echo "   Visit: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"

# Create .env file from example if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created!"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env file with your configuration:"
    echo "   • Set your Twilio credentials for WhatsApp notifications"
    echo "   • Configure target URLs for scraping"
    echo "   • Update database credentials if needed"
    echo ""
fi

# Create necessary directories
echo "📁 Creating project directories..."
mkdir -p deployment/ssl
mkdir -p logs
mkdir -p data/postgres
mkdir -p data/redis

# Set permissions for shell scripts
echo "🔐 Setting script permissions..."
chmod +x deployment/start.sh
chmod +x deployment/stop.sh
chmod +x deployment/dev-setup.sh

echo ""
echo "🎯 Development Setup Complete!"
echo ""
echo "📋 Next Steps:"
echo "   1. Edit .env file with your configuration"
echo "   2. Run: ./deployment/start.sh"
echo "   3. Visit: http://localhost:3000"
echo ""
echo "🔧 Development Commands:"
echo "   • Start system:    ./deployment/start.sh"
echo "   • Stop system:     ./deployment/stop.sh"
echo "   • View logs:       docker-compose logs -f"
echo "   • Restart service: docker-compose restart [service_name]"
echo ""
echo "🌐 URLs (after starting):"
echo "   • Dashboard:    http://localhost:3000"
echo "   • API:          http://localhost:8000"
echo "   • API Docs:     http://localhost:8000/docs"
echo ""

# Check if port 3000 and 8000 are available
if lsof -Pi :3000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  Port 3000 is already in use. You may need to stop other services."
fi

if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  Port 8000 is already in use. You may need to stop other services."
fi

echo "✨ Ready to start development!"