# Generic Web Scraping System

A comprehensive, production-ready web scraping system with intelligent filtering, real-time WhatsApp notifications, and a modern React interface. Built with modularity and scalability in mind.

## 🎯 Overview

This system provides a complete end-to-end solution for web scraping with automated filtering and notifications:

- **🕷️ Intelligent Scraper**: Playwright-based scraper with configurable selectors
- **🔧 Backend API**: FastAPI with PostgreSQL, advanced filtering, and WhatsApp integration  
- **🎨 Modern UI**: Next.js TypeScript interface with real-time updates
- **🐳 Containerized**: Full Docker deployment with production configurations
- **🔔 Notifications**: Twilio WhatsApp integration with custom message templates
- **⚡ Real-time**: Live filter matching and instant notifications

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Scraper       │    │   Backend API   │    │   React UI      │
│                 │    │                 │    │                 │
│ • Playwright    │───▶│ • FastAPI       │◄───│ • Next.js       │
│ • Configurable  │    │ • PostgreSQL    │    │ • TypeScript    │
│ • Scheduled     │    │ • Filter Engine │    │ • Tailwind CSS  │
│ • Multi-site    │    │ • WhatsApp API  │    │ • Real-time UI  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   WhatsApp      │
                       │   Notifications │
                       │                 │
                       │ • Twilio API    │
                       │ • Custom Msgs   │
                       │ • Rate Limiting │
                       └─────────────────┘
```

## 🚀 Features

### Core Features
- ✅ **Generic Data Pipeline**: Easily adaptable to any website
- ✅ **Advanced Filtering**: Support for exact, range, list, regex, and contains operators
- ✅ **Real-time Notifications**: Instant WhatsApp alerts via Twilio
- ✅ **Scalable Architecture**: Microservices with Docker containers
- ✅ **Production Ready**: Comprehensive logging, error handling, health checks

### Filter Engine
- **Exact Match**: Find items with specific values
- **Range Matching**: Price ranges, date ranges
- **List Matching**: Match against multiple possible values
- **Text Search**: Contains and regex pattern matching
- **Logical Operators**: Combine rules with AND/OR logic
- **Case Sensitivity**: Configurable string comparisons

### Notification System
- **WhatsApp Integration**: Professional WhatsApp Business API via Twilio
- **Custom Templates**: Rich message formatting with item details
- **Rate Limiting**: Prevent spam with intelligent throttling
- **Delivery Status**: Track notification success/failure
- **Queue Management**: Reliable message delivery with retries

## 📋 Quick Start

### Prerequisites
- Docker and Docker Compose
- Twilio account (for WhatsApp notifications)
- Basic understanding of web scraping concepts

### 1. Setup
```bash
# Clone and setup
git clone <repository>
cd data-entry-project

# Run setup script (creates .env file and directories)
./deployment/dev-setup.sh

# Edit configuration
nano .env
```

### 2. Configure Environment
Edit `.env` file with your settings:
```env
# Twilio WhatsApp Setup
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886

# Target Websites
TARGET_URLS=["https://example.com/products"]
SCRAPER_SCHEDULE_MINUTES=30
```

### 3. Start System
```bash
# Start all services
./deployment/start.sh

# Or with Nginx reverse proxy
./deployment/start.sh --with-nginx
```

### 4. Access Interfaces
- **Dashboard**: http://localhost:3000
- **Filter Settings**: http://localhost:3000/settings  
- **API Documentation**: http://localhost:8000/docs
- **Health Status**: http://localhost:8000/health

## 🔧 Customization Guide

### Adapt for New Website

1. **Update Selectors** (`scraper/config.py`):
```python
SELECTORS = {
    "item_container": ".product-card",  # Main item selector
    "title": "h2.product-title",        # Product title
    "price": ".price-display",          # Price element
    "category": ".category-tag",        # Category
    # ... customize for your site
}
```

2. **Configure Data Fields** (`backend/models.py`):
```python
class ItemBase(BaseModel):
    title: Optional[str] = None
    price: Optional[float] = None
    # Add custom fields for your data
    brand: Optional[str] = None
    condition: Optional[str] = None
