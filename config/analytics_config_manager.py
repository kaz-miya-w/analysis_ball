"""
分析設定管理クラス
Analytics Configuration Manager

This module provides configuration management for analytics operations.
"""
import yaml
import os
import logging
from typing import Dict, Any, Optional, List, Union
from pathlib import Path
import threading
import time
from datetime import datetime

logger = logging.getLogger(__name__)

class AnalyticsConfigManager:
    """
    分析設定を管理するクラス
    Manages analytics configuration with dynamic loading and validation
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
        """Initialize analytics configuration manager"""
        if hasattr(self, '_initialized'):
            return
            
        self.config_path = config_path or self._get_default_config_path()
        self._config = {}
        self._last_modified = 0
        self._auto_reload = True
        self._reload_interval = 300  # 5 minutes for analytics config
        self._initialized = True
        
        self.load_config()
        
        if self._auto_reload:
            self._start_auto_reload()
    
    def _get_default_config_path(self) -> str:
        """Get default configuration file path"""
        current_dir = Path(__file__).parent
        return str(current_dir / "analytics_settings.yml")
    
    def load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            if not os.path.exists(self.config_path):
                logger.error(f"Analytics configuration file not found: {self.config_path}")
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
            
            logger.info(f"Analytics configuration loaded from {self.config_path}")
            
        except Exception as e:
            logger.error(f"Failed to load analytics configuration: {str(e)}")
            if not self._config:
                self._config = self._get_default_config()
    
    def _validate_config(self) -> None:
        """Validate configuration structure and values"""
        required_sections = ['success_thresholds', 'analysis_weights', 'analysis_parameters']
        
        for section in required_sections:
            if section not in self._config:
                raise ValueError(f"Missing required analytics configuration section: {section}")
        
        # Validate weights sum to reasonable values
        draft_weights = self._config.get('analysis_weights', {}).get('draft_success_weights', {})
        if draft_weights:
            total_weight = sum(draft_weights.values())
            if not (0.8 <= total_weight <= 1.2):  # Allow some tolerance
                logger.warning(f"Draft success weights sum to {total_weight}, expected ~1.0")
        
        # Validate threshold ranges
        success_thresholds = self._config.get('success_thresholds', {})
        pitcher_thresholds = success_thresholds.get('draft_success', {}).get('pitcher_thresholds', {})
        
        if pitcher_thresholds.get('min_era', 0) > 10.0:
            raise ValueError("Minimum ERA threshold seems too high")
        
        batter_thresholds = success_thresholds.get('draft_success', {}).get('batter_thresholds', {})
        if batter_thresholds.get('min_batting_avg', 0) > 0.5:
            raise ValueError("Minimum batting average threshold seems too high")
        
        logger.info("Analytics configuration validation passed")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration when file is not available"""
        return {
            'success_thresholds': {
                'draft_success': {
                    'min_games_played': 50,
                    'pitcher_thresholds': {
                        'min_era': 6.00,
                        'min_innings': 30.0,
                        'min_games': 10
                    },
                    'batter_thresholds': {
                        'min_batting_avg': 0.200,
                        'min_at_bats': 100,
                        'min_games': 30
                    }
                }
            },
            'analysis_weights': {
                'draft_success_weights': {
                    'games_played': 0.30,
                    'performance': 0.25,
                    'longevity': 0.25,
                    'peak_performance': 0.20
                }
            },
            'analysis_parameters': {
                'time_periods': {
                    'recent_years': 5,
                    'career_window': 10
                }
            }
        }
    
    def _start_auto_reload(self) -> None:
        """Start automatic configuration reloading in background thread"""
        def reload_worker():
            while self._auto_reload:
                try:
                    time.sleep(self._reload_interval)
                    self.load_config()
                except Exception as e:
                    logger.error(f"Analytics config auto-reload failed: {str(e)}")
        
        reload_thread = threading.Thread(target=reload_worker, daemon=True)
        reload_thread.start()
        logger.info("Analytics config auto-reload thread started")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key path
        
        Args:
            key: Dot-separated key path (e.g., 'success_thresholds.draft_success.min_games_played')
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
    
    def get_success_threshold(self, threshold_type: str, position: str = None) -> Dict[str, Any]:
        """
        Get success threshold configuration
        
        Args:
            threshold_type: Type of threshold (draft_success, performance_tiers)
            position: Position-specific threshold (pitcher, batter)
            
        Returns:
            Threshold configuration dictionary
        """
        base_path = f'success_thresholds.{threshold_type}'
        
        if position:
            thresholds = self.get(f'{base_path}.{position}_thresholds', {})
        else:
            thresholds = self.get(base_path, {})
        
        return thresholds
    
    def get_analysis_weights(self, analysis_type: str) -> Dict[str, float]:
        """
        Get analysis weights for specific analysis type
        
        Args:
            analysis_type: Type of analysis (draft_success, team_comparison, player_comparison)
            
        Returns:
            Dictionary of weights
        """
        return self.get(f'analysis_weights.{analysis_type}_weights', {})
    
    def get_round_expectations(self) -> Dict[int, float]:
        """Get expected success rates by draft round"""
        return self.get('round_analysis.expected_success_rates', {})
    
    def get_round_weights(self) -> Dict[int, float]:
        """Get importance weights by draft round"""
        return self.get('round_analysis.round_weights', {})
    
    def get_position_scarcity(self) -> Dict[str, float]:
        """Get position scarcity factors"""
        return self.get('position_analysis.position_scarcity', {})
    
    def get_time_period(self, period_name: str) -> int:
        """
        Get time period configuration
        
        Args:
            period_name: Name of time period (recent_years, career_window, etc.)
            
        Returns:
            Number of years for the period
        """
        return self.get(f'analysis_parameters.time_periods.{period_name}', 5)
    
    def get_performance_tier_thresholds(self, position: str) -> Dict[str, Dict[str, float]]:
        """
        Get performance tier thresholds for position
        
        Args:
            position: Position type (pitcher, batter)
            
        Returns:
            Dictionary of tier thresholds
        """
        return self.get(f'success_thresholds.performance_tiers.{position}', {})
    
    def is_successful_pick(self, player_stats: Dict[str, Any], position: str) -> bool:
        """
        Determine if a draft pick is considered successful based on thresholds
        
        Args:
            player_stats: Player statistics dictionary
            position: Player position
            
        Returns:
            True if pick is considered successful
        """
        # Get minimum games threshold
        min_games = self.get('success_thresholds.draft_success.min_games_played', 50)
        
        if player_stats.get('total_games', 0) < min_games:
            return False
        
        # Position-specific success criteria
        if position == '投手':
            thresholds = self.get_success_threshold('draft_success', 'pitcher')
            
            era = player_stats.get('career_era', float('inf'))
            innings = player_stats.get('total_innings', 0)
            games = player_stats.get('total_games', 0)
            
            return (era <= thresholds.get('min_era', 6.0) and
                    innings >= thresholds.get('min_innings', 30.0) and
                    games >= thresholds.get('min_games', 10))
        
        else:  # Batter positions
            thresholds = self.get_success_threshold('draft_success', 'batter')
            
            avg = player_stats.get('career_avg', 0.0)
            at_bats = player_stats.get('total_at_bats', 0)
            games = player_stats.get('total_games', 0)
            
            return (avg >= thresholds.get('min_batting_avg', 0.200) and
                    at_bats >= thresholds.get('min_at_bats', 100) and
                    games >= thresholds.get('min_games', 30))
    
    def calculate_weighted_score(self, scores: Dict[str, float], analysis_type: str) -> float:
        """
        Calculate weighted score using configured weights
        
        Args:
            scores: Dictionary of individual scores
            analysis_type: Type of analysis for weight lookup
            
        Returns:
            Weighted total score
        """
        weights = self.get_analysis_weights(analysis_type)
        
        if not weights:
            # Equal weighting if no weights configured
            return sum(scores.values()) / len(scores) if scores else 0.0
        
        weighted_sum = 0.0
        total_weight = 0.0
        
        for score_name, score_value in scores.items():
            weight = weights.get(score_name, 0.0)
            weighted_sum += score_value * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def get_evaluation_categories(self) -> Dict[str, float]:
        """Get team evaluation categories and weights"""
        return self.get('team_analysis.evaluation_categories', {})
    
    def get_min_analysis_years(self) -> int:
        """Get minimum years required for team analysis"""
        return self.get('team_analysis.min_analysis_years', 5)
    
    def get_cache_settings(self) -> Dict[str, Any]:
        """Get caching and performance settings"""
        return {
            'cache_enabled': self.get('performance.cache_analysis_results', True),
            'cache_duration_hours': self.get('performance.cache_duration_hours', 24),
            'parallel_processing': self.get('performance.parallel_processing', True),
            'max_concurrent': self.get('performance.max_concurrent_analyses', 4)
        }
    
    def get_data_quality_requirements(self) -> Dict[str, float]:
        """Get data quality requirements for analysis"""
        return {
            'min_draft_completeness': self.get('data_quality.min_completeness.draft_data', 0.90),
            'min_stats_completeness': self.get('data_quality.min_completeness.stats_data', 0.85),
            'max_current_age_days': self.get('data_quality.max_data_age.current_season', 7),
            'max_historical_age_days': self.get('data_quality.max_data_age.historical_data', 365)
        }
    
    def update_threshold(self, threshold_path: str, value: Union[int, float]) -> None:
        """
        Update a threshold value
        
        Args:
            threshold_path: Dot-separated path to threshold
            value: New threshold value
        """
        keys = threshold_path.split('.')
        config = self._config
        
        # Navigate to parent of target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
        
        # Save to file
        self._save_config()
        
        logger.info(f"Analytics threshold updated: {threshold_path} = {value}")
    
    def _save_config(self) -> None:
        """Save current configuration to file"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"Analytics configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to save analytics configuration: {str(e)}")
    
    def reload(self) -> None:
        """Manually reload configuration"""
        self._last_modified = 0  # Force reload
        self.load_config()
    
    def stop_auto_reload(self) -> None:
        """Stop automatic configuration reloading"""
        self._auto_reload = False
        logger.info("Analytics config auto-reload stopped")
    
    def get_config_info(self) -> Dict[str, Any]:
        """Get configuration metadata"""
        return {
            'config_path': self.config_path,
            'last_modified': datetime.fromtimestamp(self._last_modified).isoformat(),
            'auto_reload': self._auto_reload,
            'reload_interval': self._reload_interval,
            'sections': list(self._config.keys())
        }

# Global analytics configuration instance
analytics_config = AnalyticsConfigManager()

def get_analytics_config() -> AnalyticsConfigManager:
    """Get global analytics configuration manager instance"""
    return analytics_config