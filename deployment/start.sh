#!/bin/bash
set -e

echo "🚀 Starting Generic Web Scraper System..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "✅ Please edit .env file with your configuration before continuing."
    exit 1
fi

echo "📋 Loading environment variables..."
source .env

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p deployment/ssl
mkdir -p logs

# Build and start services
echo "🏗️  Building Docker images..."
docker-compose build

echo "🗄️  Starting database..."
docker-compose up -d database redis

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
until docker-compose exec -T database pg_isready -U ${DATABASE_USER:-user}; do
    echo "Database is unavailable - sleeping"
    sleep 2
done
echo "✅ Database is ready!"

# Start backend
echo "🔧 Starting backend API..."
docker-compose up -d backend

# Wait for backend to be ready
echo "⏳ Waiting for backend to be ready..."
until curl -f http://localhost:${BACKEND_PORT:-8000}/health; do
    echo "Backend is unavailable - sleeping"
    sleep 2
done
echo "✅ Backend is ready!"

# Start remaining services
echo "🎨 Starting UI and scraper..."
docker-compose up -d ui scraper

# Optional: Start nginx
if [ "$1" = "--with-nginx" ]; then
    echo "🌐 Starting Nginx reverse proxy..."
    docker-compose up -d nginx
fi

echo ""
echo "🎉 System is now running!"
echo ""
echo "📊 Services:"
echo "  • Database:  localhost:${DATABASE_PORT:-5432}"
echo "  • Backend:   http://localhost:${BACKEND_PORT:-8000}"
echo "  • UI:        http://localhost:${UI_PORT:-3000}"
echo "  • Redis:     localhost:${REDIS_PORT:-6379}"

if [ "$1" = "--with-nginx" ]; then
    echo "  • Nginx:     http://localhost:80"
fi

echo ""
echo "🔗 Quick Links:"
echo "  • Dashboard: http://localhost:${UI_PORT:-3000}"
echo "  • Settings:  http://localhost:${UI_PORT:-3000}/settings"
echo "  • API Docs:  http://localhost:${BACKEND_PORT:-8000}/docs"
echo "  • Health:    http://localhost:${BACKEND_PORT:-8000}/health"
echo ""
echo "📝 View logs: docker-compose logs -f [service_name]"
echo "🛑 Stop all:  docker-compose down"
echo ""

# Show container status
echo "📋 Container Status:"
docker-compose ps