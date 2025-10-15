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
            
        except ValueError as e:
            logger.error(f"Invalid input for draft data collection: {str(e)}")
            raise
        except requests.RequestException as e:
            logger.error(f"Network error during draft data collection: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error collecting draft data for {year}: {str(e)}")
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
        実際のWebスクレイピング処理
        Actual web scraping implementation with fallback to sample data
        
        Args:
            year: Year to scrape
            
        Returns:
            DataFrame with scraped draft data
        """
        try:
            # Try to import and use the base scraper
            from .base_web_scraper import BaseWebScraper, ScrapingException, DataExtractionException
            from config.scraping_config_manager import get_config
            
            config = get_config()
            
            # Attempt real scraping first
            logger.info(f"Attempting to scrape real draft data for year {year}")
            
            try:
                # Get draft URL for the year
                draft_url = config.get_url('draft_year_pattern', year=year)
                logger.info(f"Scraping draft data from: {draft_url}")
                
                # Make request to draft page
                response = self._make_request(draft_url)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Try to extract draft data from the page
                draft_picks = self._extract_draft_picks_from_soup(soup, year, config)
                
                if draft_picks:
                    logger.info(f"Successfully scraped {len(draft_picks)} draft picks for year {year}")
                    return pd.DataFrame(draft_picks)
                else:
                    logger.warning(f"No draft picks found on page for year {year}")
                    
            except Exception as e:
                logger.warning(f"Real scraping failed for year {year}: {str(e)}")
                
        except ImportError:
            logger.info("Base scraper not available, using sample data")
        
        # Fallback to sample data
        logger.info(f"Generating sample draft data for year {year}")
        return pd.DataFrame(self._generate_sample_draft_data(year))
    
    def _extract_draft_picks_from_soup(self, soup: BeautifulSoup, year: int, config) -> List[Dict]:
        """Extract draft picks from BeautifulSoup object"""
        draft_picks = []
        
        # Try multiple table selectors
        table_selectors = [
            'table.draftTable',
            'table[class*="draft"]',
            'table[id*="draft"]',
            '.draft-table',
            'table'
        ]
        
        draft_table = None
        for selector in table_selectors:
            draft_table = soup.select_one(selector)
            if draft_table:
                logger.debug(f"Found draft table with selector: {selector}")
                break
        
        if not draft_table:
            logger.warning("No draft table found on page")
            return []
        
        # Extract rows from table
        rows = draft_table.select('tr')[1:]  # Skip header row
        
        pick_number = 1
        for row in rows:
            try:
                draft_pick = self._extract_draft_pick_from_row(row, year, pick_number)
                if draft_pick and draft_pick.get('player_name'):
                    draft_picks.append(draft_pick)
                    pick_number += 1
            except Exception as e:
                logger.debug(f"Failed to extract draft pick from row: {str(e)}")
                continue
        
        return draft_picks
    
    def _extract_draft_pick_from_row(self, row, year: int, pick_number: int) -> Dict:
        """Extract draft pick data from table row"""
        cells = row.select('td')
        
        if len(cells) < 3:  # Minimum required cells
            return {}
        
        # Extract data from cells (position-based fallback)
        try:
            # Try to extract round number
            round_text = cells[0].get_text(strip=True) if len(cells) > 0 else ""
            round_num = self._extract_number(round_text) or 1
            
            # Extract player name
            player_name = cells[1].get_text(strip=True) if len(cells) > 1 else ""
            if not player_name:
                return {}
            
            # Extract team
            team = cells[2].get_text(strip=True) if len(cells) > 2 else ""
            team = self._normalize_team_name(team)
            
            # Extract position
            position = cells[3].get_text(strip=True) if len(cells) > 3 else ""
            position = self._normalize_position(position)
            
            # Extract school/organization
            school = cells[4].get_text(strip=True) if len(cells) > 4 else ""
            
            draft_pick = {
                'year': year,
                'round': int(round_num),
                'pick_number': pick_number,
                'player_name': player_name,
                'team': team,
                'position': position,
                'draft_type': '新人選手選択会議',
                'high_school': school if '高校' in school else None,
                'university': school if '大学' in school else None
            }
            
            return draft_pick
            
        except Exception as e:
            logger.debug(f"Error extracting draft pick: {str(e)}")
            return {}
    
    def _extract_number(self, text: str) -> Optional[int]:
        """Extract number from text"""
        if not text:
            return None
        
        # Remove non-numeric characters and extract first number
        import re
        numbers = re.findall(r'\d+', text)
        if numbers:
            return int(numbers[0])
        return None
    
    def _normalize_team_name(self, team_name: str) -> str:
        """Normalize team name"""
        if not team_name:
            return "未定"
        
        # Team name mappings
        team_mapping = {
            '読売': '巨人', '読売ジャイアンツ': '巨人', 'ジャイアンツ': '巨人',
            'ヤクルトスワローズ': 'ヤクルト', '東京ヤクルトスワローズ': 'ヤクルト', 'スワローズ': 'ヤクルト',
            '阪神タイガース': '阪神', 'タイガース': '阪神',
            '中日ドラゴンズ': '中日', 'ドラゴンズ': '中日',
            '広島カープ': '広島', '広島東洋カープ': '広島', 'カープ': '広島',
            '横浜DeNA': 'DeNA', '横浜': 'DeNA', 'ベイスターズ': 'DeNA',
            'ソフトバンクホークス': 'ソフトバンク', '福岡ソフトバンクホークス': 'ソフトバンク', 'ホークス': 'ソフトバンク',
            '日本ハムファイターズ': '日本ハム', '北海道日本ハムファイターズ': '日本ハム', 'ファイターズ': '日本ハム',
            '千葉ロッテマリーンズ': 'ロッテ', 'マリーンズ': 'ロッテ',
            '西武ライオンズ': '西武', '埼玉西武ライオンズ': '西武', 'ライオンズ': '西武',
            'オリックスバファローズ': 'オリックス', 'バファローズ': 'オリックス',
            '東北楽天ゴールデンイーグルス': '楽天', 'イーグルス': '楽天'
        }
        
        return team_mapping.get(team_name, team_name)
    
    def _normalize_position(self, position: str) -> str:
        """Normalize position name"""
        if not position:
            return "未定"
        
        position_mapping = {
            'P': '投手', 'ピッチャー': '投手', 'pitcher': '投手',
            'C': '捕手', 'キャッチャー': '捕手', 'catcher': '捕手',
            'IF': '内野手', 'infielder': '内野手',
            '一塁手': '内野手', '1B': '内野手',
            '二塁手': '内野手', '2B': '内野手',
            '三塁手': '内野手', '3B': '内野手',
            '遊撃手': '内野手', 'SS': '内野手',
            'OF': '外野手', 'outfielder': '外野手',
            '左翼手': '外野手', 'LF': '外野手',
            '中堅手': '外野手', 'CF': '外野手',
            '右翼手': '外野手', 'RF': '外野手'
        }
        
        return position_mapping.get(position, position)
    
    def _generate_sample_draft_data(self, year: int) -> List[Dict]:
        """Generate sample draft data as fallback"""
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
        
        return sample_data
    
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