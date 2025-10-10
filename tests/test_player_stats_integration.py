"""
Integration tests for player statistics collection
Tests the integration between pitcher and batter stats collectors
"""
import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import sys
import os
import requests

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_collector.pitcher_stats_collector import PitcherStatsCollector
from data_collector.batter_stats_collector import BatterStatsCollector
from data_collector.data_validator import DataValidator

class TestPlayerStatsIntegration:
    """Integration test cases for player statistics collection"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.pitcher_collector = PitcherStatsCollector()
        self.batter_collector = BatterStatsCollector()
        self.validator = DataValidator()
        self.sample_player_id = "test_player_001"
        self.sample_year = 2023
        self.sample_team = "巨人"
    
    def test_pitcher_and_batter_collectors_initialization(self):
        """Test that both collectors can be initialized together"""
        pitcher_collector = PitcherStatsCollector(delay=0.5)
        batter_collector = BatterStatsCollector(delay=0.5)
        
        assert pitcher_collector.delay == 0.5
        assert batter_collector.delay == 0.5
        assert pitcher_collector.session is not None
        assert batter_collector.session is not None
    
    def test_collect_both_pitcher_and_batter_stats(self):
        """Test collecting both pitcher and batter stats for the same player"""
        # Collect pitcher stats
        pitcher_stats = self.pitcher_collector.collect_pitcher_stats(
            self.sample_player_id, self.sample_year
        )
        
        # Collect batter stats
        batter_stats = self.batter_collector.collect_batter_stats(
            self.sample_player_id, self.sample_year
        )
        
        # Both should return valid DataFrames
        assert isinstance(pitcher_stats, pd.DataFrame)
        assert isinstance(batter_stats, pd.DataFrame)
        assert not pitcher_stats.empty
        assert not batter_stats.empty
        
        # Both should have the same player_id and year
        assert pitcher_stats.iloc[0]['player_id'] == self.sample_player_id
        assert batter_stats.iloc[0]['player_id'] == self.sample_player_id
        assert pitcher_stats.iloc[0]['year'] == self.sample_year
        assert batter_stats.iloc[0]['year'] == self.sample_year
    
    def test_collect_team_stats_integration(self):
        """Test collecting both pitcher and batter stats for a team"""
        # Collect team pitcher stats
        team_pitcher_stats = self.pitcher_collector.collect_team_pitcher_stats(
            self.sample_team, self.sample_year
        )
        
        # Collect team batter stats
        team_batter_stats = self.batter_collector.collect_team_batter_stats(
            self.sample_team, self.sample_year
        )
        
        # Both should return valid DataFrames
        assert isinstance(team_pitcher_stats, pd.DataFrame)
        assert isinstance(team_batter_stats, pd.DataFrame)
        assert not team_pitcher_stats.empty
        assert not team_batter_stats.empty
        
        # Both should have the same team and year
        assert all(team_pitcher_stats['team'] == self.sample_team)
        assert all(team_batter_stats['team'] == self.sample_team)
        assert all(team_pitcher_stats['year'] == self.sample_year)
        assert all(team_batter_stats['year'] == self.sample_year)
        
        # Should have different numbers of players (pitchers vs batters)
        assert len(team_pitcher_stats) >= 15  # Typical pitcher roster
        assert len(team_batter_stats) >= 20   # Typical batter roster
    
    def test_career_stats_collection_integration(self):
        """Test collecting career stats for both pitcher and batter"""
        start_year = 2020
        end_year = 2022
        
        # Collect career pitcher stats
        career_pitcher_stats = self.pitcher_collector.collect_career_pitcher_stats(
            self.sample_player_id, start_year, end_year
        )
        
        # Collect career batter stats
        career_batter_stats = self.batter_collector.collect_career_batter_stats(
            self.sample_player_id, start_year, end_year
        )
        
        # Both should return valid DataFrames
        assert isinstance(career_pitcher_stats, pd.DataFrame)
        assert isinstance(career_batter_stats, pd.DataFrame)
        assert not career_pitcher_stats.empty
        assert not career_batter_stats.empty
        
        # Should have data for all years
        expected_years = list(range(start_year, end_year + 1))
        assert sorted(career_pitcher_stats['year'].tolist()) == expected_years
        assert sorted(career_batter_stats['year'].tolist()) == expected_years
        
        # All records should be for the same player
        assert all(career_pitcher_stats['player_id'] == self.sample_player_id)
        assert all(career_batter_stats['player_id'] == self.sample_player_id)
    
    def test_data_validation_consistency(self):
        """Test that both collectors use consistent data validation"""
        # Create sample data with similar structure
        pitcher_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'team': '読売ジャイアンツ',  # Should be standardized
            'games': 30,
            'wins': 10
        }])
        
        batter_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'team': '読売ジャイアンツ',  # Should be standardized
            'games': 120,
            'at_bats': 400
        }])
        
        # Validate both datasets
        validated_pitcher = self.pitcher_collector.validate_pitcher_stats(pitcher_data)
        validated_batter = self.batter_collector.validate_batter_stats(batter_data)
        
        # Both should standardize team names consistently
        assert validated_pitcher.iloc[0]['team'] == '巨人'
        assert validated_batter.iloc[0]['team'] == '巨人'
        
        # Both should have the same player_id and year
        assert validated_pitcher.iloc[0]['player_id'] == 'test_player'
        assert validated_batter.iloc[0]['player_id'] == 'test_player'
        assert validated_pitcher.iloc[0]['year'] == 2023
        assert validated_batter.iloc[0]['year'] == 2023
    
    def test_error_handling_integration(self):
        """Test error handling across both collectors"""
        # Test invalid year for both collectors
        with pytest.raises(ValueError, match="Invalid year"):
            self.pitcher_collector.collect_pitcher_stats(self.sample_player_id, 1900)
        
        with pytest.raises(ValueError, match="Invalid year"):
            self.batter_collector.collect_batter_stats(self.sample_player_id, 1900)
        
        # Test empty player ID for both collectors
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.pitcher_collector.collect_pitcher_stats("", self.sample_year)
        
        with pytest.raises(ValueError, match="Player ID cannot be empty"):
            self.batter_collector.collect_batter_stats("", self.sample_year)
        
        # Test invalid team for both collectors
        with pytest.raises(ValueError, match="Team name cannot be empty"):
            self.pitcher_collector.collect_team_pitcher_stats("", self.sample_year)
        
        with pytest.raises(ValueError, match="Team name cannot be empty"):
            self.batter_collector.collect_team_batter_stats("", self.sample_year)
    
    @patch('time.sleep')
    def test_delay_mechanism_integration(self, mock_sleep):
        """Test that both collectors implement delay mechanisms"""
        # Collect career stats for both (which should trigger delays)
        self.pitcher_collector.collect_career_pitcher_stats(
            self.sample_player_id, 2020, 2021
        )
        
        self.batter_collector.collect_career_batter_stats(
            self.sample_player_id, 2020, 2021
        )
        
        # Both should have called sleep (at least once per year for each collector)
        assert mock_sleep.call_count >= 4  # At least 2 years * 2 collectors
    
    def test_data_structure_compatibility(self):
        """Test that pitcher and batter stats have compatible data structures"""
        pitcher_stats = self.pitcher_collector.collect_pitcher_stats(
            self.sample_player_id, self.sample_year
        )
        
        batter_stats = self.batter_collector.collect_batter_stats(
            self.sample_player_id, self.sample_year
        )
        
        # Both should have common fields
        common_fields = ['player_id', 'year', 'team']
        for field in common_fields:
            assert field in pitcher_stats.columns
            assert field in batter_stats.columns
        
        # Both should have WAR field
        assert 'war' in pitcher_stats.columns
        assert 'war' in batter_stats.columns
        
        # Pitcher-specific fields
        pitcher_specific = ['wins', 'losses', 'era', 'strikeouts', 'walks']
        for field in pitcher_specific:
            assert field in pitcher_stats.columns
            assert field not in batter_stats.columns
        
        # Batter-specific fields
        batter_specific = ['at_bats', 'hits', 'home_runs', 'batting_average', 'ops']
        for field in batter_specific:
            assert field in batter_stats.columns
            assert field not in pitcher_stats.columns
    
    def test_combined_stats_analysis(self):
        """Test combining pitcher and batter stats for analysis"""
        # Collect stats for multiple players
        players = [f"player_{i:03d}" for i in range(1, 6)]
        
        all_pitcher_stats = []
        all_batter_stats = []
        
        for player_id in players:
            pitcher_stats = self.pitcher_collector.collect_pitcher_stats(
                player_id, self.sample_year
            )
            batter_stats = self.batter_collector.collect_batter_stats(
                player_id, self.sample_year
            )
            
            if not pitcher_stats.empty:
                all_pitcher_stats.append(pitcher_stats)
            if not batter_stats.empty:
                all_batter_stats.append(batter_stats)
        
        # Combine all stats
        combined_pitcher_stats = pd.concat(all_pitcher_stats, ignore_index=True)
        combined_batter_stats = pd.concat(all_batter_stats, ignore_index=True)
        
        # Should have stats for all players
        assert len(combined_pitcher_stats) == len(players)
        assert len(combined_batter_stats) == len(players)
        
        # All should be for the same year
        assert all(combined_pitcher_stats['year'] == self.sample_year)
        assert all(combined_batter_stats['year'] == self.sample_year)
        
        # Player IDs should be unique in each dataset
        assert len(combined_pitcher_stats['player_id'].unique()) == len(players)
        assert len(combined_batter_stats['player_id'].unique()) == len(players)
    
    @patch('requests.Session.get')
    def test_network_error_handling(self, mock_get):
        """Test handling of network errors in both collectors"""
        # Mock network error
        mock_get.side_effect = requests.RequestException("Network error")
        
        # Both collectors should handle network errors gracefully
        # (In our current implementation, they use sample data, so this won't actually fail)
        # But we can test that the error handling structure is in place
        
        # Test that the _make_request method exists and handles errors
        assert hasattr(self.pitcher_collector, '_make_request')
        assert hasattr(self.batter_collector, '_make_request')
        
        # Test that calling _make_request with a bad URL raises an exception
        with pytest.raises(requests.RequestException):
            self.pitcher_collector._make_request("http://invalid-url")
        
        with pytest.raises(requests.RequestException):
            self.batter_collector._make_request("http://invalid-url")
    
    def test_data_validation_with_invalid_data(self):
        """Test data validation with various invalid data scenarios"""
        # Test pitcher stats with invalid data
        invalid_pitcher_data = pd.DataFrame([
            {
                'player_id': 'valid_player',
                'year': 2023,
                'games': -5,  # Negative games
                'era': -1.0   # Negative ERA
            },
            {
                'player_id': '',  # Empty player ID
                'year': 1800,     # Invalid year
                'games': 'invalid'  # Non-numeric games
            }
        ])
        
        # Test batter stats with invalid data
        invalid_batter_data = pd.DataFrame([
            {
                'player_id': 'valid_player',
                'year': 2023,
                'at_bats': 400,
                'hits': 500,  # Hits > at_bats
                'batting_average': 2.0  # Invalid batting average
            },
            {
                'player_id': '',  # Empty player ID
                'year': 1800,     # Invalid year
                'at_bats': 'invalid'  # Non-numeric at_bats
            }
        ])
        
        # Validate both datasets
        validated_pitcher = self.pitcher_collector.validate_pitcher_stats(invalid_pitcher_data)
        validated_batter = self.batter_collector.validate_batter_stats(invalid_batter_data)
        
        # Should filter out invalid records
        assert len(validated_pitcher) <= 1  # At most 1 valid record
        assert len(validated_batter) <= 1   # At most 1 valid record
        
        # Valid records should have corrected data
        if not validated_pitcher.empty:
            assert validated_pitcher.iloc[0]['games'] >= 0  # Non-negative games
            assert validated_pitcher.iloc[0]['era'] >= 0    # Non-negative ERA
        
        if not validated_batter.empty:
            assert validated_batter.iloc[0]['hits'] <= validated_batter.iloc[0]['at_bats']  # Logical constraint
            assert 0 <= validated_batter.iloc[0]['batting_average'] <= 1  # Valid range
    
    def test_session_cleanup_integration(self):
        """Test that both collectors properly clean up their sessions"""
        pitcher_collector = PitcherStatsCollector()
        batter_collector = BatterStatsCollector()
        
        # Get references to sessions
        pitcher_session = pitcher_collector.session
        batter_session = batter_collector.session
        
        # Manually call destructors
        pitcher_collector.__del__()
        batter_collector.__del__()
        
        # Should not raise exceptions
        assert True
    
    def test_available_years_consistency(self):
        """Test that both collectors return consistent available years"""
        pitcher_years = self.pitcher_collector.get_available_years()
        batter_years = self.batter_collector.get_available_years()
        
        # Both should return the same years
        assert pitcher_years == batter_years
        
        # Should include recent years
        current_year = datetime.now().year
        assert current_year in pitcher_years
        assert current_year in batter_years
        assert 2000 in pitcher_years
        assert 2000 in batter_years

if __name__ == '__main__':
    pytest.main([__file__])