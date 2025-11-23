"""
Scraper Scheduler Module

This module handles the scheduling and orchestration of the web scraping process.
It coordinates crawling, parsing, and data pushing to the backend API.
"""

import asyncio
import logging
import json
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta
import aiohttp
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from crawler import WebCrawler
from parser import DataParser
from config import load_config, ScraperConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ScraperScheduler:
    """
    Main scheduler class that orchestrates the entire scraping process
    """
    
    def __init__(self, config: ScraperConfig = None):
        self.config = config or load_config()
        self.scheduler = AsyncIOScheduler()
        self.parser = DataParser()
        self.session: aiohttp.ClientSession = None
        self.is_running = False
        
    async def start(self):
        """Start the scheduler and HTTP session"""
        logger.info("Starting Scraper Scheduler...")
        
        # Create HTTP session for API calls
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=60)
        )
        
        # Schedule the scraping job
        self.scheduler.add_job(
            func=self.run_scraping_cycle,
            trigger=IntervalTrigger(minutes=self.config.schedule_minutes),
            id='scraping_job',
            name='Periodic Scraping Job',
            max_instances=1,  # Prevent overlapping executions
            coalesce=True     # Merge pending executions
        )
        
        self.scheduler.start()
        self.is_running = True
        
        logger.info(f"Scheduler started - running every {self.config.schedule_minutes} minutes")
        
        # Run initial scrape
        await self.run_scraping_cycle()
        
    async def stop(self):
        """Stop the scheduler and cleanup resources"""
        logger.info("Stopping Scraper Scheduler...")
        
        if self.scheduler.running:
            self.scheduler.shutdown(wait=True)
            
        if self.session:
            await self.session.close()
            
        self.is_running = False
        logger.info("Scheduler stopped")
        
    async def run_scraping_cycle(self):
        """Execute a complete scraping cycle"""
        cycle_start = time.time()
        logger.info("=== Starting Scraping Cycle ===")
        
        try:
            total_items = 0
            
            # Process each target URL
            for url in self.config.target_urls:
                logger.info(f"Processing target URL: {url}")
                
                # Scrape the URL
                items = await self.scrape_url(url)
                
                if items:
                    # Push items to backend
                    success_count = await self.push_items_to_backend(items)
                    total_items += success_count
                    logger.info(f"Successfully processed {success_count} items from {url}")
                else:
                    logger.warning(f"No items found for {url}")
                    
            cycle_duration = time.time() - cycle_start
            logger.info(f"=== Scraping Cycle Complete ===")
            logger.info(f"Total items processed: {total_items}")
            logger.info(f"Cycle duration: {cycle_duration:.2f} seconds")
            
        except Exception as e:
            logger.error(f"Error in scraping cycle: {e}")
            
    async def scrape_url(self, url: str) -> List[Dict[str, Any]]:
        """
        Scrape a single URL and return parsed items
        
        Args:
            url: The URL to scrape
            
        Returns:
            List of parsed items
        """
        items = []
        
        try:
            async with WebCrawler(self.config) as crawler:
                # Discover pagination URLs
                urls_to_crawl = await crawler.discover_pagination_urls(url)
                logger.info(f"Found {len(urls_to_crawl)} pages to crawl")
                
                # Crawl all pages
                crawl_results = await crawler.crawl_multiple_pages(urls_to_crawl)
                
                # Parse each page
                for result in crawl_results:
                    if 'html' in result and result['html']:
                        page_items = self.parser.parse_page(result['html'], result['url'])
                        
                        # Add metadata to each item
                        for item in page_items:
                            item['scraped_at'] = datetime.now().isoformat()
                            item['source_url'] = result['url']
                            
                        items.extend(page_items)
                        logger.info(f"Parsed {len(page_items)} items from {result['url']}")
                    else:
                        logger.warning(f"No HTML content for {result.get('url', 'unknown')}")
                        
                # Apply cleaning rules
                items = self.parser.apply_cleaning_rules(items)
                
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            
        return items
        
    async def push_items_to_backend(self, items: List[Dict[str, Any]]) -> int:
        """
        Push scraped items to the backend API
        
        Args:
            items: List of items to push
            
        Returns:
            Number of successfully pushed items
        """
        if not items:
            return 0
            
        success_count = 0
        batch_size = 10  # Process in batches to avoid overwhelming the API
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            
            try:
                # Push batch to backend
                push_url = f"{self.config.backend_api_url}{self.config.push_endpoint}"
                
                payload = {
                    'items': batch,
                    'timestamp': datetime.now().isoformat(),
                    'source': 'scraper'
                }
                
                async with self.session.post(
                    push_url,
                    json=payload,
                    headers={'Content-Type': 'application/json'}
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        batch_success = result.get('processed_count', len(batch))
                        success_count += batch_success
                        logger.info(f"Successfully pushed batch {i//batch_size + 1}: {batch_success} items")
                    else:
                        error_text = await response.text()
                        logger.error(f"Backend API error {response.status}: {error_text}")
                        
            except Exception as e:
                logger.error(f"Error pushing batch to backend: {e}")
                
            # Small delay between batches
            if i + batch_size < len(items):
                await asyncio.sleep(0.5)
                
        return success_count
        
    async def run_once(self):
        """Run the scraping process once (for testing/manual execution)"""
        logger.info("Running single scraping cycle...")
        await self.run_scraping_cycle()
        
    def get_status(self) -> Dict[str, Any]:
        """Get current scheduler status"""
        next_run = None
        if self.scheduler.running:
            jobs = self.scheduler.get_jobs()
            if jobs:
                next_run = jobs[0].next_run_time.isoformat() if jobs[0].next_run_time else None
                
        return {
            'is_running': self.is_running,
            'scheduler_running': self.scheduler.running,
            'next_run': next_run,
            'target_urls': self.config.target_urls,
            'schedule_minutes': self.config.schedule_minutes
        }


async def main():
    """Main entry point for the scraper scheduler"""
    config = load_config()
    scheduler = ScraperScheduler(config)
    
    try:
        await scheduler.start()
        
        # Keep the scheduler running
        while True:
            await asyncio.sleep(10)
            
            # Print status every 5 minutes
            if int(time.time()) % 300 == 0:
                status = scheduler.get_status()
                logger.info(f"Scheduler Status: {json.dumps(status, indent=2)}")
                
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    finally:
        await scheduler.stop()


if __name__ == "__main__":
    asyncio.run(main())