"""
Integration tests for draft data collection
"""
import pytest
import pandas as pd
from data_collector import DraftDataCollector, DataValidator


class TestDraftDataIntegration:
    """Integration tests for draft data collection workflow"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.collector = DraftDataCollector()
        self.validator = DataValidator()
    
    def test_complete_draft_collection_workflow(self):
        """Test complete workflow from collection to validation"""
        # Step 1: Collect draft data for a single year
        year = 2020
        draft_data = self.collector.collect_draft_data(year)
        
        # Verify data was collected
        assert isinstance(draft_data, pd.DataFrame)
        assert not draft_data.empty
        assert all(draft_data['year'] == year)
        
        # Step 2: Validate the collected data
        validated_data, report = self.validator.validate_draft_data(draft_data)
        
        # Verify validation results
        assert isinstance(validated_data, pd.DataFrame)
        assert report['status'] in ['success', 'warning']
        assert report['cleaned_count'] > 0
        
        # Step 3: Verify data structure and content
        required_columns = ['year', 'round', 'player_name', 'team']
        for col in required_columns:
            assert col in validated_data.columns
            assert not validated_data[col].isnull().any()
        
        # Verify data types
        assert validated_data['year'].dtype == 'int64'
        assert validated_data['round'].dtype == 'int64'
        
        # Verify data ranges
        assert all(validated_data['year'] == year)
        assert all(validated_data['round'] >= 1)
        assert all(validated_data['round'] <= 20)
        
    def test_multi_year_collection_workflow(self):
        """Test collecting data for multiple years"""
        # Collect data for multiple years
        start_year, end_year = 2019, 2020
        multi_year_data = self.collector.get_draft_picks_by_year(start_year, end_year)
        
        # Verify data was collected
        assert isinstance(multi_year_data, pd.DataFrame)
        assert not multi_year_data.empty
        
        # Verify years are correct
        expected_years = {2019, 2020}
        actual_years = set(multi_year_data['year'].unique())
        assert actual_years == expected_years
        
        # Verify each year has data
        for year in expected_years:
            year_data = multi_year_data[multi_year_data['year'] == year]
            assert len(year_data) > 0
            
    def test_data_quality_after_validation(self):
        """Test data quality after validation process"""
        # Collect raw data
        raw_data = self.collector.collect_draft_data(2021)
        
        # Apply validation
        validated_data, report = self.validator.validate_draft_data(raw_data)
        
        # Check data quality metrics
        assert len(validated_data) > 0
        
        # Check for no missing values in required fields
        required_fields = ['year', 'round', 'player_name', 'team']
        for field in required_fields:
            if field in validated_data.columns:
                assert not validated_data[field].isnull().any()
                assert not (validated_data[field] == '').any()
        
        # Check for valid year range
        current_year = pd.Timestamp.now().year
        assert all(validated_data['year'] >= 1936)
        assert all(validated_data['year'] <= current_year)
        
        # Check for valid round range
        assert all(validated_data['round'] >= 1)
        assert all(validated_data['round'] <= 20)
        
        # Check for no duplicate records
        duplicate_check = validated_data.duplicated(subset=['year', 'round', 'player_name'])
        assert not duplicate_check.any()
        
    def test_error_handling_workflow(self):
        """Test error handling in the workflow"""
        # Test with invalid year
        with pytest.raises(ValueError):
            self.collector.collect_draft_data(1900)
        
        # Test with invalid year range
        with pytest.raises(ValueError):
            self.collector.get_draft_picks_by_year(2020, 2019)
        
        # Test validation with empty data
        empty_df = pd.DataFrame()
        validated_empty, report = self.validator.validate_draft_data(empty_df)
        
        assert validated_empty.empty
        assert report['status'] == 'empty'
        
    def test_data_cleaning_effectiveness(self):
        """Test that data cleaning effectively improves data quality"""
        # Create messy test data
        messy_data = pd.DataFrame({
            'year': ['2020', '2021', 'invalid'],
            'round': ['1', '2', '0'],
            'player_name': ['  選手A  ', '選手B', ''],
            'team': ['  巨人  ', 'ヤクルト', ''],
            'position': ['P', 'C', 'invalid']
        })
        
        # Apply validation (which includes cleaning)
        cleaned_data, report = self.validator.validate_draft_data(messy_data)
        
        # Should remove invalid rows and clean valid ones
        assert len(cleaned_data) == 2  # Only first two rows should be valid
        
        # Check that strings are properly cleaned
        assert cleaned_data.iloc[0]['player_name'] == '選手A'
        assert cleaned_data.iloc[0]['team'] == '巨人'
        
        # Check that positions are standardized
        assert cleaned_data.iloc[0]['position'] == '投手'
        assert cleaned_data.iloc[1]['position'] == '捕手'
        
        # Check that numeric fields are properly converted
        assert cleaned_data['year'].dtype == 'int64'
        assert cleaned_data['round'].dtype == 'int64'


if __name__ == '__main__':
    pytest.main([__file__])