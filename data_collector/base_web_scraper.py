"""
共通Webスクレイピング基盤クラス
Base Web Scraper Class

This module provides a common foundation for web scraping operations
with robust error handling, rate limiting, and caching capabilities.
"""
import requests
import time
import logging
import hashlib
import json
import os
from typing import Dict, Any, Optional, List, Union
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import random
import threading
from pathlib import Path

from config.scraping_config_manager import get_config

logger = logging.getLogger(__name__)

class ScrapingException(Exception):
    """Base exception for scraping operations"""
    pass

class RateLimitException(ScrapingException):
    """Exception raised when rate limit is exceeded"""
    pass

class DataExtractionException(ScrapingException):
    """Exception raised when data extraction fails"""
    pass

class BaseWebScraper(ABC):
    """
    共通Webスクレイピング基盤クラス
    Base class for web scraping with common functionality
    """
    
    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize base web scraper
        
        Args:
            cache_dir: Directory for caching scraped data
        """
        self.config = get_config()
        self.session = self._create_session()
        self.cache_dir = Path(cache_dir or "cache/scraping")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Rate limiting
        self._last_request_time = 0
        self._request_count = 0
        self._request_times = []
        self._rate_limit_lock = threading.Lock()
        
        # Request settings
        self.request_settings = self.config.get_request_settings()
        self.min_delay = self.request_settings.get('min_delay', 1.0)
        self.max_delay = self.request_settings.get('max_delay', 3.0)
        self.max_retries = self.request_settings.get('max_retries', 3)
        self.retry_delay = self.request_settings.get('retry_delay', 5)
        self.backoff_factor = self.request_settings.get('backoff_factor', 2)
        
        # Cache settings
        self.cache_enabled = self.config.is_cache_enabled()
        self.cache_ttl = self.config.get_cache_ttl()
        
        logger.info(f"Initialized {self.__class__.__name__} with cache_dir: {self.cache_dir}")
    
    def _create_session(self) -> requests.Session:
        """Create and configure requests session"""
        session = requests.Session()
        
        # Set headers
        headers = {
            'User-Agent': self.request_settings.get('user_agent', 'Baseball Analytics Bot 1.0'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        session.headers.update(headers)
        
        # Set timeouts
        session.timeout = (
            self.request_settings.get('connect_timeout', 10),
            self.request_settings.get('read_timeout', 30)
        )
        
        return session
    
    def _enforce_rate_limit(self) -> None:
        """Enforce rate limiting between requests"""
        with self._rate_limit_lock:
            current_time = time.time()
            
            # Clean old request times (older than 1 minute)
            cutoff_time = current_time - 60
            self._request_times = [t for t in self._request_times if t > cutoff_time]
            
            # Check requests per minute limit
            requests_per_minute = self.request_settings.get('requests_per_minute', 20)
            if len(self._request_times) >= requests_per_minute:
                sleep_time = 60 - (current_time - self._request_times[0])
                if sleep_time > 0:
                    logger.warning(f"Rate limit reached, sleeping for {sleep_time:.2f} seconds")
                    time.sleep(sleep_time)
            
            # Enforce minimum delay between requests
            time_since_last = current_time - self._last_request_time
            min_delay = random.uniform(self.min_delay, self.max_delay)
            
            if time_since_last < min_delay:
                sleep_time = min_delay - time_since_last
                time.sleep(sleep_time)
            
            # Record request time
            self._last_request_time = time.time()
            self._request_times.append(self._last_request_time)
    
    def _get_cache_key(self, url: str, params: Optional[Dict] = None) -> str:
        """Generate cache key for URL and parameters"""
        cache_data = {'url': url}
        if params:
            cache_data['params'] = params
        
        cache_string = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_string.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """Get cache file path for cache key"""
        return self.cache_dir / f"{cache_key}.json"
    
    def _is_cache_valid(self, cache_path: Path) -> bool:
        """Check if cached data is still valid"""
        if not cache_path.exists():
            return False
        
        try:
            cache_time = datetime.fromtimestamp(cache_path.stat().st_mtime)
            expiry_time = cache_time + timedelta(seconds=self.cache_ttl)
            return datetime.now() < expiry_time
        except Exception:
            return False
    
    def _load_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Load data from cache if available and valid"""
        if not self.cache_enabled:
            return None
        
        cache_path = self._get_cache_path(cache_key)
        
        if not self._is_cache_valid(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            
            logger.debug(f"Loaded data from cache: {cache_key}")
            return cached_data
        except Exception as e:
            logger.warning(f"Failed to load cache {cache_key}: {str(e)}")
            return None
    
    def _save_to_cache(self, cache_key: str, data: Dict[str, Any]) -> None:
        """Save data to cache"""
        if not self.cache_enabled:
            return
        
        try:
            cache_path = self._get_cache_path(cache_key)
            
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.debug(f"Saved data to cache: {cache_key}")
        except Exception as e:
            logger.warning(f"Failed to save cache {cache_key}: {str(e)}")
    
    def _make_request(self, url: str, params: Optional[Dict] = None, 
                     method: str = 'GET', **kwargs) -> requests.Response:
        """
        Make HTTP request with rate limiting and retry logic
        
        Args:
            url: URL to request
            params: Query parameters
            method: HTTP method
            **kwargs: Additional request arguments
            
        Returns:
            Response object
            
        Raises:
            ScrapingException: If request fails after all retries
        """
        self._enforce_rate_limit()
        
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(f"Making {method} request to {url} (attempt {attempt + 1})")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    **kwargs
                )
                
                # Check for HTTP errors
                response.raise_for_status()
                
                logger.debug(f"Request successful: {response.status_code}")
                return response
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}): {str(e)}")
                
                if attempt < self.max_retries:
                    # Calculate retry delay with exponential backoff
                    delay = self.retry_delay * (self.backoff_factor ** attempt)
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    raise ScrapingException(f"Request failed after {self.max_retries + 1} attempts: {str(e)}")
    
    def fetch_page(self, url: str, params: Optional[Dict] = None, 
                   use_cache: bool = True) -> BeautifulSoup:
        """
        Fetch and parse web page
        
        Args:
            url: URL to fetch
            params: Query parameters
            use_cache: Whether to use caching
            
        Returns:
            BeautifulSoup object for parsing
            
        Raises:
            ScrapingException: If page cannot be fetched or parsed
        """
        cache_key = self._get_cache_key(url, params) if use_cache else None
        
        # Try to load from cache first
        if cache_key and use_cache:
            cached_data = self._load_from_cache(cache_key)
            if cached_data:
                try:
                    return BeautifulSoup(cached_data['content'], 'html.parser')
                except Exception as e:
                    logger.warning(f"Failed to parse cached content: {str(e)}")
        
        # Fetch from web
        try:
            response = self._make_request(url, params)
            
            # Parse content
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Save to cache
            if cache_key and use_cache:
                cache_data = {
                    'url': url,
                    'params': params,
                    'content': str(soup),
                    'timestamp': datetime.now().isoformat(),
                    'status_code': response.status_code
                }
                self._save_to_cache(cache_key, cache_data)
            
            return soup
            
        except Exception as e:
            raise ScrapingException(f"Failed to fetch page {url}: {str(e)}")
    
    def extract_text_safe(self, element, selector: str, default: str = "") -> str:
        """
        Safely extract text from element using CSS selector
        
        Args:
            element: BeautifulSoup element
            selector: CSS selector
            default: Default value if extraction fails
            
        Returns:
            Extracted text or default value
        """
        try:
            found = element.select_one(selector)
            if found:
                return found.get_text(strip=True)
            return default
        except Exception as e:
            logger.debug(f"Text extraction failed for selector '{selector}': {str(e)}")
            return default
    
    def extract_attribute_safe(self, element, selector: str, 
                              attribute: str, default: str = "") -> str:
        """
        Safely extract attribute from element using CSS selector
        
        Args:
            element: BeautifulSoup element
            selector: CSS selector
            attribute: Attribute name
            default: Default value if extraction fails
            
        Returns:
            Extracted attribute value or default value
        """
        try:
            found = element.select_one(selector)
            if found:
                return found.get(attribute, default)
            return default
        except Exception as e:
            logger.debug(f"Attribute extraction failed for selector '{selector}': {str(e)}")
            return default
    
    def clean_numeric_value(self, value: str) -> Optional[float]:
        """
        Clean and convert numeric value from text
        
        Args:
            value: Text value to clean
            
        Returns:
            Numeric value or None if conversion fails
        """
        if not value:
            return None
        
        try:
            # Remove common non-numeric characters
            cleaned = value.replace(',', '').replace('　', '').strip()
            
            # Handle special cases
            if cleaned in ['', '-', '--', 'N/A', 'n/a']:
                return None
            
            return float(cleaned)
        except (ValueError, TypeError):
            logger.debug(f"Failed to convert to numeric: '{value}'")
            return None
    
    def validate_extracted_data(self, data: Dict[str, Any], 
                               data_type: str) -> Dict[str, Any]:
        """
        Validate extracted data against configuration rules
        
        Args:
            data: Extracted data dictionary
            data_type: Type of data for validation rules
            
        Returns:
            Validated data dictionary
            
        Raises:
            DataExtractionException: If validation fails
        """
        rules = self.config.get_validation_rules(data_type)
        
        # Check required fields
        required_fields = rules.get('required_fields', [])
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            raise DataExtractionException(f"Missing required fields: {missing_fields}")
        
        # Validate specific field ranges
        if data_type == 'draft':
            year = data.get('year')
            if year and not self.config.validate_year(year, data_type):
                raise DataExtractionException(f"Invalid year: {year}")
        
        elif data_type == 'pitcher_stats':
            era = data.get('era')
            if era is not None:
                era_range = rules.get('era_range', [0, 20])
                if not (era_range[0] <= era <= era_range[1]):
                    raise DataExtractionException(f"ERA out of range: {era}")
        
        elif data_type == 'batter_stats':
            avg = data.get('batting_average')
            if avg is not None:
                avg_range = rules.get('avg_range', [0, 1])
                if not (avg_range[0] <= avg <= avg_range[1]):
                    raise DataExtractionException(f"Batting average out of range: {avg}")
        
        return data
    
    def clear_cache(self, pattern: Optional[str] = None) -> int:
        """
        Clear cached data
        
        Args:
            pattern: Optional pattern to match cache files
            
        Returns:
            Number of files cleared
        """
        if not self.cache_dir.exists():
            return 0
        
        cleared_count = 0
        
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                if pattern is None or pattern in cache_file.name:
                    cache_file.unlink()
                    cleared_count += 1
            
            logger.info(f"Cleared {cleared_count} cache files")
            return cleared_count
            
        except Exception as e:
            logger.error(f"Failed to clear cache: {str(e)}")
            return 0
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache information"""
        if not self.cache_dir.exists():
            return {'enabled': False, 'files': 0, 'size_mb': 0}
        
        try:
            cache_files = list(self.cache_dir.glob("*.json"))
            total_size = sum(f.stat().st_size for f in cache_files)
            
            return {
                'enabled': self.cache_enabled,
                'directory': str(self.cache_dir),
                'files': len(cache_files),
                'size_mb': total_size / (1024 * 1024),
                'ttl_hours': self.cache_ttl / 3600
            }
        except Exception as e:
            logger.error(f"Failed to get cache info: {str(e)}")
            return {'enabled': False, 'error': str(e)}
    
    @abstractmethod
    def scrape_data(self, **kwargs) -> List[Dict[str, Any]]:
        """
        Abstract method for scraping data
        Must be implemented by subclasses
        
        Returns:
            List of scraped data dictionaries
        """
        pass
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        if hasattr(self.session, 'close'):
            self.session.close()