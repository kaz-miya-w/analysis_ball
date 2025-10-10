"""
ドラフトデータ収集機能
Draft data collection functionality with web scraping
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import logging
from typing import List, Dict, Optional
from datetime import datetime
import re
from urllib.parse import urljoin, urlparse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DraftDataCollector:
    """
    ドラフト指名データを収集するクラス
    Collects draft pick data through web scraping
    """
    
    def __init__(self, base_url: str = "https://npb.jp", delay: float = 1.0):
        """
        Initialize the draft data collector
        
        Args:
            base_url: Base URL for NPB official site
            delay: Delay between requests in seconds
        """
        self.base_url = base_url
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def collect_draft_data(self, year: int) -> pd.DataFrame:
        """
        指定年度のドラフト指名データを収集
        Collect draft pick data for specified year
        
        Args:
            year: Draft year to collect
            
        Returns:
            DataFrame containing draft pick data
            
        Raises:
            ValueError: If year is invalid
            requests.RequestException: If web scraping fails
        """
        if not self._validate_year(year):
            raise ValueError(f"Invalid draft year: {year}")
            
        logger.info(f"Collecting draft data for year {year}")
        
        try:
            # For demonstration, we'll create sample data structure
            # In real implementation, this would scrape from NPB website
            draft_data = self._scrape_draft_data(year)
            
            if draft_data.empty:
                logger.warning(f"No draft data found for year {year}")
                return pd.DataFrame()
                
            # Validate and clean the collected data
            cleaned_data = self.validate_draft_data(draft_data)
            
            logger.info(f"Successfully collected {len(cleaned_data)} draft picks for {year}")
            return cleaned_data
            
        except Exception as e:
            logger.error(f"Error collecting draft data for {year}: {str(e)}")
            raise
    
    def get_draft_picks_by_year(self, start_year: int, end_year: int) -> pd.DataFrame:
        """
        指定期間のドラフト指名データを収集
        Collect draft picks for a range of years
        
        Args:
            start_year: Starting year (inclusive)
            end_year: Ending year (inclusive)
            
        Returns:
            DataFrame containing all draft picks in the range
        """
        if start_year > end_year:
            raise ValueError("Start year cannot be greater than end year")
            
        all_draft_data = []
        
        for year in range(start_year, end_year + 1):
            try:
                year_data = self.collect_draft_data(year)
                if not year_data.empty:
                    all_draft_data.append(year_data)
                    
                # Add delay between requests
                time.sleep(self.delay)
                
            except Exception as e:
                logger.error(f"Failed to collect data for year {year}: {str(e)}")
                continue
        
        if not all_draft_data:
            logger.warning(f"No draft data collected for years {start_year}-{end_year}")
            return pd.DataFrame()
            
        combined_data = pd.concat(all_draft_data, ignore_index=True)
        logger.info(f"Collected total {len(combined_data)} draft picks from {start_year} to {end_year}")
        
        return combined_data
    
    def validate_draft_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        ドラフトデータの検証とクリーニング
        Validate and clean draft data
        
        Args:
            data: Raw draft data DataFrame
            
        Returns:
            Cleaned and validated DataFrame
        """
        if data.empty:
            return data
            
        logger.info("Validating and cleaning draft data")
        
        # Create a copy to avoid modifying original data
        cleaned_data = data.copy()
        
        # Remove rows with missing essential data
        essential_columns = ['year', 'round', 'player_name', 'team']
        for col in essential_columns:
            if col in cleaned_data.columns:
                cleaned_data = cleaned_data.dropna(subset=[col])
        
        # Clean player names
        if 'player_name' in cleaned_data.columns:
            cleaned_data['player_name'] = cleaned_data['player_name'].str.strip()
            cleaned_data = cleaned_data[cleaned_data['player_name'] != '']
        
        # Validate and clean year data
        if 'year' in cleaned_data.columns:
            cleaned_data['year'] = pd.to_numeric(cleaned_data['year'], errors='coerce')
            cleaned_data = cleaned_data.dropna(subset=['year'])
            cleaned_data['year'] = cleaned_data['year'].astype(int)
            
            # Filter valid years
            current_year = datetime.now().year
            cleaned_data = cleaned_data[
                (cleaned_data['year'] >= 1936) & 
                (cleaned_data['year'] <= current_year)
            ]
        
        # Validate and clean round data
        if 'round' in cleaned_data.columns:
            cleaned_data['round'] = pd.to_numeric(cleaned_data['round'], errors='coerce')
            cleaned_data = cleaned_data.dropna(subset=['round'])
            cleaned_data['round'] = cleaned_data['round'].astype(int)
            
            # Filter valid rounds (typically 1-20)
            cleaned_data = cleaned_data[
                (cleaned_data['round'] >= 1) & 
                (cleaned_data['round'] <= 20)
            ]
        
        # Clean team names
        if 'team' in cleaned_data.columns:
            cleaned_data['team'] = cleaned_data['team'].str.strip()
            cleaned_data = cleaned_data[cleaned_data['team'] != '']
        
        # Clean position data
        if 'position' in cleaned_data.columns:
            cleaned_data['position'] = cleaned_data['position'].str.strip()
            # Standardize position names
            position_mapping = {
                '投手': '投手', 'P': '投手', 'ピッチャー': '投手',
                '捕手': '捕手', 'C': '捕手', 'キャッチャー': '捕手',
                '内野手': '内野手', '外野手': '外野手',
                '一塁手': '内野手', '1B': '内野手',
                '二塁手': '内野手', '2B': '内野手',
                '三塁手': '内野手', '3B': '内野手',
                '遊撃手': '内野手', 'SS': '内野手',
                '左翼手': '外野手', 'LF': '外野手',
                '中堅手': '外野手', 'CF': '外野手',
                '右翼手': '外野手', 'RF': '外野手'
            }
            cleaned_data['position'] = cleaned_data['position'].map(
                position_mapping
            ).fillna(cleaned_data['position'])
        
        # Remove duplicates based on year, round, and player_name
        if all(col in cleaned_data.columns for col in ['year', 'round', 'player_name']):
            cleaned_data = cleaned_data.drop_duplicates(
                subset=['year', 'round', 'player_name'], 
                keep='first'
            )
        
        # Reset index
        cleaned_data = cleaned_data.reset_index(drop=True)
        
        logger.info(f"Data validation complete. {len(cleaned_data)} valid records remaining")
        
        return cleaned_data
    
    def _scrape_draft_data(self, year: int) -> pd.DataFrame:
        """
        実際のWebスクレイピング処理（デモ用サンプルデータ）
        Actual web scraping implementation (sample data for demo)
        
        Args:
            year: Year to scrape
            
        Returns:
            DataFrame with scraped draft data
        """
        # For demonstration purposes, we'll return sample data
        # In real implementation, this would scrape from actual NPB website
        
        logger.info(f"Scraping draft data for year {year} (using sample data)")
        
        # Sample draft data structure
        sample_data = []
        
        # Generate sample draft picks for the year
        teams = ['巨人', 'ヤクルト', '阪神', '中日', '広島', 'DeNA', 
                'ソフトバンク', '日本ハム', 'ロッテ', '西武', 'オリックス', '楽天']
        
        positions = ['投手', '捕手', '内野手', '外野手']
        draft_types = ['高校生', '大学生', '社会人']
        
        pick_number = 1
        
        for round_num in range(1, 6):  # 5 rounds
            for team in teams:
                # Generate sample player data
                player_name = f"選手{year}_{round_num}_{pick_number:03d}"
                position = positions[pick_number % len(positions)]
                draft_type = draft_types[pick_number % len(draft_types)]
                
                sample_data.append({
                    'year': year,
                    'round': round_num,
                    'pick_number': pick_number,
                    'player_name': player_name,
                    'team': team,
                    'position': position,
                    'draft_type': draft_type,
                    'high_school': f"○○高校" if draft_type == '高校生' else None,
                    'university': f"○○大学" if draft_type == '大学生' else None
                })
                
                pick_number += 1
        
        return pd.DataFrame(sample_data)
    
    def _validate_year(self, year: int) -> bool:
        """
        年度の妥当性を検証
        Validate if the year is valid for draft data
        
        Args:
            year: Year to validate
            
        Returns:
            True if year is valid, False otherwise
        """
        current_year = datetime.now().year
        return 1936 <= year <= current_year
    
    def _make_request(self, url: str, params: Optional[Dict] = None) -> requests.Response:
        """
        HTTPリクエストを実行
        Make HTTP request with error handling
        
        Args:
            url: URL to request
            params: Query parameters
            
        Returns:
            Response object
            
        Raises:
            requests.RequestException: If request fails
        """
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response
            
        except requests.RequestException as e:
            logger.error(f"Request failed for URL {url}: {str(e)}")
            raise
    
    def get_available_years(self) -> List[int]:
        """
        利用可能なドラフト年度のリストを取得
        Get list of available draft years
        
        Returns:
            List of available years
        """
        # For demo purposes, return recent years
        current_year = datetime.now().year
        return list(range(2010, current_year + 1))
    
    def __del__(self):
        """Cleanup session on destruction"""
        if hasattr(self, 'session'):
            self.session.close()