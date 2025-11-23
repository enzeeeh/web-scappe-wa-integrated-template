"""
Web Crawler Module

This module handles the web crawling functionality using Playwright.
It fetches raw HTML content from target websites with proper browser automation.
"""

import asyncio
import logging
from typing import List, Optional, Dict, Any
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
import time
from urllib.parse import urljoin, urlparse
import json

from config import ScraperConfig, load_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WebCrawler:
    """
    Web crawler using Playwright for dynamic content extraction
    """
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or load_config()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.start_browser()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close_browser()
        
    async def start_browser(self):
        """Initialize the Playwright browser"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.config.headless,
                args=[
                    '--no-sandbox',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                ]
            )
            
            # Create browser context with realistic settings
            self.context = await self.browser.new_context(
                user_agent=self.config.user_agent,
                viewport={'width': 1920, 'height': 1080},
                extra_http_headers={
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
                }
            )
            
            logger.info("Browser started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise
            
    async def close_browser(self):
        """Close the browser and cleanup"""
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if hasattr(self, 'playwright'):
                await self.playwright.stop()
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
            
    async def crawl_page(self, url: str) -> Dict[str, Any]:
        """
        Crawl a single page and return the HTML content
        
        Args:
            url: The URL to crawl
            
        Returns:
            Dictionary containing page data
        """
        if not self.context:
            await self.start_browser()
            
        page = await self.context.new_page()
        
        try:
            # Navigate to page
            logger.info(f"Crawling: {url}")
            response = await page.goto(
                url,
                wait_until='networkidle',
                timeout=self.config.timeout
            )
            
            if response and response.status >= 400:
                logger.warning(f"HTTP {response.status} for {url}")
            
            # Wait for content to load
            await page.wait_for_load_state('networkidle')
            
            # Get page content
            html_content = await page.content()
            page_title = await page.title()
            
            # Extract some metadata
            page_data = {
                'url': url,
                'title': page_title,
                'html': html_content,
                'status_code': response.status if response else 200,
                'timestamp': time.time(),
                'page_size': len(html_content)
            }
            
            logger.info(f"Successfully crawled: {url} ({len(html_content)} bytes)")
            return page_data
            
        except Exception as e:
            logger.error(f"Error crawling {url}: {e}")
            return {
                'url': url,
                'error': str(e),
                'timestamp': time.time(),
                'html': '',
                'status_code': 0
            }
        finally:
            await page.close()
            
    async def crawl_multiple_pages(self, urls: List[str]) -> List[Dict[str, Any]]:
        """
        Crawl multiple pages with delays between requests
        
        Args:
            urls: List of URLs to crawl
            
        Returns:
            List of page data dictionaries
        """
        results = []
        
        for i, url in enumerate(urls):
            try:
                page_data = await self.crawl_page(url)
                results.append(page_data)
                
                # Add delay between requests (except for last request)
                if i < len(urls) - 1 and self.config.delay_between_requests > 0:
                    await asyncio.sleep(self.config.delay_between_requests)
                    
            except Exception as e:
                logger.error(f"Failed to crawl {url}: {e}")
                results.append({
                    'url': url,
                    'error': str(e),
                    'timestamp': time.time()
                })
                
        return results
        
    async def discover_pagination_urls(self, base_url: str) -> List[str]:
        """
        Discover pagination URLs on a listing page
        
        Args:
            base_url: The base URL to start from
            
        Returns:
            List of discovered URLs
        """
        if not self.context:
            await self.start_browser()
            
        page = await self.context.new_page()
        urls = [base_url]
        
        try:
            await page.goto(base_url, wait_until='networkidle')
            
            # Look for pagination links
            pagination_selectors = [
                '.pagination a',
                '.page-numbers a', 
                'a[rel="next"]',
                '.next-page',
                '.pager a'
            ]
            
            for selector in pagination_selectors:
                try:
                    links = await page.query_selector_all(selector)
                    for link in links:
                        href = await link.get_attribute('href')
                        if href:
                            full_url = urljoin(base_url, href)
                            if full_url not in urls and self._is_valid_pagination_url(full_url, base_url):
                                urls.append(full_url)
                except Exception as e:
                    logger.debug(f"Pagination selector {selector} failed: {e}")
                    
            # Limit to max_pages
            urls = urls[:self.config.max_pages]
            logger.info(f"Discovered {len(urls)} URLs for crawling")
            
        except Exception as e:
            logger.error(f"Error discovering pagination URLs: {e}")
        finally:
            await page.close()
            
        return urls
        
    def _is_valid_pagination_url(self, url: str, base_url: str) -> bool:
        """Check if a URL is a valid pagination URL"""
        try:
            base_domain = urlparse(base_url).netloc
            url_domain = urlparse(url).netloc
            return base_domain == url_domain and url != base_url
        except:
            return False


async def main():
    """Test the crawler functionality"""
    config = load_config()
    
    async with WebCrawler(config) as crawler:
        # Test crawling the configured URLs
        for base_url in config.target_urls:
            logger.info(f"Starting crawl for: {base_url}")
            
            # Discover pagination URLs
            urls = await crawler.discover_pagination_urls(base_url)
            
            # Crawl all discovered pages
            results = await crawler.crawl_multiple_pages(urls)
            
            logger.info(f"Crawled {len(results)} pages")
            
            # Save results for debugging
            with open(f'crawl_results_{int(time.time())}.json', 'w') as f:
                json.dump([{k: v for k, v in result.items() if k != 'html'} for result in results], f, indent=2)


if __name__ == "__main__":
    asyncio.run(main())