"""
Scraper Configuration Module

This module contains all configuration settings for the web scraper system.
Modify this file to adapt the scraper for different websites.
"""

import os
import json
from typing import List, Dict, Any
from dataclasses import dataclass


@dataclass
class ScraperConfig:
    """Configuration settings for the web scraper"""
    
    # Target website configuration
    target_urls: List[str]
    max_pages: int = 10
    delay_between_requests: int = 1
    
    # Browser configuration
    headless: bool = True
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    timeout: int = 30000
    
    # Schedule configuration
    schedule_minutes: int = 30
    
    # Backend API configuration
    backend_api_url: str = "http://localhost:8000"
    push_endpoint: str = "/scraper/push"
    
    # Output configuration
    output_format: str = "json"
    save_raw_html: bool = False


def load_config() -> ScraperConfig:
    """Load configuration from environment variables"""
    
    # Parse target URLs from environment
    urls_str = os.getenv('TARGET_URLS', '["https://example.com"]')
    target_urls = json.loads(urls_str)
    
    return ScraperConfig(
        target_urls=target_urls,
        max_pages=int(os.getenv('MAX_PAGES', '10')),
        delay_between_requests=int(os.getenv('DELAY_BETWEEN_REQUESTS', '1')),
        headless=os.getenv('SCRAPER_HEADLESS', 'true').lower() == 'true',
        user_agent=os.getenv('SCRAPER_USER_AGENT', 
                           "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"),
        timeout=int(os.getenv('SCRAPER_TIMEOUT', '30000')),
        schedule_minutes=int(os.getenv('SCRAPER_SCHEDULE_MINUTES', '30')),
        backend_api_url=os.getenv('BACKEND_API_URL', 'http://localhost:8000'),
        save_raw_html=os.getenv('SAVE_RAW_HTML', 'false').lower() == 'true'
    )


# Website-specific selectors - CUSTOMIZE THIS FOR YOUR TARGET SITE
SELECTORS = {
    # Generic selectors that work on many e-commerce sites
    # Modify these for your specific target website
    "item_container": ".item, .product, .listing, article",
    "title": "h1, h2, h3, .title, .name, .item-title",
    "price": ".price, .cost, .amount, [class*='price']",
    "category": ".category, .cat, .type, [class*='category']",
    "url": "a[href]",
    "description": ".description, .desc, .summary, p",
    "image": "img[src]",
    "date": ".date, .posted, .created, time",
    
    # Pagination
    "next_page": ".next, .pagination-next, a[rel='next']",
    "page_numbers": ".pagination a, .page-numbers a"
}

# Field mappings - maps scraped data to database fields
FIELD_MAPPINGS = {
    "title": "title",
    "price": "price", 
    "category": "category",
    "url": "url",
    "description": "description",
    "image_url": "image_url",
    "date_posted": "date_posted"
}

# Data cleaning rules
CLEANING_RULES = {
    "price": {
        "remove_chars": ["$", "€", "£", ",", " "],
        "convert_to": "float"
    },
    "title": {
        "max_length": 200,
        "strip": True
    },
    "category": {
        "lowercase": True,
        "strip": True
    }
}