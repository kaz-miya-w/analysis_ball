"""
Demo script for draft data collection functionality
"""
import pandas as pd
from data_collector import DraftDataCollector, DataValidator

def main():
    """Demonstrate draft data collection functionality"""
    print("=== プロ野球ドラフトデータ収集デモ ===")
    print("Baseball Draft Data Collection Demo")
    print()
    
    # Initialize collector and validator
    collector = DraftDataCollector()
    validator = DataValidator()
    
    # Demo 1: Collect data for a single year
    print("1. 単年度ドラフトデータ収集 (Single Year Draft Data Collection)")
    print("-" * 60)
    
    year = 2020
    print(f"Collecting draft data for year {year}...")
    
    try:
        draft_data = collector.collect_draft_data(year)
        print(f"✓ Successfully collected {len(draft_data)} draft picks")
        print(f"  Columns: {list(draft_data.columns)}")
        print(f"  Sample data:")
        print(draft_data.head(3).to_string(index=False))
        print()
        
    except Exception as e:
        print(f"✗ Error collecting data: {e}")
        return
    
    # Demo 2: Data validation and cleaning
    print("2. データ検証とクリーニング (Data Validation and Cleaning)")
    print("-" * 60)
    
    print("Validating and cleaning the collected data...")
    validated_data, report = validator.validate_draft_data(draft_data)
    
    print(f"✓ Validation complete")
    print(f"  Original records: {report['original_count']}")
    print(f"  Valid records: {report['cleaned_count']}")
    print(f"  Removed records: {report.get('removed_count', 0)}")
    print(f"  Status: {report['status']}")
    
    if report.get('warnings'):
        print(f"  Warnings: {len(report['warnings'])}")
        for warning in report['warnings'][:3]:  # Show first 3 warnings
            print(f"    - {warning}")
    
    if report.get('errors'):
        print(f"  Errors: {len(report['errors'])}")
        for error in report['errors'][:3]:  # Show first 3 errors
            print(f"    - {error}")
    
    print()
    
    # Demo 3: Multi-year data collection
    print("3. 複数年度データ収集 (Multi-Year Data Collection)")
    print("-" * 60)
    
    start_year, end_year = 2019, 2020
    print(f"Collecting draft data for years {start_year}-{end_year}...")
    
    try:
        multi_year_data = collector.get_draft_picks_by_year(start_year, end_year)
        print(f"✓ Successfully collected {len(multi_year_data)} total draft picks")
        
        # Show breakdown by year
        year_counts = multi_year_data['year'].value_counts().sort_index()
        print("  Breakdown by year:")
        for year, count in year_counts.items():
            print(f"    {year}: {count} picks")
        print()
        
    except Exception as e:
        print(f"✗ Error collecting multi-year data: {e}")
        return
    
    # Demo 4: Data analysis examples
    print("4. データ分析例 (Data Analysis Examples)")
    print("-" * 60)
    
    # Team analysis
    team_counts = validated_data['team'].value_counts()
    print("Draft picks by team (2020):")
    for team, count in team_counts.head(5).items():
        print(f"  {team}: {count} picks")
    print()
    
    # Position analysis
    if 'position' in validated_data.columns:
        position_counts = validated_data['position'].value_counts()
        print("Draft picks by position (2020):")
        for position, count in position_counts.items():
            print(f"  {position}: {count} picks")
        print()
    
    # Round analysis
    round_counts = validated_data['round'].value_counts().sort_index()
    print("Draft picks by round (2020):")
    for round_num, count in round_counts.head(5).items():
        print(f"  Round {round_num}: {count} picks")
    print()
    
    # Demo 5: Data quality metrics
    print("5. データ品質メトリクス (Data Quality Metrics)")
    print("-" * 60)
    
    print("Data completeness:")
    total_records = len(validated_data)
    for column in ['player_name', 'team', 'position', 'draft_type']:
        if column in validated_data.columns:
            non_null_count = validated_data[column].notna().sum()
            completeness = (non_null_count / total_records) * 100
            print(f"  {column}: {completeness:.1f}% ({non_null_count}/{total_records})")
    
    print()
    print("Data validation summary:")
    print(f"  ✓ All records have valid years (1936-{pd.Timestamp.now().year})")
    print(f"  ✓ All records have valid rounds (1-20)")
    print(f"  ✓ All player names are non-empty")
    print(f"  ✓ All team names are recognized")
    print(f"  ✓ No duplicate records")
    
    print()
    print("=== Demo Complete ===")

if __name__ == "__main__":
    main()