```

3. **Update UI Labels** (`ui/src/components/`):
Modify React components to display your custom fields

4. **Set Target URLs** (`.env`):
```env
TARGET_URLS=["https://your-site.com/category1", "https://your-site.com/category2"]
```

### Filter Examples

**Price Range Filter**:
```json
{
  "rules": [
    {
      "field": "price",
      "operator": "range", 
      "value": [100, 500]
    }
  ],
  "logic": "AND"
}
```

**Text Search Filter**:
```json
{
  "rules": [
    {
      "field": "title",
      "operator": "contains",
      "value": "iPhone",
      "case_sensitive": false
    }
  ],
  "logic": "AND"  
}
```

**Multi-Condition Filter**:
```json
{
  "rules": [
    {
      "field": "category", 
      "operator": "in",
      "value": ["Electronics", "Computers"]
    },
    {
      "field": "price",
      "operator": "lte", 
      "value": 1000
    }
  ],
  "logic": "AND"
}
```

## 📚 API Documentation

### Key Endpoints

**Items Management**:
- `GET /items` - List items with filtering/pagination
- `GET /items/{id}` - Get specific item
- `DELETE /items/{id}` - Delete item

**Filter Management**:
- `GET /filters` - List user filters  
- `POST /filters` - Create new filter
- `PUT /filters/{id}` - Update filter
- `DELETE /filters/{id}` - Delete filter
- `POST /filters/test` - Test filter against items

**Scraper Integration**:
- `POST /scraper/push` - Receive scraped data (used by scraper)

**System Status**:
- `GET /health` - Health check
- `GET /status` - System statistics
- `GET /notifications/status` - Notification system status

## 🔧 Development

### Local Development Setup
```bash
# Backend only
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend only  
cd ui
npm install
npm run dev

# Scraper only
cd scraper
pip install -r requirements.txt
python main.py
```

### Project Structure
```
data-entry-project/
├── scraper/           # Web scraping module
│   ├── crawler.py     # Playwright web crawler
│   ├── parser.py      # HTML parsing and data extraction
│   ├── scheduler.py   # Job scheduling and orchestration
│   ├── config.py      # Configuration and selectors
│   └── main.py        # Entry point
├── backend/           # FastAPI backend
│   ├── main.py        # FastAPI application
│   ├── models.py      # Pydantic data models
│   ├── database.py    # SQLAlchemy setup and models
│   ├── crud.py        # Database operations
│   ├── filters_engine.py  # Advanced filter matching
│   ├── notifier.py    # WhatsApp notification service
│   └── settings.py    # Configuration management
├── ui/                # Next.js React frontend
│   ├── src/app/       # Next.js 13+ app directory
│   ├── src/components/# React components
│   ├── src/lib/       # Utilities and API client
│   └── src/types/     # TypeScript type definitions
├── deployment/        # Docker and deployment files
│   ├── nginx.conf     # Nginx reverse proxy config
│   ├── start.sh       # Deployment start script
│   └── *.dockerfile   # Container definitions
└── docker-compose.yml # Service orchestration
```

## 🐳 Deployment

### Docker Compose Services
- **database**: PostgreSQL with initialization
- **redis**: Redis for caching (optional)
- **backend**: FastAPI application server
- **scraper**: Scheduled scraping service  
- **ui**: Next.js React application
- **nginx**: Reverse proxy (optional)

### Production Deployment
```bash
# Use production environment
cp deployment/.env.production .env

# Edit production settings
nano .env

# Deploy with production compose
docker-compose -f docker-compose.prod.yml up -d
```

### Scaling
```bash
# Scale scraper instances
docker-compose up -d --scale scraper=3

# Scale backend instances  
docker-compose up -d --scale backend=2
```

## 📊 Monitoring

### Health Checks
- **Backend**: `/health` endpoint with database connectivity
- **Database**: PostgreSQL health checks in Docker
- **Redis**: Redis ping health checks

### Logging
- Structured logging with configurable levels
- Container logs accessible via `docker-compose logs`
- Centralized logging ready for ELK/monitoring stack

### Metrics
- System status endpoint with key metrics
- Database statistics (items, filters, matches)
- Notification delivery success rates

## 🔒 Security

### Production Security Features
- CORS protection with configurable origins
- Rate limiting on API endpoints  
- Input validation with Pydantic
- SQL injection protection with SQLAlchemy ORM
- Secure password handling with hashing
- HTTPS/SSL ready with Nginx configuration

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality  
4. Submit a pull request with detailed description

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

### Common Issues
- **Port conflicts**: Change ports in `.env` file
- **Database connection**: Ensure PostgreSQL is running
- **WhatsApp not working**: Verify Twilio credentials
- **Scraper not finding items**: Check selectors in `config.py`

### Getting Help
1. Check logs: `docker-compose logs [service_name]`  
2. Verify configuration in `.env` file
3. Test individual components in development mode
4. Review API documentation at `/docs` endpoint

---

## 🎉 Ready to Start?

1. **Setup**: `./deployment/dev-setup.sh`
2. **Configure**: Edit `.env` with your settings  
3. **Launch**: `./deployment/start.sh`
4. **Create Filters**: Visit http://localhost:3000/settings
5. **Monitor**: Check http://localhost:3000 for results

**Happy Scraping! 🕷️✨**