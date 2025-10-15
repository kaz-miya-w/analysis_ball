"""
スクレイピング設定管理クラス
Scraping Configuration Manager

This module provides configuration management for web scraping operations.
"""
import yaml
import os
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
import threading
import time
from datetime import datetime

logger = logging.getLogger(__name__)

class ScrapingConfigManager:
    """
    スクレイピング設定を管理するクラス
    Manages scraping configuration with dynamic loading and validation
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, config_path: Optional[str] = None):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize configuration manager"""
        if hasattr(self, '_initialized'):
            return
            
        self.config_path = config_path or self._get_default_config_path()
        self._config = {}
        self._last_modified = 0
        self._auto_reload = True
        self._reload_interval = 60  # seconds
        self._initialized = True
        
        self.load_config()
        
        if self._auto_reload:
            self._start_auto_reload()
    
    def _get_default_config_path(self) -> str:
        """Get default configuration file path"""
        current_dir = Path(__file__).parent
        return str(current_dir / "scraping_config.yml")
    
    def load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            if not os.path.exists(self.config_path):
                logger.error(f"Configuration file not found: {self.config_path}")
                self._config = self._get_default_config()
                return
            
            # Check if file has been modified
            current_modified = os.path.getmtime(self.config_path)
            if current_modified <= self._last_modified:
                return
            
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f)
            
            self._last_modified = current_modified
            self._validate_config()
            
            logger.info(f"Configuration loaded from {self.config_path}")
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {str(e)}")
            if not self._config:
                self._config = self._get_default_config()
    
    def _validate_config(self) -> None:
        """Validate configuration structure and values"""
        required_sections = ['urls', 'selectors', 'teams', 'request_settings']
        
        for section in required_sections:
            if section not in self._config:
                raise ValueError(f"Missing required configuration section: {section}")
        
        # Validate request settings
        request_settings = self._config.get('request_settings', {})
        if request_settings.get('min_delay', 0) > request_settings.get('max_delay', 0):
            raise ValueError("min_delay cannot be greater than max_delay")
        
        if request_settings.get('max_retries', 0) < 0:
            raise ValueError("max_retries cannot be negative")
        
        # Validate year ranges
        validation = self._config.get('validation', {})
        draft_validation = validation.get('draft', {})
        year_range = draft_validation.get('year_range', [])
        if len(year_range) == 2 and year_range[0] > year_range[1]:
            raise ValueError("Invalid year range in validation settings")
        
        logger.info("Configuration validation passed")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration when file is not available"""
        return {
            'urls': {
                'npb_base': 'https://npb.jp',
                'draft_base': 'https://npb.jp/draft'
            },
            'request_settings': {
                'user_agent': 'Baseball Analytics Bot 1.0',
                'min_delay': 1.0,
                'max_delay': 3.0,
                'connect_timeout': 10,
                'read_timeout': 30,
                'max_retries': 3
            },
            'selectors': {},
            'teams': {},
            'validation': {},
            'cache': {'enabled': False},
            'logging': {'level': 'INFO'}
        }
    
    def _start_auto_reload(self) -> None:
        """Start automatic configuration reloading in background thread"""
        def reload_worker():
            while self._auto_reload:
                try:
                    time.sleep(self._reload_interval)
                    self.load_config()
                except Exception as e:
                    logger.error(f"Auto-reload failed: {str(e)}")
        
        reload_thread = threading.Thread(target=reload_worker, daemon=True)
        reload_thread.start()
        logger.info("Auto-reload thread started")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key path
        
        Args:
            key: Dot-separated key path (e.g., 'urls.npb_base')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_url(self, url_key: str, **kwargs) -> str:
        """
        Get URL with parameter substitution
        
        Args:
            url_key: URL key in configuration
            **kwargs: Parameters for URL formatting
            
        Returns:
            Formatted URL string
        """
        url_template = self.get(f'urls.{url_key}')
        if url_template is None:
            raise ValueError(f"URL key not found: {url_key}")
        
        try:
            return url_template.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"Missing parameter for URL formatting: {e}")
    
    def get_selector(self, selector_path: str) -> str:
        """
        Get CSS selector by path
        
        Args:
            selector_path: Dot-separated selector path
            
        Returns:
            CSS selector string
        """
        selector = self.get(f'selectors.{selector_path}')
        if selector is None:
            raise ValueError(f"Selector not found: {selector_path}")
        return selector
    
    def get_team_info(self, team_key: str) -> Dict[str, str]:
        """
        Get team information by key
        
        Args:
            team_key: Team key in configuration
            
        Returns:
            Team information dictionary
        """
        team_info = self.get(f'teams.{team_key}')
        if team_info is None:
            raise ValueError(f"Team not found: {team_key}")
        return team_info
    
    def get_all_teams(self) -> Dict[str, Dict[str, str]]:
        """Get all team information"""
        return self.get('teams', {})
    
    def get_request_settings(self) -> Dict[str, Any]:
        """Get request settings"""
        return self.get('request_settings', {})
    
    def get_validation_rules(self, data_type: str) -> Dict[str, Any]:
        """
        Get validation rules for specific data type
        
        Args:
            data_type: Type of data (draft, pitcher_stats, batter_stats)
            
        Returns:
            Validation rules dictionary
        """
        return self.get(f'validation.{data_type}', {})
    
    def is_cache_enabled(self) -> bool:
        """Check if caching is enabled"""
        return self.get('cache.enabled', False)
    
    def get_cache_ttl(self) -> int:
        """Get cache TTL in seconds"""
        hours = self.get('cache.ttl_hours', 24)
        return hours * 3600
    
    def get_cache_max_size(self) -> int:
        """Get maximum cache size in bytes"""
        mb = self.get('cache.max_size_mb', 100)
        return mb * 1024 * 1024
    
    def update_config(self, key: str, value: Any) -> None:
        """
        Update configuration value
        
        Args:
            key: Dot-separated key path
            value: New value
        """
        keys = key.split('.')
        config = self._config
        
        # Navigate to parent of target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
        
        # Save to file if auto-save is enabled
        self._save_config()
        
        logger.info(f"Configuration updated: {key} = {value}")
    
    def _save_config(self) -> None:
        """Save current configuration to file"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to save configuration: {str(e)}")
    
    def reload(self) -> None:
        """Manually reload configuration"""
        self._last_modified = 0  # Force reload
        self.load_config()
    
    def stop_auto_reload(self) -> None:
        """Stop automatic configuration reloading"""
        self._auto_reload = False
        logger.info("Auto-reload stopped")
    
    def get_config_info(self) -> Dict[str, Any]:
        """Get configuration metadata"""
        return {
            'config_path': self.config_path,
            'last_modified': datetime.fromtimestamp(self._last_modified).isoformat(),
            'auto_reload': self._auto_reload,
            'reload_interval': self._reload_interval,
            'sections': list(self._config.keys())
        }
    
    def validate_year(self, year: int, data_type: str = 'draft') -> bool:
        """
        Validate year against configuration rules
        
        Args:
            year: Year to validate
            data_type: Type of data for validation rules
            
        Returns:
            True if year is valid
        """
        rules = self.get_validation_rules(data_type)
        year_range = rules.get('year_range', [])
        
        if len(year_range) == 2:
            return year_range[0] <= year <= year_range[1]
        
        return True
    
    def get_supported_years(self, data_type: str = 'draft') -> List[int]:
        """
        Get list of supported years for data type
        
        Args:
            data_type: Type of data
            
        Returns:
            List of supported years
        """
        rules = self.get_validation_rules(data_type)
        year_range = rules.get('year_range', [])
        
        if len(year_range) == 2:
            return list(range(year_range[0], year_range[1] + 1))
        
        return []

# Global configuration instance
config_manager = ScrapingConfigManager()

def get_config() -> ScrapingConfigManager:
    """Get global configuration manager instance"""
    return config_manager