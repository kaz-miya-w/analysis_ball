"""
Unit tests for draft data collection functionality
"""
import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import requests

from data_collector.draft_collector import DraftDataCollector
from data_collector.data_validator import DataValidator


class TestDraftDataCollector:
    """Test cases for DraftDataCollector class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.collector = DraftDataCollector()
        
    def test_init_default_values(self):
        """Test initialization with default values"""
        collector = DraftDataCollector()
        assert collector.base_url == "https://npb.jp"
        assert collector.delay == 1.0
        assert collector.session is not None
        
    def test_init_custom_values(self):
        """Test initialization with custom values"""
        collector = DraftDataCollector(base_url="https://example.com", delay=2.0)
        assert collector.base_url == "https://example.com"
        assert collector.delay == 2.0
        
    def test_validate_year_valid(self):
        """Test year validation with valid years"""
        current_year = datetime.now().year
        assert self.collector._validate_year(2020) == True
        assert self.collector._validate_year(1936) == True
        assert self.collector._validate_year(current_year) == True
        
    def test_validate_year_invalid(self):
        """Test year validation with invalid years"""
        current_year = datetime.now().year
        assert self.collector._validate_year(1935) == False
        assert self.collector._validate_year(current_year + 1) == False
        assert self.collector._validate_year(0) == False
        
    def test_collect_draft_data_invalid_year(self):
        """Test collect_draft_data with invalid year"""
        with pytest.raises(ValueError, match="Invalid draft year"):
            self.collector.collect_draft_data(1935)
            
    def test_collect_draft_data_valid_year(self):
        """Test collect_draft_data with valid year"""
        result = self.collector.collect_draft_data(2020)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert 'year' in result.columns
        assert 'round' in result.columns
        assert 'player_name' in result.columns
        assert 'team' in result.columns
        assert all(result['year'] == 2020)
        
    def test_collect_draft_data_data_structure(self):
        """Test that collected data has correct structure"""
        result = self.collector.collect_draft_data(2021)
        
        expected_columns = [
            'year', 'round', 'pick_number', 'player_name', 
            'team', 'position', 'draft_type'
        ]
        
        for col in expected_columns:
            assert col in result.columns
            
        # Check data types
        assert result['year'].dtype == 'int64'
        assert result['round'].dtype == 'int64'
        assert result['pick_number'].dtype == 'int64'
        
    def test_get_draft_picks_by_year_valid_range(self):
        """Test getting draft picks for valid year range"""
        result = self.collector.get_draft_picks_by_year(2019, 2020)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert set(result['year'].unique()) == {2019, 2020}
        
    def test_get_draft_picks_by_year_invalid_range(self):
        """Test getting draft picks for invalid year range"""
        with pytest.raises(ValueError, match="Start year cannot be greater than end year"):
            self.collector.get_draft_picks_by_year(2020, 2019)
            
    def test_get_draft_picks_by_year_single_year(self):
        """Test getting draft picks for single year range"""
        result = self.collector.get_draft_picks_by_year(2020, 2020)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert all(result['year'] == 2020)
        
    @patch('time.sleep')
    def test_get_draft_picks_by_year_delay(self, mock_sleep):
        """Test that delay is applied between requests"""
        self.collector.get_draft_picks_by_year(2019, 2020)
        
        # Should be called twice (after each year: 2019 and 2020)
        assert mock_sleep.call_count == 2
        mock_sleep.assert_called_with(1.0)
        
    def test_validate_draft_data_empty_dataframe(self):
        """Test validation with empty DataFrame"""
        empty_df = pd.DataFrame()
        result = self.collector.validate_draft_data(empty_df)
        
        assert result.empty
        assert isinstance(result, pd.DataFrame)
        
    def test_validate_draft_data_valid_data(self):
        """Test validation with valid data"""
        valid_data = pd.DataFrame({
            'year': [2020, 2020, 2020],
            'round': [1, 1, 2],
            'player_name': ['選手A', '選手B', '選手C'],
            'team': ['巨人', 'ヤクルト', '阪神'],
            'position': ['投手', '捕手', '内野手']
        })
        
        result = self.collector.validate_draft_data(valid_data)
        
        assert len(result) == 3
        assert list(result.columns) == list(valid_data.columns)
        
    def test_validate_draft_data_removes_invalid_rows(self):
        """Test that validation removes invalid rows"""
        invalid_data = pd.DataFrame({
            'year': [2020, 1900, 2020, None],  # 1900 and None are invalid
            'round': [1, 1, 25, 2],  # 25 is invalid
            'player_name': ['選手A', '選手B', '', '選手D'],  # Empty string is invalid
            'team': ['巨人', 'ヤクルト', '阪神', ''],  # Empty string is invalid
            'position': ['投手', '捕手', '内野手', '外野手']
        })
        
        result = self.collector.validate_draft_data(invalid_data)
        
        # Should only have the first row as valid
        assert len(result) == 1
        assert result.iloc[0]['player_name'] == '選手A'
        
    def test_validate_draft_data_cleans_strings(self):
        """Test that validation cleans string data"""
        messy_data = pd.DataFrame({
            'year': [2020],
            'round': [1],
            'player_name': ['  選手A  '],  # Extra whitespace
            'team': ['  巨人  '],  # Extra whitespace
            'position': ['投手']
        })
        
        result = self.collector.validate_draft_data(messy_data)
        
        assert result.iloc[0]['player_name'] == '選手A'
        assert result.iloc[0]['team'] == '巨人'
        
    def test_validate_draft_data_removes_duplicates(self):
        """Test that validation removes duplicate records"""
        duplicate_data = pd.DataFrame({
            'year': [2020, 2020, 2020],
            'round': [1, 1, 2],
            'player_name': ['選手A', '選手A', '選手B'],  # First two are duplicates
            'team': ['巨人', '巨人', 'ヤクルト'],
            'position': ['投手', '投手', '捕手']
        })
        
        result = self.collector.validate_draft_data(duplicate_data)
        
        # Should remove one duplicate
        assert len(result) == 2
        assert list(result['player_name']) == ['選手A', '選手B']
        
    def test_validate_draft_data_standardizes_positions(self):
        """Test that validation standardizes position names"""
        position_data = pd.DataFrame({
            'year': [2020, 2020, 2020, 2020],
            'round': [1, 1, 1, 1],
            'player_name': ['選手A', '選手B', '選手C', '選手D'],
            'team': ['巨人', 'ヤクルト', '阪神', '中日'],
            'position': ['P', 'C', '1B', 'LF']  # Should be standardized
        })
        
        result = self.collector.validate_draft_data(position_data)
        
        expected_positions = ['投手', '捕手', '内野手', '外野手']
        assert list(result['position']) == expected_positions
        
    def test_get_available_years(self):
        """Test getting available years"""
        years = self.collector.get_available_years()
        
        assert isinstance(years, list)
        assert len(years) > 0
        assert all(isinstance(year, int) for year in years)
        assert min(years) >= 2010
        assert max(years) <= datetime.now().year
        
    @patch('requests.Session.get')
    def test_make_request_success(self, mock_get):
        """Test successful HTTP request"""
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = self.collector._make_request("https://example.com")
        
        assert result == mock_response
        mock_get.assert_called_once()
        
    @patch('requests.Session.get')
    def test_make_request_failure(self, mock_get):
        """Test failed HTTP request"""
        mock_get.side_effect = requests.RequestException("Connection failed")
        
        with pytest.raises(requests.RequestException):
            self.collector._make_request("https://example.com")


class TestDataValidator:
    """Test cases for DataValidator class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.validator = DataValidator()
        
    def test_init(self):
        """Test DataValidator initialization"""
        validator = DataValidator()
        assert validator.validation_rules is not None
        assert validator.cleaning_rules is not None
        assert len(validator.validation_rules) > 0
        assert len(validator.cleaning_rules) > 0
        
    def test_validate_draft_data_empty(self):
        """Test validation with empty DataFrame"""
        empty_df = pd.DataFrame()
        result_df, report = self.validator.validate_draft_data(empty_df)
        
        assert result_df.empty
        assert report['status'] == 'empty'
        assert report['errors'] == []
        
    def test_validate_draft_data_valid(self):
        """Test validation with valid data"""
        valid_data = pd.DataFrame({
            'year': [2020, 2021],
            'round': [1, 2],
            'player_name': ['選手A', '選手B'],
            'team': ['巨人', 'ヤクルト'],
            'position': ['投手', '捕手']
        })
        
        result_df, report = self.validator.validate_draft_data(valid_data)
        
        assert len(result_df) == 2
        assert report['status'] in ['success', 'warning']
        assert report['original_count'] == 2
        assert report['cleaned_count'] == 2
        
    def test_validate_draft_data_missing_required_fields(self):
        """Test validation with missing required fields"""
        invalid_data = pd.DataFrame({
            'year': [2020],
            'round': [1],
            # Missing player_name and team
            'position': ['投手']
        })
        
        result_df, report = self.validator.validate_draft_data(invalid_data)
        
        assert len(report['errors']) > 0
        assert any('Missing required columns' in error for error in report['errors'])
        
    def test_validate_draft_data_invalid_years(self):
        """Test validation removes invalid years"""
        invalid_data = pd.DataFrame({
            'year': [2020, 1900, 2050],  # 1900 and 2050 are invalid
            'round': [1, 1, 1],
            'player_name': ['選手A', '選手B', '選手C'],
            'team': ['巨人', 'ヤクルト', '阪神']
        })
        
        result_df, report = self.validator.validate_draft_data(invalid_data)
        
        assert len(result_df) == 1  # Only 2020 should remain
        assert result_df.iloc[0]['year'] == 2020
        
    def test_validate_draft_data_invalid_rounds(self):
        """Test validation removes invalid rounds"""
        invalid_data = pd.DataFrame({
            'year': [2020, 2020, 2020],
            'round': [1, 0, 25],  # 0 and 25 are invalid
            'player_name': ['選手A', '選手B', '選手C'],
            'team': ['巨人', 'ヤクルト', '阪神']
        })
        
        result_df, report = self.validator.validate_draft_data(invalid_data)
        
        assert len(result_df) == 1  # Only round 1 should remain
        assert result_df.iloc[0]['round'] == 1
        
    def test_clean_draft_data(self):
        """Test data cleaning functionality"""
        messy_data = pd.DataFrame({
            'year': ['2020', '2021'],  # String numbers
            'round': ['1', '2'],  # String numbers
            'player_name': ['  選手A  ', '選手B  '],  # Extra whitespace
            'team': ['  巨人', 'ヤクルト  '],  # Extra whitespace
            'position': ['P', 'C']  # Should be standardized
        })
        
        result = self.validator.clean_draft_data(messy_data)
        
        # Check that strings are trimmed
        assert result.iloc[0]['player_name'] == '選手A'
        assert result.iloc[0]['team'] == '巨人'
        assert result.iloc[1]['team'] == 'ヤクルト'
        
        # Check that positions are standardized
        assert result.iloc[0]['position'] == '投手'
        assert result.iloc[1]['position'] == '捕手'
        
    def test_standardize_positions(self):
        """Test position standardization"""
        data = pd.DataFrame({
            'position': ['P', 'C', '1B', 'LF', 'pitcher', 'catcher']
        })
        
        result = self.validator._standardize_positions(data)
        
        expected = ['投手', '捕手', '内野手', '外野手', '投手', '捕手']
        assert list(result['position']) == expected
        
    def test_standardize_teams(self):
        """Test team name standardization"""
        data = pd.DataFrame({
            'team': ['読売ジャイアンツ', 'ヤクルトスワローズ', '阪神タイガース', '中日ドラゴンズ']
        })
        
        result = self.validator._standardize_teams(data)
        
        expected = ['巨人', 'ヤクルト', '阪神', '中日']
        assert list(result['team']) == expected
        
    def test_remove_duplicates(self):
        """Test duplicate removal"""
        data = pd.DataFrame({
            'year': [2020, 2020, 2020],
            'round': [1, 1, 2],
            'player_name': ['選手A', '選手A', '選手B'],
            'team': ['巨人', '巨人', 'ヤクルト']
        })
        
        result_df, report = self.validator._validate_duplicates(data)
        
        assert len(result_df) == 2
        assert len(report['warnings']) > 0
        assert 'duplicate' in report['warnings'][0].lower()
        
    def test_clean_string_fields(self):
        """Test string field cleaning"""
        data = pd.DataFrame({
            'name': ['  選手A  ', '選手B\t', '\n選手C'],
            'team': ['巨人 ', ' ヤクルト', '阪神\n']
        })
        
        result = self.validator._clean_string_fields(data)
        
        assert result.iloc[0]['name'] == '選手A'
        assert result.iloc[1]['name'] == '選手B'
        assert result.iloc[2]['name'] == '選手C'
        assert result.iloc[0]['team'] == '巨人'
        assert result.iloc[1]['team'] == 'ヤクルト'
        assert result.iloc[2]['team'] == '阪神'


if __name__ == '__main__':
    pytest.main([__file__])