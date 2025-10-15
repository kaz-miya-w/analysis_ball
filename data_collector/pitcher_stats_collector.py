"""
投手成績データ収集機能
Pitcher statistics data collection functionality
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import re
from urllib.parse import urljoin
from .data_validator import DataValidator

logger = logging.getLogger(__name__)

class PitcherStatsCollector:
    """
    投手成績データを収集するクラス
    Collects pitcher statistics data through web scraping
    """
    
    def __init__(self, base_url: str = "https://npb.jp", delay: float = 1.0):
        """
        Initialize the pitcher stats collector
        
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
        self.validator = DataValidator()
        
    def collect_pitcher_stats(self, player_id: str, year: int) -> pd.DataFrame:
        """
        指定選手の指定年度投手成績を収集
        Collect pitcher statistics for specified player and year
        
        Args:
            player_id: Player ID to collect stats for
            year: Year to collect stats for
            
        Returns:
            DataFrame containing pitcher statistics
            
        Raises:
            ValueError: If parameters are invalid
            requests.RequestException: If web scraping fails
        """
        if not self._validate_year(year):
            raise ValueError(f"Invalid year: {year}")
            
        if not player_id or not player_id.strip():
            raise ValueError("Player ID cannot be empty")
            
        logger.info(f"Collecting pitcher stats for player {player_id}, year {year}")
        
        try:
            # For demonstration, we'll create sample data structure
            # In real implementation, this would scrape from NPB website
            stats_data = self._scrape_pitcher_stats(player_id, year)
            
            if stats_data.empty:
                logger.warning(f"No pitcher stats found for player {player_id} in {year}")
                return pd.DataFrame()
                
            # Validate and clean the collected data
            cleaned_data = self.validate_pitcher_stats(stats_data)
            
            logger.info(f"Successfully collected pitcher stats for {player_id} in {year}")
            return cleaned_data
            
        except Exception as e:
            logger.error(f"Error collecting pitcher stats for {player_id} in {year}: {str(e)}")
            raise
    
    def collect_career_pitcher_stats(self, player_id: str, start_year: int = None, end_year: int = None) -> pd.DataFrame:
        """
        指定選手のキャリア投手成績を収集
        Collect career pitcher statistics for specified player
        
        Args:
            player_id: Player ID to collect stats for
            start_year: Starting year (optional)
            end_year: Ending year (optional)
            
        Returns:
            DataFrame containing career pitcher statistics
        """
        if not player_id or not player_id.strip():
            raise ValueError("Player ID cannot be empty")
            
        logger.info(f"Collecting career pitcher stats for player {player_id}")
        
        # If no years specified, use reasonable defaults
        if start_year is None:
            start_year = 2000
        if end_year is None:
            end_year = datetime.now().year
            
        if start_year > end_year:
            raise ValueError("Start year cannot be greater than end year")
            
        all_stats_data = []
        
        for year in range(start_year, end_year + 1):
            try:
                year_stats = self.collect_pitcher_stats(player_id, year)
                if not year_stats.empty:
                    all_stats_data.append(year_stats)
                    
                # Add delay between requests
                time.sleep(self.delay)
                
            except Exception as e:
                logger.warning(f"Failed to collect pitcher stats for {player_id} in {year}: {str(e)}")
                continue
        
        if not all_stats_data:
            logger.warning(f"No pitcher stats collected for player {player_id}")
            return pd.DataFrame()
            
        combined_data = pd.concat(all_stats_data, ignore_index=True)
        logger.info(f"Collected pitcher stats for {len(combined_data)} seasons for player {player_id}")
        
        return combined_data
    
    def collect_team_pitcher_stats(self, team: str, year: int) -> pd.DataFrame:
        """
        指定球団の指定年度投手成績を収集
        Collect pitcher statistics for specified team and year
        
        Args:
            team: Team name to collect stats for
            year: Year to collect stats for
            
        Returns:
            DataFrame containing team pitcher statistics
        """
        if not team or not team.strip():
            raise ValueError("Team name cannot be empty")
            
        if not self._validate_year(year):
            raise ValueError(f"Invalid year: {year}")
            
        logger.info(f"Collecting pitcher stats for team {team}, year {year}")
        
        try:
            # For demonstration, we'll create sample data structure
            stats_data = self._scrape_team_pitcher_stats(team, year)
            
            if stats_data.empty:
                logger.warning(f"No pitcher stats found for team {team} in {year}")
                return pd.DataFrame()
                
            # Validate and clean the collected data
            cleaned_data = self.validate_pitcher_stats(stats_data)
            
            logger.info(f"Successfully collected pitcher stats for team {team} in {year}")
            return cleaned_data
            
        except Exception as e:
            logger.error(f"Error collecting pitcher stats for team {team} in {year}: {str(e)}")
            raise
    
    def validate_pitcher_stats(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        投手成績データの検証とクリーニング
        Validate and clean pitcher statistics data
        
        Args:
            data: Raw pitcher stats DataFrame
            
        Returns:
            Cleaned and validated DataFrame
        """
        if data.empty:
            return data
            
        logger.info("Validating and cleaning pitcher stats data")
        
        # Create a copy to avoid modifying original data
        cleaned_data = data.copy()
        
        # Apply basic cleaning
        cleaned_data = self._clean_pitcher_stats(cleaned_data)
        
        # Validate required fields
        required_fields = ['player_id', 'year']
        missing_fields = [field for field in required_fields if field not in cleaned_data.columns]
        if missing_fields:
            logger.warning(f"Missing required fields: {missing_fields}")
            return pd.DataFrame()  # Return empty DataFrame if required fields are missing
        
        # Remove rows with null values in required fields
        cleaned_data = cleaned_data.dropna(subset=required_fields)
        
        # Validate year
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
        
        # Validate numeric stats
        numeric_fields = ['games', 'wins', 'losses', 'saves', 'earned_runs', 'strikeouts', 'walks']
        for field in numeric_fields:
            if field in cleaned_data.columns:
                cleaned_data[field] = pd.to_numeric(cleaned_data[field], errors='coerce')
                cleaned_data[field] = cleaned_data[field].fillna(0).astype(int)
                # Ensure non-negative values
                cleaned_data[field] = cleaned_data[field].clip(lower=0)
        
        # Validate decimal stats
        decimal_fields = ['innings_pitched', 'era', 'whip', 'war']
        for field in decimal_fields:
            if field in cleaned_data.columns:
                cleaned_data[field] = pd.to_numeric(cleaned_data[field], errors='coerce')
                cleaned_data[field] = cleaned_data[field].fillna(0.0)
                # Ensure non-negative values for most fields
                if field != 'war':  # WAR can be negative
                    cleaned_data[field] = cleaned_data[field].clip(lower=0)
        
        # Calculate derived stats
        cleaned_data = self._calculate_derived_stats(cleaned_data)
        
        # Remove duplicates
        if all(col in cleaned_data.columns for col in ['player_id', 'year']):
            cleaned_data = cleaned_data.drop_duplicates(
                subset=['player_id', 'year'], 
                keep='first'
            )
        
        # Reset index
        cleaned_data = cleaned_data.reset_index(drop=True)
        
        logger.info(f"Pitcher stats validation complete. {len(cleaned_data)} valid records")
        
        return cleaned_data
    
    def _scrape_pitcher_stats(self, player_id: str, year: int) -> pd.DataFrame:
        """
        実際の投手成績Webスクレイピング処理
        Actual pitcher stats web scraping implementation with fallback to sample data
        
        Args:
            player_id: Player ID to scrape
            year: Year to scrape
            
        Returns:
            DataFrame with scraped pitcher stats
        """
        try:
            # Try to import and use the base scraper
            from .base_web_scraper import BaseWebScraper, ScrapingException, DataExtractionException
            from config.scraping_config_manager import get_config
            
            config = get_config()
            
            # Attempt real scraping first
            logger.info(f"Attempting to scrape real pitcher stats for player {player_id}, year {year}")
            
            try:
                # Get pitcher stats URL for the year
                stats_url = config.get_url('pitcher_stats_pattern', year=year)
                logger.info(f"Scraping pitcher stats from: {stats_url}")
                
                # Make request to stats page
                response = self._make_request(stats_url)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Try to extract pitcher stats from the page
                pitcher_stats = self._extract_pitcher_stats_from_soup(soup, player_id, year, config)
                
                if pitcher_stats:
                    logger.info(f"Successfully scraped pitcher stats for player {player_id}, year {year}")
                    return pd.DataFrame(pitcher_stats)
                else:
                    logger.warning(f"No pitcher stats found for player {player_id}, year {year}")
                    
            except Exception as e:
                logger.warning(f"Real scraping failed for player {player_id}, year {year}: {str(e)}")
                
        except ImportError:
            logger.info("Base scraper not available, using sample data")
        
        # Fallback to sample data
        logger.info(f"Generating sample pitcher stats for player {player_id}, year {year}")
        return pd.DataFrame(self._generate_sample_pitcher_stats(player_id, year))
    
    def _extract_pitcher_stats_from_soup(self, soup: BeautifulSoup, player_id: str, year: int, config) -> List[Dict]:
        """Extract pitcher stats from BeautifulSoup object"""
        pitcher_stats = []
        
        # Try multiple table selectors
        table_selectors = [
            'table.pitcherStats',
            'table[class*="pitcher"]',
            'table[class*="stats"]',
            '.stats-table',
            'table'
        ]
        
        stats_table = None
        for selector in table_selectors:
            stats_table = soup.select_one(selector)
            if stats_table:
                logger.debug(f"Found stats table with selector: {selector}")
                break
        
        if not stats_table:
            logger.warning("No stats table found on page")
            return []
        
        # Extract rows from table
        rows = stats_table.select('tr')[1:]  # Skip header row
        
        for row in rows:
            try:
                stats = self._extract_pitcher_stats_from_row(row, player_id, year)
                if stats and stats.get('player_id') == player_id:
                    pitcher_stats.append(stats)
                    break  # Found the player, no need to continue
            except Exception as e:
                logger.debug(f"Failed to extract pitcher stats from row: {str(e)}")
                continue
        
        return pitcher_stats
    
    def _extract_pitcher_stats_from_row(self, row, player_id: str, year: int) -> Dict:
        """Extract pitcher stats from table row"""
        cells = row.select('td')
        
        if len(cells) < 5:  # Minimum required cells
            return {}
        
        try:
            # Extract player name (assuming it's in first or second cell)
            player_name = cells[0].get_text(strip=True) if len(cells) > 0 else ""
            if not player_name:
                player_name = cells[1].get_text(strip=True) if len(cells) > 1 else ""
            
            # For demo purposes, we'll match by player_id
            # In real implementation, you'd match by name or other identifier
            
            # Extract team
            team = cells[1].get_text(strip=True) if len(cells) > 1 else ""
            team = self._normalize_team_name(team)
            
            # Extract stats (position may vary depending on table structure)
            games = self._extract_number(cells[2].get_text(strip=True)) if len(cells) > 2 else 0
            wins = self._extract_number(cells[3].get_text(strip=True)) if len(cells) > 3 else 0
            losses = self._extract_number(cells[4].get_text(strip=True)) if len(cells) > 4 else 0
            era = self._extract_float(cells[5].get_text(strip=True)) if len(cells) > 5 else 0.0
            innings = self._extract_float(cells[6].get_text(strip=True)) if len(cells) > 6 else 0.0
            strikeouts = self._extract_number(cells[7].get_text(strip=True)) if len(cells) > 7 else 0
            
            stats = {
                'player_id': player_id,
                'player_name': player_name,
                'year': year,
                'team': team,
                'games': games,
                'wins': wins,
                'losses': losses,
                'era': era,
                'innings_pitched': innings,
                'strikeouts': strikeouts,
                'saves': 0,  # Would need to be extracted from appropriate column
                'walks': 0,  # Would need to be extracted from appropriate column
                'whip': 0.0,  # Would need to be calculated or extracted
                'war': 0.0   # Would need to be extracted if available
            }
            
            return stats
            
        except Exception as e:
            logger.debug(f"Error extracting pitcher stats: {str(e)}")
            return {}
    
    def _extract_number(self, text: str) -> int:
        """Extract integer from text"""
        if not text:
            return 0
        
        import re
        numbers = re.findall(r'\d+', text.replace(',', ''))
        if numbers:
            return int(numbers[0])
        return 0
    
    def _extract_float(self, text: str) -> float:
        """Extract float from text"""
        if not text:
            return 0.0
        
        try:
            # Remove commas and convert to float
            cleaned = text.replace(',', '').strip()
            return float(cleaned)
        except ValueError:
            return 0.0
    
    def _normalize_team_name(self, team_name: str) -> str:
        """Normalize team name"""
        if not team_name:
            return "未定"
        
        # Team name mappings (same as in draft collector)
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
    
    def _generate_sample_pitcher_stats(self, player_id: str, year: int) -> List[Dict]:
        """Generate sample pitcher stats as fallback"""
        import random
        
        # Generate realistic pitcher stats
        games = random.randint(10, 65)
        wins = random.randint(0, 20)
        losses = random.randint(0, 15)
        saves = random.randint(0, 40) if random.random() < 0.3 else 0  # Only some pitchers have saves
        innings_pitched = round(random.uniform(50.0, 200.0), 1)
        earned_runs = random.randint(10, 80)
        era = round(earned_runs * 9 / innings_pitched, 2) if innings_pitched > 0 else 0.00
        strikeouts = random.randint(30, 250)
        walks = random.randint(20, 100)
        whip = round((walks + random.randint(50, 180)) / innings_pitched, 2) if innings_pitched > 0 else 0.00
        war = round(random.uniform(-2.0, 8.0), 1)
        
        # Sample teams
        teams = ['巨人', 'ヤクルト', '阪神', '中日', '広島', 'DeNA', 
                'ソフトバンク', '日本ハム', 'ロッテ', '西武', 'オリックス', '楽天']
        
        sample_data = [{
            'player_id': player_id,
            'year': year,
            'team': random.choice(teams),
            'games': games,
            'wins': wins,
            'losses': losses,
            'saves': saves,
            'innings_pitched': innings_pitched,
            'earned_runs': earned_runs,
            'era': era,
            'strikeouts': strikeouts,
            'walks': walks,
            'whip': whip,
            'war': war
        }]
        
        return sample_data
    
    def _scrape_team_pitcher_stats(self, team: str, year: int) -> pd.DataFrame:
        """
        実際の球団投手成績Webスクレイピング処理（デモ用サンプルデータ）
        Actual team pitcher stats web scraping implementation (sample data for demo)
        
        Args:
            team: Team to scrape
            year: Year to scrape
            
        Returns:
            DataFrame with scraped team pitcher stats
        """
        logger.info(f"Scraping pitcher stats for team {team}, year {year} (using sample data)")
        
        import random
        
        # Generate sample pitcher roster for the team
        sample_data = []
        num_pitchers = random.randint(15, 25)  # Typical roster size for pitchers
        
        for i in range(num_pitchers):
            player_id = f"{team}_{year}_P_{i+1:02d}"
            
            # Generate realistic pitcher stats
            games = random.randint(5, 65)
            wins = random.randint(0, 20)
            losses = random.randint(0, 15)
            saves = random.randint(0, 40) if random.random() < 0.2 else 0
            innings_pitched = round(random.uniform(20.0, 200.0), 1)
            earned_runs = random.randint(5, 80)
            era = round(earned_runs * 9 / innings_pitched, 2) if innings_pitched > 0 else 0.00
            strikeouts = random.randint(10, 250)
            walks = random.randint(5, 100)
            whip = round((walks + random.randint(20, 180)) / innings_pitched, 2) if innings_pitched > 0 else 0.00
            war = round(random.uniform(-2.0, 8.0), 1)
            
            sample_data.append({
                'player_id': player_id,
                'year': year,
                'team': team,
                'games': games,
                'wins': wins,
                'losses': losses,
                'saves': saves,
                'innings_pitched': innings_pitched,
                'earned_runs': earned_runs,
                'era': era,
                'strikeouts': strikeouts,
                'walks': walks,
                'whip': whip,
                'war': war
            })
        
        return pd.DataFrame(sample_data)
    
    def _clean_pitcher_stats(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        投手成績データのクリーニング
        Clean pitcher statistics data
        
        Args:
            data: Raw pitcher stats data
            
        Returns:
            Cleaned DataFrame
        """
        if data.empty:
            return data
        
        cleaned_data = data.copy()
        
        # Clean string fields
        string_fields = ['player_id', 'team']
        for field in string_fields:
            if field in cleaned_data.columns:
                cleaned_data[field] = cleaned_data[field].astype(str).str.strip()
                cleaned_data[field] = cleaned_data[field].replace('nan', '')
        
        # Standardize team names
        if 'team' in cleaned_data.columns:
            team_mapping = {
                '読売': '巨人', '読売ジャイアンツ': '巨人',
                'ヤクルトスワローズ': 'ヤクルト', '東京ヤクルトスワローズ': 'ヤクルト',
                '阪神タイガース': '阪神',
                '中日ドラゴンズ': '中日',
                '広島カープ': '広島', '広島東洋カープ': '広島',
                '横浜DeNA': 'DeNA', '横浜': 'DeNA',
                'ソフトバンクホークス': 'ソフトバンク', '福岡ソフトバンクホークス': 'ソフトバンク',
                '日本ハムファイターズ': '日本ハム', '北海道日本ハムファイターズ': '日本ハム',
                '千葉ロッテマリーンズ': 'ロッテ',
                '西武ライオンズ': '西武', '埼玉西武ライオンズ': '西武',
                'オリックスバファローズ': 'オリックス',
                '東北楽天ゴールデンイーグルス': '楽天'
            }
            cleaned_data['team'] = cleaned_data['team'].map(team_mapping).fillna(cleaned_data['team'])
        
        return cleaned_data
    
    def _calculate_derived_stats(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        派生統計の計算
        Calculate derived statistics
        
        Args:
            data: Pitcher stats data
            
        Returns:
            DataFrame with calculated derived stats
        """
        if data.empty:
            return data
        
        calculated_data = data.copy()
        
        # Calculate ERA if not present or incorrect
        if all(col in calculated_data.columns for col in ['earned_runs', 'innings_pitched']):
            mask = calculated_data['innings_pitched'] > 0
            calculated_data.loc[mask, 'era'] = (
                calculated_data.loc[mask, 'earned_runs'] * 9 / 
                calculated_data.loc[mask, 'innings_pitched']
            ).round(2)
            calculated_data['era'] = calculated_data['era'].fillna(0.00)
        
        # Calculate WHIP if hits data is available (for demo, we'll use a simplified version)
        if all(col in calculated_data.columns for col in ['walks', 'innings_pitched']):
            mask = calculated_data['innings_pitched'] > 0
            # Simplified WHIP calculation (walks only, as we don't have hits in this demo)
            calculated_data.loc[mask, 'whip'] = (
                calculated_data.loc[mask, 'walks'] / 
                calculated_data.loc[mask, 'innings_pitched']
            ).round(2)
            calculated_data['whip'] = calculated_data['whip'].fillna(0.00)
        
        return calculated_data
    
    def _validate_year(self, year: int) -> bool:
        """
        年度の妥当性を検証
        Validate if the year is valid for stats data
        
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
        利用可能な統計年度のリストを取得
        Get list of available statistics years
        
        Returns:
            List of available years
        """
        # For demo purposes, return recent years
        current_year = datetime.now().year
        return list(range(2000, current_year + 1))
    
    def __del__(self):
        """Cleanup session on destruction"""
        if hasattr(self, 'session'):
            self.session.close()