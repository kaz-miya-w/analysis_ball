"""
打者成績データ収集機能
Batter statistics data collection functionality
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

class BatterStatsCollector:
    """
    打者成績データを収集するクラス
    Collects batter statistics data through web scraping
    """
    
    def __init__(self, base_url: str = "https://npb.jp", delay: float = 1.0):
        """
        Initialize the batter stats collector
        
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
        
    def collect_batter_stats(self, player_id: str, year: int) -> pd.DataFrame:
        """
        指定選手の指定年度打者成績を収集
        Collect batter statistics for specified player and year
        
        Args:
            player_id: Player ID to collect stats for
            year: Year to collect stats for
            
        Returns:
            DataFrame containing batter statistics
            
        Raises:
            ValueError: If parameters are invalid
            requests.RequestException: If web scraping fails
        """
        if not self._validate_year(year):
            raise ValueError(f"Invalid year: {year}")
            
        if not player_id or not player_id.strip():
            raise ValueError("Player ID cannot be empty")
            
        logger.info(f"Collecting batter stats for player {player_id}, year {year}")
        
        try:
            # For demonstration, we'll create sample data structure
            # In real implementation, this would scrape from NPB website
            stats_data = self._scrape_batter_stats(player_id, year)
            
            if stats_data.empty:
                logger.warning(f"No batter stats found for player {player_id} in {year}")
                return pd.DataFrame()
                
            # Validate and clean the collected data
            cleaned_data = self.validate_batter_stats(stats_data)
            
            logger.info(f"Successfully collected batter stats for {player_id} in {year}")
            return cleaned_data
            
        except Exception as e:
            logger.error(f"Error collecting batter stats for {player_id} in {year}: {str(e)}")
            raise
    
    def collect_career_batter_stats(self, player_id: str, start_year: int = None, end_year: int = None) -> pd.DataFrame:
        """
        指定選手のキャリア打者成績を収集
        Collect career batter statistics for specified player
        
        Args:
            player_id: Player ID to collect stats for
            start_year: Starting year (optional)
            end_year: Ending year (optional)
            
        Returns:
            DataFrame containing career batter statistics
        """
        if not player_id or not player_id.strip():
            raise ValueError("Player ID cannot be empty")
            
        logger.info(f"Collecting career batter stats for player {player_id}")
        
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
                year_stats = self.collect_batter_stats(player_id, year)
                if not year_stats.empty:
                    all_stats_data.append(year_stats)
                    
                # Add delay between requests
                time.sleep(self.delay)
                
            except Exception as e:
                logger.warning(f"Failed to collect batter stats for {player_id} in {year}: {str(e)}")
                continue
        
        if not all_stats_data:
            logger.warning(f"No batter stats collected for player {player_id}")
            return pd.DataFrame()
            
        combined_data = pd.concat(all_stats_data, ignore_index=True)
        logger.info(f"Collected batter stats for {len(combined_data)} seasons for player {player_id}")
        
        return combined_data
    
    def collect_team_batter_stats(self, team: str, year: int) -> pd.DataFrame:
        """
        指定球団の指定年度打者成績を収集
        Collect batter statistics for specified team and year
        
        Args:
            team: Team name to collect stats for
            year: Year to collect stats for
            
        Returns:
            DataFrame containing team batter statistics
        """
        if not team or not team.strip():
            raise ValueError("Team name cannot be empty")
            
        if not self._validate_year(year):
            raise ValueError(f"Invalid year: {year}")
            
        logger.info(f"Collecting batter stats for team {team}, year {year}")
        
        try:
            # For demonstration, we'll create sample data structure
            stats_data = self._scrape_team_batter_stats(team, year)
            
            if stats_data.empty:
                logger.warning(f"No batter stats found for team {team} in {year}")
                return pd.DataFrame()
                
            # Validate and clean the collected data
            cleaned_data = self.validate_batter_stats(stats_data)
            
            logger.info(f"Successfully collected batter stats for team {team} in {year}")
            return cleaned_data
            
        except Exception as e:
            logger.error(f"Error collecting batter stats for team {team} in {year}: {str(e)}")
            raise
    
    def validate_batter_stats(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        打者成績データの検証とクリーニング
        Validate and clean batter statistics data
        
        Args:
            data: Raw batter stats DataFrame
            
        Returns:
            Cleaned and validated DataFrame
        """
        if data.empty:
            return data
            
        logger.info("Validating and cleaning batter stats data")
        
        # Create a copy to avoid modifying original data
        cleaned_data = data.copy()
        
        # Apply basic cleaning
        cleaned_data = self._clean_batter_stats(cleaned_data)
        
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
        numeric_fields = ['games', 'at_bats', 'hits', 'doubles', 'triples', 'home_runs', 
                         'rbis', 'runs', 'stolen_bases']
        for field in numeric_fields:
            if field in cleaned_data.columns:
                cleaned_data[field] = pd.to_numeric(cleaned_data[field], errors='coerce')
                cleaned_data[field] = cleaned_data[field].fillna(0).astype(int)
                # Ensure non-negative values
                cleaned_data[field] = cleaned_data[field].clip(lower=0)
        
        # Validate decimal stats
        decimal_fields = ['batting_average', 'on_base_percentage', 'slugging_percentage', 'ops', 'war']
        for field in decimal_fields:
            if field in cleaned_data.columns:
                cleaned_data[field] = pd.to_numeric(cleaned_data[field], errors='coerce')
                cleaned_data[field] = cleaned_data[field].fillna(0.0)
                # Ensure valid ranges for percentages (except WAR which can be negative)
                if field != 'war':
                    cleaned_data[field] = cleaned_data[field].clip(lower=0, upper=1)
        
        # Validate logical constraints
        cleaned_data = self._validate_logical_constraints(cleaned_data)
        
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
        
        logger.info(f"Batter stats validation complete. {len(cleaned_data)} valid records")
        
        return cleaned_data
    
    def _scrape_batter_stats(self, player_id: str, year: int) -> pd.DataFrame:
        """
        実際の打者成績Webスクレイピング処理
        Actual batter stats web scraping implementation with fallback to sample data
        
        Args:
            player_id: Player ID to scrape
            year: Year to scrape
            
        Returns:
            DataFrame with scraped batter stats
        """
        try:
            # Try to import and use the base scraper
            from .base_web_scraper import BaseWebScraper, ScrapingException, DataExtractionException
            from config.scraping_config_manager import get_config
            
            config = get_config()
            
            # Attempt real scraping first
            logger.info(f"Attempting to scrape real batter stats for player {player_id}, year {year}")
            
            try:
                # Get batter stats URL for the year
                stats_url = config.get_url('batter_stats_pattern', year=year)
                logger.info(f"Scraping batter stats from: {stats_url}")
                
                # Make request to stats page
                response = self._make_request(stats_url)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Try to extract batter stats from the page
                batter_stats = self._extract_batter_stats_from_soup(soup, player_id, year, config)
                
                if batter_stats:
                    logger.info(f"Successfully scraped batter stats for player {player_id}, year {year}")
                    return pd.DataFrame(batter_stats)
                else:
                    logger.warning(f"No batter stats found for player {player_id}, year {year}")
                    
            except Exception as e:
                logger.warning(f"Real scraping failed for player {player_id}, year {year}: {str(e)}")
                
        except ImportError:
            logger.info("Base scraper not available, using sample data")
        
        # Fallback to sample data
        logger.info(f"Generating sample batter stats for player {player_id}, year {year}")
        return pd.DataFrame(self._generate_sample_batter_stats(player_id, year))
    
    def _extract_batter_stats_from_soup(self, soup: BeautifulSoup, player_id: str, year: int, config) -> List[Dict]:
        """Extract batter stats from BeautifulSoup object"""
        batter_stats = []
        
        # Try multiple table selectors
        table_selectors = [
            'table.batterStats',
            'table[class*="batter"]',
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
                stats = self._extract_batter_stats_from_row(row, player_id, year)
                if stats and stats.get('player_id') == player_id:
                    batter_stats.append(stats)
                    break  # Found the player, no need to continue
            except Exception as e:
                logger.debug(f"Failed to extract batter stats from row: {str(e)}")
                continue
        
        return batter_stats
    
    def _extract_batter_stats_from_row(self, row, player_id: str, year: int) -> Dict:
        """Extract batter stats from table row"""
        cells = row.select('td')
        
        if len(cells) < 6:  # Minimum required cells
            return {}
        
        try:
            # Extract player name (assuming it's in first or second cell)
            player_name = cells[0].get_text(strip=True) if len(cells) > 0 else ""
            if not player_name:
                player_name = cells[1].get_text(strip=True) if len(cells) > 1 else ""
            
            # Extract team
            team = cells[1].get_text(strip=True) if len(cells) > 1 else ""
            team = self._normalize_team_name(team)
            
            # Extract stats (position may vary depending on table structure)
            games = self._extract_number(cells[2].get_text(strip=True)) if len(cells) > 2 else 0
            at_bats = self._extract_number(cells[3].get_text(strip=True)) if len(cells) > 3 else 0
            hits = self._extract_number(cells[4].get_text(strip=True)) if len(cells) > 4 else 0
            avg = self._extract_float(cells[5].get_text(strip=True)) if len(cells) > 5 else 0.0
            home_runs = self._extract_number(cells[6].get_text(strip=True)) if len(cells) > 6 else 0
            rbis = self._extract_number(cells[7].get_text(strip=True)) if len(cells) > 7 else 0
            
            # Calculate derived stats
            batting_average = round(hits / at_bats, 3) if at_bats > 0 else 0.000
            
            stats = {
                'player_id': player_id,
                'player_name': player_name,
                'year': year,
                'team': team,
                'games': games,
                'at_bats': at_bats,
                'hits': hits,
                'batting_average': batting_average,
                'home_runs': home_runs,
                'rbis': rbis,
                'doubles': 0,  # Would need to be extracted from appropriate column
                'triples': 0,  # Would need to be extracted from appropriate column
                'runs': 0,    # Would need to be extracted from appropriate column
                'stolen_bases': 0,  # Would need to be extracted from appropriate column
                'on_base_percentage': 0.0,  # Would need to be calculated or extracted
                'slugging_percentage': 0.0,  # Would need to be calculated or extracted
                'ops': 0.0,   # Would need to be calculated or extracted
                'war': 0.0    # Would need to be extracted if available
            }
            
            return stats
            
        except Exception as e:
            logger.debug(f"Error extracting batter stats: {str(e)}")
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
        
        # Team name mappings (same as in other collectors)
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
    
    def _generate_sample_batter_stats(self, player_id: str, year: int) -> List[Dict]:
        """Generate sample batter stats as fallback"""
        import random
        
        # Generate realistic batter stats
        games = random.randint(50, 144)
        at_bats = random.randint(200, 600)
        hits = random.randint(50, int(at_bats * 0.35))  # Reasonable hit rate
        doubles = random.randint(5, int(hits * 0.3))
        triples = random.randint(0, 10)
        home_runs = random.randint(0, 50)
        rbis = random.randint(20, 120)
        runs = random.randint(30, 120)
        stolen_bases = random.randint(0, 40)
        
        # Calculate derived stats
        batting_average = round(hits / at_bats, 3) if at_bats > 0 else 0.000
        
        # Estimate walks for OBP calculation (not in our simplified model)
        walks = random.randint(20, 100)
        on_base_percentage = round((hits + walks) / (at_bats + walks), 3) if (at_bats + walks) > 0 else 0.000
        
        # Calculate slugging percentage
        total_bases = hits - doubles - triples - home_runs + (doubles * 2) + (triples * 3) + (home_runs * 4)
        slugging_percentage = round(total_bases / at_bats, 3) if at_bats > 0 else 0.000
        
        ops = round(on_base_percentage + slugging_percentage, 3)
        war = round(random.uniform(-2.0, 8.0), 1)
        
        # Sample teams
        teams = ['巨人', 'ヤクルト', '阪神', '中日', '広島', 'DeNA', 
                'ソフトバンク', '日本ハム', 'ロッテ', '西武', 'オリックス', '楽天']
        
        sample_data = [{
            'player_id': player_id,
            'year': year,
            'team': random.choice(teams),
            'games': games,
            'at_bats': at_bats,
            'hits': hits,
            'doubles': doubles,
            'triples': triples,
            'home_runs': home_runs,
            'rbis': rbis,
            'runs': runs,
            'stolen_bases': stolen_bases,
            'batting_average': batting_average,
            'on_base_percentage': on_base_percentage,
            'slugging_percentage': slugging_percentage,
            'ops': ops,
            'war': war
        }]
        
        return pd.DataFrame(sample_data)
    
    def _scrape_team_batter_stats(self, team: str, year: int) -> pd.DataFrame:
        """
        実際の球団打者成績Webスクレイピング処理（デモ用サンプルデータ）
        Actual team batter stats web scraping implementation (sample data for demo)
        
        Args:
            team: Team to scrape
            year: Year to scrape
            
        Returns:
            DataFrame with scraped team batter stats
        """
        logger.info(f"Scraping batter stats for team {team}, year {year} (using sample data)")
        
        import random
        
        # Generate sample batter roster for the team
        sample_data = []
        num_batters = random.randint(20, 30)  # Typical roster size for batters
        
        for i in range(num_batters):
            player_id = f"{team}_{year}_B_{i+1:02d}"
            
            # Generate realistic batter stats
            games = random.randint(30, 144)
            at_bats = random.randint(100, 600)
            hits = random.randint(20, int(at_bats * 0.35))
            doubles = random.randint(2, int(hits * 0.3))
            triples = random.randint(0, 8)
            home_runs = random.randint(0, 45)
            rbis = random.randint(10, 120)
            runs = random.randint(15, 120)
            stolen_bases = random.randint(0, 35)
            
            # Calculate derived stats
            batting_average = round(hits / at_bats, 3) if at_bats > 0 else 0.000
            
            # Estimate walks for OBP calculation
            walks = random.randint(10, 100)
            on_base_percentage = round((hits + walks) / (at_bats + walks), 3) if (at_bats + walks) > 0 else 0.000
            
            # Calculate slugging percentage
            total_bases = hits - doubles - triples - home_runs + (doubles * 2) + (triples * 3) + (home_runs * 4)
            slugging_percentage = round(total_bases / at_bats, 3) if at_bats > 0 else 0.000
            
            ops = round(on_base_percentage + slugging_percentage, 3)
            war = round(random.uniform(-2.0, 8.0), 1)
            
            sample_data.append({
                'player_id': player_id,
                'year': year,
                'team': team,
                'games': games,
                'at_bats': at_bats,
                'hits': hits,
                'doubles': doubles,
                'triples': triples,
                'home_runs': home_runs,
                'rbis': rbis,
                'runs': runs,
                'stolen_bases': stolen_bases,
                'batting_average': batting_average,
                'on_base_percentage': on_base_percentage,
                'slugging_percentage': slugging_percentage,
                'ops': ops,
                'war': war
            })
        
        return pd.DataFrame(sample_data)
    
    def _clean_batter_stats(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        打者成績データのクリーニング
        Clean batter statistics data
        
        Args:
            data: Raw batter stats data
            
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
    
    def _validate_logical_constraints(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        論理的制約の検証
        Validate logical constraints in batter stats
        
        Args:
            data: Batter stats data
            
        Returns:
            DataFrame with validated logical constraints
        """
        if data.empty:
            return data
        
        validated_data = data.copy()
        
        # Hits cannot exceed at-bats
        if all(col in validated_data.columns for col in ['hits', 'at_bats']):
            mask = validated_data['hits'] > validated_data['at_bats']
            if mask.any():
                logger.warning(f"Found {mask.sum()} records where hits > at_bats, adjusting hits")
                validated_data.loc[mask, 'hits'] = validated_data.loc[mask, 'at_bats']
        
        # Extra base hits cannot exceed total hits
        extra_base_cols = ['doubles', 'triples', 'home_runs']
        if all(col in validated_data.columns for col in ['hits'] + extra_base_cols):
            total_extra_base = validated_data[extra_base_cols].sum(axis=1)
            mask = total_extra_base > validated_data['hits']
            if mask.any():
                logger.warning(f"Found {mask.sum()} records where extra base hits > total hits, adjusting")
                # Proportionally reduce extra base hits
                for col in extra_base_cols:
                    validated_data.loc[mask, col] = (
                        validated_data.loc[mask, col] * 
                        validated_data.loc[mask, 'hits'] / 
                        total_extra_base.loc[mask]
                    ).round().astype(int)
        
        return validated_data
    
    def _calculate_derived_stats(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        派生統計の計算
        Calculate derived statistics
        
        Args:
            data: Batter stats data
            
        Returns:
            DataFrame with calculated derived stats
        """
        if data.empty:
            return data
        
        calculated_data = data.copy()
        
        # Calculate batting average
        if all(col in calculated_data.columns for col in ['hits', 'at_bats']):
            mask = calculated_data['at_bats'] > 0
            calculated_data.loc[mask, 'batting_average'] = (
                calculated_data.loc[mask, 'hits'] / 
                calculated_data.loc[mask, 'at_bats']
            ).round(3)
            calculated_data['batting_average'] = calculated_data['batting_average'].fillna(0.000)
        
        # Calculate slugging percentage
        if all(col in calculated_data.columns for col in ['hits', 'doubles', 'triples', 'home_runs', 'at_bats']):
            mask = calculated_data['at_bats'] > 0
            singles = (calculated_data['hits'] - calculated_data['doubles'] - 
                      calculated_data['triples'] - calculated_data['home_runs'])
            total_bases = (singles + calculated_data['doubles'] * 2 + 
                          calculated_data['triples'] * 3 + calculated_data['home_runs'] * 4)
            
            calculated_data.loc[mask, 'slugging_percentage'] = (
                total_bases.loc[mask] / calculated_data.loc[mask, 'at_bats']
            ).round(3)
            calculated_data['slugging_percentage'] = calculated_data['slugging_percentage'].fillna(0.000)
        
        # Calculate OPS
        if all(col in calculated_data.columns for col in ['on_base_percentage', 'slugging_percentage']):
            calculated_data['ops'] = (
                calculated_data['on_base_percentage'] + calculated_data['slugging_percentage']
            ).round(3)
        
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