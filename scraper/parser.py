"""
Data Parser Module

This module extracts structured data from raw HTML content.
Customize the parsing logic here for different websites.
"""

import logging
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
import re
import json
from datetime import datetime
from urllib.parse import urljoin

from config import SELECTORS, FIELD_MAPPINGS, CLEANING_RULES

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataParser:
    """
    HTML parser for extracting structured data from web pages
    """
    
    def __init__(self):
        self.selectors = SELECTORS
        self.field_mappings = FIELD_MAPPINGS
        self.cleaning_rules = CLEANING_RULES
        
    def parse_page(self, html_content: str, base_url: str) -> List[Dict[str, Any]]:
        """
        Parse HTML content and extract structured data
        
        Args:
            html_content: Raw HTML content
            base_url: Base URL for resolving relative links
            
        Returns:
            List of extracted items as dictionaries
        """
        if not html_content:
            logger.warning("Empty HTML content provided")
            return []
            
        soup = BeautifulSoup(html_content, 'html.parser')
        items = []
        
        # Find all item containers
        item_containers = soup.select(self.selectors['item_container'])
        logger.info(f"Found {len(item_containers)} item containers")
        
        for container in item_containers:
            try:
                item_data = self._extract_item_data(container, base_url)
                if self._is_valid_item(item_data):
                    items.append(item_data)
                else:
                    logger.debug("Skipping invalid item")
            except Exception as e:
                logger.error(f"Error parsing item: {e}")
                continue
                
        logger.info(f"Successfully parsed {len(items)} items")
        return items
        
    def _extract_item_data(self, container, base_url: str) -> Dict[str, Any]:
        """Extract data from a single item container"""
        item_data = {
            'timestamp': datetime.now().isoformat(),
            'source_url': base_url,
            'raw_data': {}
        }
        
        # Extract title
        title_elem = container.select_one(self.selectors['title'])
        if title_elem:
            item_data['title'] = self._clean_text(title_elem.get_text())
            item_data['raw_data']['title_html'] = str(title_elem)
        
        # Extract price
        price_elem = container.select_one(self.selectors['price'])
        if price_elem:
            raw_price = price_elem.get_text()
            item_data['price'] = self._clean_price(raw_price)
            item_data['raw_data']['price_text'] = raw_price
            
        # Extract category
        category_elem = container.select_one(self.selectors['category'])
        if category_elem:
            item_data['category'] = self._clean_text(category_elem.get_text())
            
        # Extract URL
        url_elem = container.select_one(self.selectors['url'])
        if url_elem:
            href = url_elem.get('href')
            if href:
                item_data['url'] = urljoin(base_url, href)
                
        # Extract description
        desc_elem = container.select_one(self.selectors['description'])
        if desc_elem:
            item_data['description'] = self._clean_text(desc_elem.get_text())
            
        # Extract image URL
        img_elem = container.select_one(self.selectors['image'])
        if img_elem:
            img_src = img_elem.get('src')
            if img_src:
                item_data['image_url'] = urljoin(base_url, img_src)
                
        # Extract date
        date_elem = container.select_one(self.selectors['date'])
        if date_elem:
            date_text = date_elem.get_text()
            item_data['date_posted'] = self._parse_date(date_text)
            
        # Store the entire container HTML for debugging
        item_data['raw_data']['container_html'] = str(container)[:1000]  # Limit size
        
        return item_data
        
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content"""
        if not text:
            return ""
            
        # Remove extra whitespace and newlines
        cleaned = re.sub(r'\s+', ' ', text.strip())
        
        # Remove common HTML entities
        cleaned = cleaned.replace('&nbsp;', ' ')
        cleaned = cleaned.replace('&amp;', '&')
        cleaned = cleaned.replace('&lt;', '<')
        cleaned = cleaned.replace('&gt;', '>')
        
        return cleaned
        
    def _clean_price(self, price_text: str) -> Optional[float]:
        """Extract numeric price from text"""
        if not price_text:
            return None
            
        # Remove currency symbols and common characters
        cleaned = re.sub(r'[^\d.,]', '', price_text)
        
        # Handle different decimal separators
        if ',' in cleaned and '.' in cleaned:
            # Assume last separator is decimal
            if cleaned.rindex(',') > cleaned.rindex('.'):
                cleaned = cleaned.replace('.', '').replace(',', '.')
            else:
                cleaned = cleaned.replace(',', '')
        elif ',' in cleaned:
            # Check if comma is decimal separator
            parts = cleaned.split(',')
            if len(parts) == 2 and len(parts[1]) <= 2:
                cleaned = cleaned.replace(',', '.')
            else:
                cleaned = cleaned.replace(',', '')
        
        try:
            return float(cleaned)
        except ValueError:
            logger.warning(f"Could not parse price: {price_text}")
            return None
            
    def _parse_date(self, date_text: str) -> Optional[str]:
        """Parse date from text and return ISO format"""
        if not date_text:
            return None
            
        # Common date patterns
        patterns = [
            r'(\d{4}-\d{2}-\d{2})',  # YYYY-MM-DD
            r'(\d{2}/\d{2}/\d{4})',  # MM/DD/YYYY
            r'(\d{2}-\d{2}-\d{4})',  # MM-DD-YYYY
            r'(\d{1,2}\s+\w+\s+\d{4})',  # D Month YYYY
        ]
        
        for pattern in patterns:
            match = re.search(pattern, date_text)
            if match:
                try:
                    # Try to parse the date
                    date_str = match.group(1)
                    # This is a simplified parser - enhance as needed
                    return date_str
                except:
                    continue
                    
        return None
        
    def _is_valid_item(self, item_data: Dict[str, Any]) -> bool:
        """Check if extracted item has minimum required data"""
        # Require at least title or price
        has_title = bool(item_data.get('title', '').strip())
        has_price = item_data.get('price') is not None
        
        return has_title or has_price
        
    def apply_cleaning_rules(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply field-specific cleaning rules to extracted items"""
        cleaned_items = []
        
        for item in items:
            cleaned_item = item.copy()
            
            for field, rules in self.cleaning_rules.items():
                if field in cleaned_item:
                    cleaned_item[field] = self._apply_field_rules(
                        cleaned_item[field], rules
                    )
                    
            cleaned_items.append(cleaned_item)
            
        return cleaned_items
        
    def _apply_field_rules(self, value: Any, rules: Dict[str, Any]) -> Any:
        """Apply cleaning rules to a single field value"""
        if value is None:
            return value
            
        # String cleaning
        if isinstance(value, str):
            if rules.get('strip'):
                value = value.strip()
            if rules.get('lowercase'):
                value = value.lower()
            if 'max_length' in rules:
                value = value[:rules['max_length']]
                
        # Numeric cleaning
        if 'remove_chars' in rules and isinstance(value, str):
            for char in rules['remove_chars']:
                value = value.replace(char, '')
                
        if 'convert_to' in rules:
            convert_type = rules['convert_to']
            try:
                if convert_type == 'float':
                    value = float(value) if value else None
                elif convert_type == 'int':
                    value = int(value) if value else None
            except (ValueError, TypeError):
                logger.warning(f"Could not convert {value} to {convert_type}")
                
        return value


def main():
    """Test the parser functionality"""
    # Example HTML for testing
    test_html = """
    <div class="item">
        <h3 class="title">Test Product</h3>
        <span class="price">$99.99</span>
        <span class="category">Electronics</span>
        <a href="/product/123">View Details</a>
        <p class="description">This is a test product description.</p>
    </div>
    """
    
    parser = DataParser()
    items = parser.parse_page(test_html, "https://example.com")
    
    print("Parsed items:")
    print(json.dumps(items, indent=2, default=str))


if __name__ == "__main__":
    main()