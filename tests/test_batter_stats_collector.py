"""
Unit tests for BatterStatsCollector
"""
import pytest
import pandas as pd
from unittest.mock import Mock, patch
from datetime import datetime
import sys
import os

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_collector.batter_stats_collector import BatterStatsCollector

class TestBatterStatsCollector:
    """Test cases for BatterStatsCollector"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.collector = BatterStatsCollector()
        self.sample_player_id = "test_player_001"
        self.sample_year = 2023
        self.sample_team = "巨人"
    
    def test_init(self):
        """Test collector initialization"""
        collector = BatterStatsCollector(base_url="https://test.com", delay=2.0)
        assert collector.base_url == "https://test.com"
        assert collector.delay == 2.0
        assert collector.session is not None
        assert collector.validator is not None
    
    def test_collect_batter_stats_valid_input(self):
        """Test collecting batter stats with valid input"""
        result = self.collector.collect_batter_stats(self.sample_player_id, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert 'player_id' in result.columns
        assert 'year' in result.columns
        assert result.iloc[0]['player_id'] == self.sample_player_id
        assert result.iloc[0]['year'] == self.sample_year
    
    def test_collect_batter_stats_invalid_year(self):
        """Test collecting batter stats with invalid year"""
        with pytest.raises(ValueError, match="Invalid year"):
            self.collector.collect_batter_stats(self.sample_player_id, 1900)
        
        with pytest.raises(ValueError, match="Invalid year"):
            self.collector.collect_batter_stats(self.sample_player_id, 2050)
    
    def test_collect_batter_stats_empty_player_id(self):
        """Test collecting batter stats with empty player ID"""
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.collector.collect_batter_stats("", self.sample_year)
        
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.collector.collect_batter_stats("   ", self.sample_year)
    
    def test_collect_career_batter_stats(self):
        """Test collecting career batter stats"""
        result = self.collector.collect_career_batter_stats(
            self.sample_player_id, 
            start_year=2020, 
            end_year=2022
        )
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == 3  # 3 years of data
        assert all(result['player_id'] == self.sample_player_id)
        assert sorted(result['year'].tolist()) == [2020, 2021, 2022]
    
    def test_collect_career_batter_stats_invalid_years(self):
        """Test collecting career batter stats with invalid year range"""
        with pytest.raises(ValueError, match="Start year cannot be greater than end year"):
            self.collector.collect_career_batter_stats(
                self.sample_player_id, 
                start_year=2022, 
                end_year=2020
            )
    
    def test_collect_career_batter_stats_empty_player_id(self):
        """Test collecting career batter stats with empty player ID"""
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.collector.collect_career_batter_stats("")
    
    def test_collect_team_batter_stats(self):
        """Test collecting team batter stats"""
        result = self.collector.collect_team_batter_stats(self.sample_team, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert all(result['team'] == self.sample_team)
        assert all(result['year'] == self.sample_year)
        assert len(result) >= 20  # Should have multiple batters
    
    def test_collect_team_batter_stats_invalid_team(self):
        """Test collecting team batter stats with invalid team"""
        with pytest.raises(ValueError, match="Team name cannot be empty"):
            self.collector.collect_team_batter_stats("", self.sample_year)
    
    def test_collect_team_batter_stats_invalid_year(self):
        """Test collecting team batter stats with invalid year"""
        with pytest.raises(ValueError, match="Invalid year"):
            self.collector.collect_team_batter_stats(self.sample_team, 1900)
    
    def test_validate_batter_stats_empty_dataframe(self):
        """Test validating empty DataFrame"""
        empty_df = pd.DataFrame()
        result = self.collector.validate_batter_stats(empty_df)
        assert result.empty
    
    def test_validate_batter_stats_valid_data(self):
        """Test validating valid batter stats data"""
        sample_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'team': '巨人',
            'games': 120,
            'at_bats': 400,
            'hits': 120,
            'doubles': 20,
            'triples': 3,
            'home_runs': 15,
            'rbis': 60,
            'runs': 70,
            'stolen_bases': 10,
            'batting_average': 0.300,
            'on_base_percentage': 0.350,
            'slugging_percentage': 0.450,
            'ops': 0.800,
            'war': 3.5
        }])
        
        result = self.collector.validate_batter_stats(sample_data)
        
        assert not result.empty
        assert len(result) == 1
        assert result.iloc[0]['player_id'] == 'test_player'
        assert result.iloc[0]['year'] == 2023
    
    def test_validate_batter_stats_invalid_data(self):
        """Test validating invalid batter stats data"""
        sample_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 1800,  # Invalid year
            'games': -5,   # Negative games
            'at_bats': 'invalid',  # Non-numeric at_bats
            'batting_average': 2.0  # Invalid batting average > 1
        }])
        
        result = self.collector.validate_batter_stats(sample_data)
        
        # Should be empty due to invalid year
        assert result.empty
    
    def test_validate_batter_stats_missing_required_fields(self):
        """Test validating data with missing required fields"""
        sample_data = pd.DataFrame([{
            'team': '巨人',
            'games': 120
            # Missing player_id and year
        }])
        
        result = self.collector.validate_batter_stats(sample_data)
        assert result.empty
    
    def test_validate_batter_stats_data_cleaning(self):
        """Test data cleaning during validation"""
        sample_data = pd.DataFrame([{
            'player_id': '  test_player  ',  # Whitespace
            'year': 2023,
            'team': '読売ジャイアンツ',  # Should be standardized to '巨人'
            'games': '120',  # String number
            'at_bats': 400,
            'hits': None,   # Null value
            'batting_average': '0.300'   # String decimal
        }])
        
        result = self.collector.validate_batter_stats(sample_data)
        
        assert not result.empty
        assert result.iloc[0]['player_id'] == 'test_player'  # Trimmed
        assert result.iloc[0]['team'] == '巨人'  # Standardized
        assert result.iloc[0]['games'] == 120  # Converted to int
        assert result.iloc[0]['hits'] == 0  # Filled null with 0
        assert result.iloc[0]['batting_average'] == 0.000  # Recalculated from hits/at_bats (0/400)
    
    def test_validate_logical_constraints_hits_exceed_at_bats(self):
        """Test validation of logical constraint: hits > at_bats"""
        sample_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'at_bats': 100,
            'hits': 150  # Invalid: hits > at_bats
        }])
        
        result = self.collector.validate_batter_stats(sample_data)
        
        assert not result.empty
        # Hits should be adjusted to not exceed at_bats
        assert result.iloc[0]['hits'] <= result.iloc[0]['at_bats']
    
    def test_validate_logical_constraints_extra_base_hits(self):
        """Test validation of logical constraint: extra base hits > total hits"""
        sample_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'at_bats': 400,
            'hits': 100,
            'doubles': 50,
            'triples': 30,
            'home_runs': 40  # Total extra base hits = 120 > hits = 100
        }])
        
        result = self.collector.validate_batter_stats(sample_data)
        
        assert not result.empty
        # Extra base hits should be adjusted
        total_extra_base = result.iloc[0]['doubles'] + result.iloc[0]['triples'] + result.iloc[0]['home_runs']
        assert total_extra_base <= result.iloc[0]['hits']
    
    def test_validate_year(self):
        """Test year validation"""
        assert self.collector._validate_year(2023) == True
        assert self.collector._validate_year(1936) == True
        assert self.collector._validate_year(datetime.now().year) == True
        assert self.collector._validate_year(1935) == False
        assert self.collector._validate_year(2050) == False
    
    def test_get_available_years(self):
        """Test getting available years"""
        years = self.collector.get_available_years()
        assert isinstance(years, list)
        assert len(years) > 0
        assert 2000 in years
        assert datetime.now().year in years
    
    def test_scrape_batter_stats_sample_data(self):
        """Test scraping batter stats returns valid sample data"""
        result = self.collector._scrape_batter_stats(self.sample_player_id, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == 1
        
        # Check required columns exist
        required_columns = ['player_id', 'year', 'team', 'games', 'at_bats', 'hits']
        for col in required_columns:
            assert col in result.columns
        
        # Check data types and ranges
        row = result.iloc[0]
        assert row['player_id'] == self.sample_player_id
        assert row['year'] == self.sample_year
        assert pd.api.types.is_integer(row['games']) and row['games'] >= 0
        assert pd.api.types.is_integer(row['at_bats']) and row['at_bats'] >= 0
        assert pd.api.types.is_integer(row['hits']) and row['hits'] >= 0
        assert row['hits'] <= row['at_bats']  # Logical constraint
    
    def test_scrape_team_batter_stats_sample_data(self):
        """Test scraping team batter stats returns valid sample data"""
        result = self.collector._scrape_team_batter_stats(self.sample_team, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) >= 20  # Should have multiple batters
        
        # Check all rows have correct team and year
        assert all(result['team'] == self.sample_team)
        assert all(result['year'] == self.sample_year)
        
        # Check player IDs are unique
        assert len(result['player_id'].unique()) == len(result)
        
        # Check logical constraints
        assert all(result['hits'] <= result['at_bats'])
    
    def test_clean_batter_stats(self):
        """Test batter stats cleaning"""
        sample_data = pd.DataFrame([{
            'player_id': '  test_player  ',
            'team': '読売ジャイアンツ',
            'year': 2023
        }])
        
        result = self.collector._clean_batter_stats(sample_data)
        
        assert result.iloc[0]['player_id'] == 'test_player'
        assert result.iloc[0]['team'] == '巨人'  # Standardized
    
    def test_calculate_derived_stats_batting_average(self):
        """Test calculation of batting average"""
        sample_data = pd.DataFrame([{
            'hits': 120,
            'at_bats': 400
        }])
        
        result = self.collector._calculate_derived_stats(sample_data)
        
        # Batting average should be hits / at_bats
        expected_avg = round(120 / 400, 3)
        assert result.iloc[0]['batting_average'] == expected_avg
    
    def test_calculate_derived_stats_slugging_percentage(self):
        """Test calculation of slugging percentage"""
        sample_data = pd.DataFrame([{
            'hits': 100,
            'doubles': 20,
            'triples': 5,
            'home_runs': 15,
            'at_bats': 400
        }])
        
        result = self.collector._calculate_derived_stats(sample_data)
        
        # Calculate expected slugging percentage
        singles = 100 - 20 - 5 - 15  # 60
        total_bases = singles + (20 * 2) + (5 * 3) + (15 * 4)  # 60 + 40 + 15 + 60 = 175
        expected_slg = round(175 / 400, 3)
        assert result.iloc[0]['slugging_percentage'] == expected_slg
    
    def test_calculate_derived_stats_ops(self):
        """Test calculation of OPS"""
        sample_data = pd.DataFrame([{
            'on_base_percentage': 0.350,
            'slugging_percentage': 0.450
        }])
        
        result = self.collector._calculate_derived_stats(sample_data)
        
        # OPS should be OBP + SLG
        expected_ops = round(0.350 + 0.450, 3)
        assert result.iloc[0]['ops'] == expected_ops
    
    def test_calculate_derived_stats_zero_at_bats(self):
        """Test calculation of derived statistics with zero at_bats"""
        sample_data = pd.DataFrame([{
            'hits': 50,
            'at_bats': 0,
            'doubles': 10,
            'triples': 2,
            'home_runs': 5
        }])
        
        result = self.collector._calculate_derived_stats(sample_data)
        
        # Should handle division by zero
        assert result.iloc[0]['batting_average'] == 0.000
        assert result.iloc[0]['slugging_percentage'] == 0.000
    
    @patch('data_collector.batter_stats_collector.time.sleep')
    def test_collect_career_batter_stats_with_delay(self, mock_sleep):
        """Test that career stats collection includes delays"""
        self.collector.collect_career_batter_stats(
            self.sample_player_id, 
            start_year=2020, 
            end_year=2021
        )
        
        # Should have called sleep between requests
        assert mock_sleep.call_count == 2  # 2 years, so 2 sleep calls
    
    def test_session_cleanup(self):
        """Test that session is properly cleaned up"""
        collector = BatterStatsCollector()
        session = collector.session
        
        # Manually call destructor
        collector.__del__()
        
        # Session should be closed (we can't easily test this, but ensure no exception)
        assert True  # If we get here, no exception was raised

if __name__ == '__main__':
    pytest.main([__file__])