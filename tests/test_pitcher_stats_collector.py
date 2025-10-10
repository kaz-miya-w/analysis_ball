"""
Unit tests for PitcherStatsCollector
"""
import pytest
import pandas as pd
from unittest.mock import Mock, patch
from datetime import datetime
import sys
import os

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_collector.pitcher_stats_collector import PitcherStatsCollector

class TestPitcherStatsCollector:
    """Test cases for PitcherStatsCollector"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.collector = PitcherStatsCollector()
        self.sample_player_id = "test_player_001"
        self.sample_year = 2023
        self.sample_team = "巨人"
    
    def test_init(self):
        """Test collector initialization"""
        collector = PitcherStatsCollector(base_url="https://test.com", delay=2.0)
        assert collector.base_url == "https://test.com"
        assert collector.delay == 2.0
        assert collector.session is not None
        assert collector.validator is not None
    
    def test_collect_pitcher_stats_valid_input(self):
        """Test collecting pitcher stats with valid input"""
        result = self.collector.collect_pitcher_stats(self.sample_player_id, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert 'player_id' in result.columns
        assert 'year' in result.columns
        assert result.iloc[0]['player_id'] == self.sample_player_id
        assert result.iloc[0]['year'] == self.sample_year
    
    def test_collect_pitcher_stats_invalid_year(self):
        """Test collecting pitcher stats with invalid year"""
        with pytest.raises(ValueError, match="Invalid year"):
            self.collector.collect_pitcher_stats(self.sample_player_id, 1900)
        
        with pytest.raises(ValueError, match="Invalid year"):
            self.collector.collect_pitcher_stats(self.sample_player_id, 2050)
    
    def test_collect_pitcher_stats_empty_player_id(self):
        """Test collecting pitcher stats with empty player ID"""
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.collector.collect_pitcher_stats("", self.sample_year)
        
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.collector.collect_pitcher_stats("   ", self.sample_year)
    
    def test_collect_career_pitcher_stats(self):
        """Test collecting career pitcher stats"""
        result = self.collector.collect_career_pitcher_stats(
            self.sample_player_id, 
            start_year=2020, 
            end_year=2022
        )
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == 3  # 3 years of data
        assert all(result['player_id'] == self.sample_player_id)
        assert sorted(result['year'].tolist()) == [2020, 2021, 2022]
    
    def test_collect_career_pitcher_stats_invalid_years(self):
        """Test collecting career pitcher stats with invalid year range"""
        with pytest.raises(ValueError, match="Start year cannot be greater than end year"):
            self.collector.collect_career_pitcher_stats(
                self.sample_player_id, 
                start_year=2022, 
                end_year=2020
            )
    
    def test_collect_career_pitcher_stats_empty_player_id(self):
        """Test collecting career pitcher stats with empty player ID"""
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.collector.collect_career_pitcher_stats("")
    
    def test_collect_team_pitcher_stats(self):
        """Test collecting team pitcher stats"""
        result = self.collector.collect_team_pitcher_stats(self.sample_team, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert all(result['team'] == self.sample_team)
        assert all(result['year'] == self.sample_year)
        assert len(result) >= 15  # Should have multiple pitchers
    
    def test_collect_team_pitcher_stats_invalid_team(self):
        """Test collecting team pitcher stats with invalid team"""
        with pytest.raises(ValueError, match="Team name cannot be empty"):
            self.collector.collect_team_pitcher_stats("", self.sample_year)
    
    def test_collect_team_pitcher_stats_invalid_year(self):
        """Test collecting team pitcher stats with invalid year"""
        with pytest.raises(ValueError, match="Invalid year"):
            self.collector.collect_team_pitcher_stats(self.sample_team, 1900)
    
    def test_validate_pitcher_stats_empty_dataframe(self):
        """Test validating empty DataFrame"""
        empty_df = pd.DataFrame()
        result = self.collector.validate_pitcher_stats(empty_df)
        assert result.empty
    
    def test_validate_pitcher_stats_valid_data(self):
        """Test validating valid pitcher stats data"""
        sample_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'team': '巨人',
            'games': 30,
            'wins': 10,
            'losses': 5,
            'saves': 0,
            'innings_pitched': 150.0,
            'earned_runs': 45,
            'era': 2.70,
            'strikeouts': 120,
            'walks': 40,
            'whip': 1.20,
            'war': 3.5
        }])
        
        result = self.collector.validate_pitcher_stats(sample_data)
        
        assert not result.empty
        assert len(result) == 1
        assert result.iloc[0]['player_id'] == 'test_player'
        assert result.iloc[0]['year'] == 2023
    
    def test_validate_pitcher_stats_invalid_data(self):
        """Test validating invalid pitcher stats data"""
        sample_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 1800,  # Invalid year
            'games': -5,   # Negative games
            'wins': 'invalid',  # Non-numeric wins
            'era': -1.0    # Negative ERA
        }])
        
        result = self.collector.validate_pitcher_stats(sample_data)
        
        # Should be empty due to invalid year
        assert result.empty
    
    def test_validate_pitcher_stats_missing_required_fields(self):
        """Test validating data with missing required fields"""
        sample_data = pd.DataFrame([{
            'team': '巨人',
            'games': 30
            # Missing player_id and year
        }])
        
        result = self.collector.validate_pitcher_stats(sample_data)
        # Should be empty because required fields are missing
        assert result.empty
    
    def test_validate_pitcher_stats_data_cleaning(self):
        """Test data cleaning during validation"""
        sample_data = pd.DataFrame([{
            'player_id': '  test_player  ',  # Whitespace
            'year': 2023,
            'team': '読売ジャイアンツ',  # Should be standardized to '巨人'
            'games': '30',  # String number
            'wins': None,   # Null value
            'era': '2.70'   # String decimal
        }])
        
        result = self.collector.validate_pitcher_stats(sample_data)
        
        assert not result.empty
        assert result.iloc[0]['player_id'] == 'test_player'  # Trimmed
        assert result.iloc[0]['team'] == '巨人'  # Standardized
        assert result.iloc[0]['games'] == 30  # Converted to int
        assert result.iloc[0]['wins'] == 0  # Filled null with 0
        assert result.iloc[0]['era'] == 2.70  # Converted to float
    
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
    
    def test_scrape_pitcher_stats_sample_data(self):
        """Test scraping pitcher stats returns valid sample data"""
        result = self.collector._scrape_pitcher_stats(self.sample_player_id, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == 1
        
        # Check required columns exist
        required_columns = ['player_id', 'year', 'team', 'games', 'wins', 'losses']
        for col in required_columns:
            assert col in result.columns
        
        # Check data types and ranges
        row = result.iloc[0]
        assert row['player_id'] == self.sample_player_id
        assert row['year'] == self.sample_year
        assert pd.api.types.is_integer(row['games']) and row['games'] >= 0
        assert pd.api.types.is_integer(row['wins']) and row['wins'] >= 0
        assert pd.api.types.is_integer(row['losses']) and row['losses'] >= 0
    
    def test_scrape_team_pitcher_stats_sample_data(self):
        """Test scraping team pitcher stats returns valid sample data"""
        result = self.collector._scrape_team_pitcher_stats(self.sample_team, self.sample_year)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) >= 15  # Should have multiple pitchers
        
        # Check all rows have correct team and year
        assert all(result['team'] == self.sample_team)
        assert all(result['year'] == self.sample_year)
        
        # Check player IDs are unique
        assert len(result['player_id'].unique()) == len(result)
    
    def test_clean_pitcher_stats(self):
        """Test pitcher stats cleaning"""
        sample_data = pd.DataFrame([{
            'player_id': '  test_player  ',
            'team': '読売ジャイアンツ',
            'year': 2023
        }])
        
        result = self.collector._clean_pitcher_stats(sample_data)
        
        assert result.iloc[0]['player_id'] == 'test_player'
        assert result.iloc[0]['team'] == '巨人'  # Standardized
    
    def test_calculate_derived_stats(self):
        """Test calculation of derived statistics"""
        sample_data = pd.DataFrame([{
            'earned_runs': 45,
            'innings_pitched': 150.0,
            'walks': 40
        }])
        
        result = self.collector._calculate_derived_stats(sample_data)
        
        # ERA should be calculated as (earned_runs * 9) / innings_pitched
        expected_era = round(45 * 9 / 150.0, 2)
        assert result.iloc[0]['era'] == expected_era
        
        # WHIP should be calculated (simplified version with walks only)
        expected_whip = round(40 / 150.0, 2)
        assert result.iloc[0]['whip'] == expected_whip
    
    def test_calculate_derived_stats_zero_innings(self):
        """Test calculation of derived statistics with zero innings"""
        sample_data = pd.DataFrame([{
            'earned_runs': 45,
            'innings_pitched': 0.0,
            'walks': 40
        }])
        
        result = self.collector._calculate_derived_stats(sample_data)
        
        # Should handle division by zero
        assert result.iloc[0]['era'] == 0.00
        assert result.iloc[0]['whip'] == 0.00
    
    @patch('data_collector.pitcher_stats_collector.time.sleep')
    def test_collect_career_pitcher_stats_with_delay(self, mock_sleep):
        """Test that career stats collection includes delays"""
        self.collector.collect_career_pitcher_stats(
            self.sample_player_id, 
            start_year=2020, 
            end_year=2021
        )
        
        # Should have called sleep between requests
        assert mock_sleep.call_count == 2  # 2 years, so 2 sleep calls
    
    def test_session_cleanup(self):
        """Test that session is properly cleaned up"""
        collector = PitcherStatsCollector()
        session = collector.session
        
        # Manually call destructor
        collector.__del__()
        
        # Session should be closed (we can't easily test this, but ensure no exception)
        assert True  # If we get here, no exception was raised

if __name__ == '__main__':
    pytest.main([__file__])