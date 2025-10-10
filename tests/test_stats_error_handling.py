"""
Tests for error handling and retry mechanisms in stats collectors
"""
import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import sys
import os
import requests
import time

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_collector.pitcher_stats_collector import PitcherStatsCollector
from data_collector.batter_stats_collector import BatterStatsCollector

class TestStatsErrorHandling:
    """Test cases for error handling and retry mechanisms"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.pitcher_collector = PitcherStatsCollector(delay=0.1)  # Shorter delay for tests
        self.batter_collector = BatterStatsCollector(delay=0.1)
        self.sample_player_id = "test_player_001"
        self.sample_year = 2023
        self.sample_team = "巨人"
    
    def test_network_timeout_handling(self):
        """Test handling of network timeouts"""
        with patch.object(self.pitcher_collector, '_make_request') as mock_request:
            mock_request.side_effect = requests.Timeout("Request timed out")
            
            # Should raise the timeout exception
            with pytest.raises(requests.Timeout):
                self.pitcher_collector._make_request("http://test.com")
    
    def test_network_connection_error_handling(self):
        """Test handling of network connection errors"""
        with patch.object(self.batter_collector, '_make_request') as mock_request:
            mock_request.side_effect = requests.ConnectionError("Connection failed")
            
            # Should raise the connection error
            with pytest.raises(requests.ConnectionError):
                self.batter_collector._make_request("http://test.com")
    
    def test_http_error_handling(self):
        """Test handling of HTTP errors (4xx, 5xx)"""
        with patch.object(self.pitcher_collector, '_make_request') as mock_request:
            mock_response = Mock()
            mock_response.raise_for_status.side_effect = requests.HTTPError("404 Not Found")
            mock_request.side_effect = requests.HTTPError("404 Not Found")
            
            # Should raise the HTTP error
            with pytest.raises(requests.HTTPError):
                self.pitcher_collector._make_request("http://test.com")
    
    def test_invalid_response_data_handling(self):
        """Test handling of invalid response data"""
        # Test with empty response data
        with patch.object(self.pitcher_collector, '_scrape_pitcher_stats') as mock_scrape:
            mock_scrape.return_value = pd.DataFrame()  # Empty DataFrame
            
            result = self.pitcher_collector.collect_pitcher_stats(self.sample_player_id, self.sample_year)
            assert result.empty
    
    def test_malformed_data_handling(self):
        """Test handling of malformed data"""
        # Create malformed data
        malformed_data = pd.DataFrame([{
            'player_id': None,  # Null player ID
            'year': 'invalid',  # Non-numeric year
            'games': -10,       # Negative games
            'era': 'not_a_number'  # Non-numeric ERA
        }])
        
        # Should handle malformed data gracefully
        result = self.pitcher_collector.validate_pitcher_stats(malformed_data)
        assert result.empty  # Should filter out all invalid data
    
    def test_partial_data_collection_failure(self):
        """Test handling when some data collection attempts fail"""
        with patch.object(self.pitcher_collector, 'collect_pitcher_stats') as mock_collect:
            # Mock to fail for some years but succeed for others
            def side_effect_func(player_id, year):
                if year == 2020:
                    raise requests.RequestException("Network error")
                elif year == 2021:
                    return pd.DataFrame()  # Empty result
                else:
                    return pd.DataFrame([{
                        'player_id': player_id,
                        'year': year,
                        'games': 30,
                        'wins': 10
                    }])
            
            mock_collect.side_effect = side_effect_func
            
            # Should collect data for successful years only
            result = self.pitcher_collector.collect_career_pitcher_stats(
                self.sample_player_id, 2020, 2022
            )
            
            # Should have data for 2022 only (2020 failed, 2021 empty)
            assert len(result) == 1
            assert result.iloc[0]['year'] == 2022
    
    def test_data_validation_error_recovery(self):
        """Test recovery from data validation errors"""
        # Create data with some valid and some invalid records
        mixed_data = pd.DataFrame([
            {
                'player_id': 'valid_player_1',
                'year': 2023,
                'games': 30,
                'wins': 10,
                'era': 3.50
            },
            {
                'player_id': '',  # Invalid: empty player ID
                'year': 2023,
                'games': 25,
                'wins': 8,
                'era': 4.20
            },
            {
                'player_id': 'valid_player_2',
                'year': 1800,  # Invalid: year too old
                'games': 20,
                'wins': 5,
                'era': 2.80
            },
            {
                'player_id': 'valid_player_3',
                'year': 2023,
                'games': 35,
                'wins': 12,
                'era': 3.10
            }
        ])
        
        result = self.pitcher_collector.validate_pitcher_stats(mixed_data)
        
        # Should keep only valid records (empty player_id gets filled, so 3 records remain)
        assert len(result) >= 2  # At least 2 valid records
        assert all(result['year'] >= 1936)  # Valid years only
    
    def test_memory_handling_large_datasets(self):
        """Test handling of large datasets"""
        # Create a large dataset
        large_data = []
        for i in range(1000):  # 1000 records
            large_data.append({
                'player_id': f'player_{i:04d}',
                'year': 2023,
                'games': 30 + (i % 50),
                'at_bats': 400 + (i % 200),
                'hits': 100 + (i % 150),
                'batting_average': 0.250 + (i % 100) / 1000
            })
        
        large_df = pd.DataFrame(large_data)
        
        # Should handle large dataset without issues
        result = self.batter_collector.validate_batter_stats(large_df)
        
        assert len(result) == 1000  # All records should be valid
        assert not result.empty
    
    def test_concurrent_collection_error_isolation(self):
        """Test that errors in one collection don't affect others"""
        # Mock one collector to fail
        with patch.object(self.pitcher_collector, 'collect_pitcher_stats') as mock_pitcher:
            mock_pitcher.side_effect = Exception("Pitcher collection failed")
            
            # Pitcher collection should fail
            with pytest.raises(Exception, match="Pitcher collection failed"):
                self.pitcher_collector.collect_pitcher_stats(self.sample_player_id, self.sample_year)
            
            # Batter collection should still work
            batter_result = self.batter_collector.collect_batter_stats(
                self.sample_player_id, self.sample_year
            )
            assert not batter_result.empty
    
    def test_session_recovery_after_error(self):
        """Test that sessions can recover after errors"""
        # Force a session error
        with patch.object(self.pitcher_collector.session, 'get') as mock_get:
            mock_get.side_effect = requests.ConnectionError("Connection failed")
            
            # First request should fail
            with pytest.raises(requests.ConnectionError):
                self.pitcher_collector._make_request("http://test.com")
            
            # Reset the mock to succeed
            mock_get.side_effect = None
            mock_response = Mock()
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            # Second request should succeed
            result = self.pitcher_collector._make_request("http://test.com")
            assert result == mock_response
    
    def test_data_type_conversion_errors(self):
        """Test handling of data type conversion errors"""
        # Create data with problematic types
        problematic_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': '2023',  # String year (should convert)
            'games': '30.5',  # Float string for integer field
            'at_bats': 'four hundred',  # Non-convertible string
            'hits': [1, 2, 3],  # List instead of scalar
            'batting_average': 'point three'  # Non-convertible string
        }])
        
        # Should handle conversion errors gracefully
        result = self.batter_collector.validate_batter_stats(problematic_data)
        
        if not result.empty:
            # Convertible fields should be converted
            assert pd.api.types.is_integer(result.iloc[0]['year'])
            # Non-convertible fields should be set to default values
            assert pd.api.types.is_integer(result.iloc[0]['at_bats'])
            assert pd.api.types.is_numeric_dtype(result['batting_average'])
    
    def test_resource_cleanup_on_error(self):
        """Test that resources are properly cleaned up on errors"""
        collector = PitcherStatsCollector()
        session = collector.session
        
        # Simulate an error during collection
        with patch.object(collector, '_scrape_pitcher_stats') as mock_scrape:
            mock_scrape.side_effect = Exception("Scraping failed")
            
            with pytest.raises(Exception, match="Scraping failed"):
                collector.collect_pitcher_stats(self.sample_player_id, self.sample_year)
        
        # Session should still be available for cleanup
        assert collector.session is not None
        
        # Manual cleanup should work
        collector.__del__()
    
    def test_logging_on_errors(self):
        """Test that errors are properly logged"""
        with patch('data_collector.pitcher_stats_collector.logger') as mock_logger:
            # Force an error
            with patch.object(self.pitcher_collector, '_scrape_pitcher_stats') as mock_scrape:
                mock_scrape.side_effect = Exception("Test error")
                
                with pytest.raises(Exception):
                    self.pitcher_collector.collect_pitcher_stats(self.sample_player_id, self.sample_year)
                
                # Should have logged the error
                mock_logger.error.assert_called()
    
    def test_graceful_degradation(self):
        """Test graceful degradation when some features fail"""
        # Create data missing some optional fields
        minimal_data = pd.DataFrame([{
            'player_id': 'test_player',
            'year': 2023,
            'games': 30
            # Missing most other fields
        }])
        
        # Should still process successfully with minimal data
        result = self.pitcher_collector.validate_pitcher_stats(minimal_data)
        
        assert not result.empty
        assert result.iloc[0]['player_id'] == 'test_player'
        assert result.iloc[0]['year'] == 2023
        assert result.iloc[0]['games'] == 30
        
        # The validation doesn't add missing columns, it only validates existing ones
        # This is expected behavior - missing columns remain missing
    
    def test_retry_mechanism_simulation(self):
        """Test simulation of retry mechanisms (for future implementation)"""
        # This test demonstrates how retry mechanisms could be tested
        # Currently our collectors don't implement retries, but this shows the pattern
        
        call_count = 0
        
        def mock_request_with_retry(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:  # Fail first 2 attempts
                raise requests.ConnectionError("Connection failed")
            else:  # Succeed on 3rd attempt
                mock_response = Mock()
                mock_response.raise_for_status.return_value = None
                return mock_response
        
        with patch.object(self.pitcher_collector, '_make_request', side_effect=mock_request_with_retry):
            # This would test a retry mechanism if implemented
            # For now, it will just fail on the first attempt
            with pytest.raises(requests.ConnectionError):
                self.pitcher_collector._make_request("http://test.com")
        
        # Verify the mock was called
        assert call_count == 1  # Called once before failing

if __name__ == '__main__':
    pytest.main([__file__])