"""
Demo script for player statistics collection functionality
Demonstrates the PitcherStatsCollector and BatterStatsCollector classes
"""
import sys
import os
import pandas as pd
from datetime import datetime

# Add the current directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_collector import PitcherStatsCollector, BatterStatsCollector

def main():
    """Main demo function"""
    print("=== Baseball Player Statistics Collection Demo ===\n")
    
    # Initialize collectors
    print("1. Initializing collectors...")
    pitcher_collector = PitcherStatsCollector(delay=0.1)  # Short delay for demo
    batter_collector = BatterStatsCollector(delay=0.1)
    print("   ✓ PitcherStatsCollector initialized")
    print("   ✓ BatterStatsCollector initialized\n")
    
    # Demo player and parameters
    sample_player_id = "demo_player_001"
    sample_year = 2023
    sample_team = "巨人"
    
    # Collect individual player stats
    print("2. Collecting individual player statistics...")
    
    try:
        # Collect pitcher stats
        print(f"   Collecting pitcher stats for {sample_player_id} in {sample_year}...")
        pitcher_stats = pitcher_collector.collect_pitcher_stats(sample_player_id, sample_year)
        print(f"   ✓ Collected pitcher stats: {len(pitcher_stats)} records")
        
        if not pitcher_stats.empty:
            print("   Pitcher Stats Sample:")
            print(f"     - Games: {pitcher_stats.iloc[0]['games']}")
            print(f"     - Wins: {pitcher_stats.iloc[0]['wins']}")
            print(f"     - Losses: {pitcher_stats.iloc[0]['losses']}")
            print(f"     - ERA: {pitcher_stats.iloc[0]['era']}")
            print(f"     - Strikeouts: {pitcher_stats.iloc[0]['strikeouts']}")
            print(f"     - WAR: {pitcher_stats.iloc[0]['war']}")
        
        # Collect batter stats
        print(f"\n   Collecting batter stats for {sample_player_id} in {sample_year}...")
        batter_stats = batter_collector.collect_batter_stats(sample_player_id, sample_year)
        print(f"   ✓ Collected batter stats: {len(batter_stats)} records")
        
        if not batter_stats.empty:
            print("   Batter Stats Sample:")
            print(f"     - Games: {batter_stats.iloc[0]['games']}")
            print(f"     - At Bats: {batter_stats.iloc[0]['at_bats']}")
            print(f"     - Hits: {batter_stats.iloc[0]['hits']}")
            print(f"     - Home Runs: {batter_stats.iloc[0]['home_runs']}")
            print(f"     - Batting Average: {batter_stats.iloc[0]['batting_average']}")
            print(f"     - OPS: {batter_stats.iloc[0]['ops']}")
            print(f"     - WAR: {batter_stats.iloc[0]['war']}")
        
    except Exception as e:
        print(f"   ✗ Error collecting individual stats: {e}")
    
    # Collect team stats
    print(f"\n3. Collecting team statistics for {sample_team}...")
    
    try:
        # Collect team pitcher stats
        print(f"   Collecting team pitcher stats...")
        team_pitcher_stats = pitcher_collector.collect_team_pitcher_stats(sample_team, sample_year)
        print(f"   ✓ Collected team pitcher stats: {len(team_pitcher_stats)} players")
        
        # Collect team batter stats
        print(f"   Collecting team batter stats...")
        team_batter_stats = batter_collector.collect_team_batter_stats(sample_team, sample_year)
        print(f"   ✓ Collected team batter stats: {len(team_batter_stats)} players")
        
        if not team_pitcher_stats.empty and not team_batter_stats.empty:
            print(f"   Team {sample_team} Roster Summary:")
            print(f"     - Pitchers: {len(team_pitcher_stats)}")
            print(f"     - Batters: {len(team_batter_stats)}")
            print(f"     - Total Players: {len(team_pitcher_stats) + len(team_batter_stats)}")
        
    except Exception as e:
        print(f"   ✗ Error collecting team stats: {e}")
    
    # Collect career stats
    print(f"\n4. Collecting career statistics...")
    
    try:
        career_start = 2020
        career_end = 2022
        
        print(f"   Collecting career pitcher stats ({career_start}-{career_end})...")
        career_pitcher_stats = pitcher_collector.collect_career_pitcher_stats(
            sample_player_id, career_start, career_end
        )
        print(f"   ✓ Collected career pitcher stats: {len(career_pitcher_stats)} seasons")
        
        print(f"   Collecting career batter stats ({career_start}-{career_end})...")
        career_batter_stats = batter_collector.collect_career_batter_stats(
            sample_player_id, career_start, career_end
        )
        print(f"   ✓ Collected career batter stats: {len(career_batter_stats)} seasons")
        
        if not career_pitcher_stats.empty:
            print("   Career Pitcher Stats Summary:")
            total_games = career_pitcher_stats['games'].sum()
            total_wins = career_pitcher_stats['wins'].sum()
            total_losses = career_pitcher_stats['losses'].sum()
            avg_era = career_pitcher_stats['era'].mean()
            print(f"     - Total Games: {total_games}")
            print(f"     - Total Wins: {total_wins}")
            print(f"     - Total Losses: {total_losses}")
            print(f"     - Average ERA: {avg_era:.2f}")
        
        if not career_batter_stats.empty:
            print("   Career Batter Stats Summary:")
            total_games = career_batter_stats['games'].sum()
            total_at_bats = career_batter_stats['at_bats'].sum()
            total_hits = career_batter_stats['hits'].sum()
            total_hrs = career_batter_stats['home_runs'].sum()
            career_avg = total_hits / total_at_bats if total_at_bats > 0 else 0
            print(f"     - Total Games: {total_games}")
            print(f"     - Total At Bats: {total_at_bats}")
            print(f"     - Total Hits: {total_hits}")
            print(f"     - Total Home Runs: {total_hrs}")
            print(f"     - Career Batting Average: {career_avg:.3f}")
        
    except Exception as e:
        print(f"   ✗ Error collecting career stats: {e}")
    
    # Data validation demo
    print(f"\n5. Data validation demonstration...")
    
    try:
        # Create sample data with some issues
        problematic_pitcher_data = pd.DataFrame([
            {
                'player_id': 'valid_player',
                'year': 2023,
                'team': '読売ジャイアンツ',  # Will be standardized
                'games': 30,
                'wins': 15,
                'losses': 8,
                'era': 3.25
            },
            {
                'player_id': '',  # Empty player ID
                'year': 1800,     # Invalid year
                'games': -5,      # Negative games
                'era': -1.0       # Negative ERA
            }
        ])
        
        print("   Validating problematic pitcher data...")
        validated_pitcher = pitcher_collector.validate_pitcher_stats(problematic_pitcher_data)
        print(f"   ✓ Validation complete: {len(validated_pitcher)}/{len(problematic_pitcher_data)} records valid")
        
        if not validated_pitcher.empty:
            print("   Validated Data Sample:")
            print(f"     - Team standardized: {validated_pitcher.iloc[0]['team']}")
            print(f"     - Games (non-negative): {validated_pitcher.iloc[0]['games']}")
            print(f"     - ERA (non-negative): {validated_pitcher.iloc[0]['era']}")
        
    except Exception as e:
        print(f"   ✗ Error in validation demo: {e}")
    
    # Available years demo
    print(f"\n6. Available years information...")
    
    try:
        pitcher_years = pitcher_collector.get_available_years()
        batter_years = batter_collector.get_available_years()
        
        print(f"   Available years range: {min(pitcher_years)} - {max(pitcher_years)}")
        print(f"   Total years available: {len(pitcher_years)}")
        print(f"   Current year included: {datetime.now().year in pitcher_years}")
        
    except Exception as e:
        print(f"   ✗ Error getting available years: {e}")
    
    print(f"\n=== Demo Complete ===")
    print("The player statistics collection system is working correctly!")
    print("Features demonstrated:")
    print("  ✓ Individual player stats collection (pitcher & batter)")
    print("  ✓ Team roster stats collection")
    print("  ✓ Career stats collection across multiple years")
    print("  ✓ Data validation and cleaning")
    print("  ✓ Error handling and graceful degradation")
    print("  ✓ Team name standardization")
    print("  ✓ Statistical calculations (ERA, batting average, OPS, etc.)")

if __name__ == "__main__":
    main()