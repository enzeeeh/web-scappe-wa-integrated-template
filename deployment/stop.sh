#!/bin/bash
set -e

echo "🛑 Stopping Generic Web Scraper System..."

# Stop all services
docker-compose down

# Optional: Remove volumes (data will be lost!)
if [ "$1" = "--remove-data" ]; then
    echo "⚠️  Removing all data volumes..."
    read -p "Are you sure? This will delete all data! (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker-compose down -v
        echo "🗑️  All data removed!"
    else
        echo "📋 Data volumes preserved."
    fi
fi

# Optional: Remove images
if [ "$1" = "--remove-images" ]; then
    echo "🗑️  Removing Docker images..."
    docker-compose down --rmi all
fi

echo "✅ System stopped successfully!"