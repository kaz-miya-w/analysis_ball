#!/usr/bin/env python3
"""
Demo script to showcase database models and functionality
"""
from datetime import date
from database import init_db, get_db_session
from models import DraftPick, Player, PitcherStats, BatterStats

def main():
    """Demonstrate database functionality"""
    print("=== Baseball Analytics Database Demo ===\n")
    
    # Initialize database
    print("1. Initializing database...")
    init_db()
    print("   ✓ Database initialized successfully\n")
    
    # Create sample data
    print("2. Creating sample data...")
    
    with get_db_session() as session:
        # Create draft pick
        draft_pick = DraftPick(
            year=2023,
            round=1,
            pick_number=1,
            player_name='田中太郎',
            team='東京ヤクルトスワローズ',
            position='投手',
            high_school='甲子園高校',
            draft_type='高校生'
        )
        session.add(draft_pick)
        session.flush()
        print(f"   ✓ Created draft pick: {draft_pick}")
        
        # Create player
        player = Player(
            name='田中太郎',
            draft_pick_id=draft_pick.id,
            birth_date=date(2005, 4, 15),
            debut_date=date(2023, 4, 1),
            primary_position='投手',
            throws='右',
            bats='右'
        )
        session.add(player)
        session.flush()
        print(f"   ✓ Created player: {player}")
        
        # Create pitcher stats
        pitcher_stats = PitcherStats(
            player_id=player.id,
            year=2023,
            team='東京ヤクルトスワローズ',
            games=25,
            wins=12,
            losses=8,
            saves=0,
            innings_pitched=150.1,
            earned_runs=45,
            era=2.69,
            strikeouts=145,
            walks=35,
            whip=1.15,
            war=3.2
        )
        session.add(pitcher_stats)
        print(f"   ✓ Created pitcher stats: {pitcher_stats}")
        
        # Create batter stats (for two-way player demonstration)
        batter_stats = BatterStats(
            player_id=player.id,
            year=2023,
            team='東京ヤクルトスワローズ',
            games=50,
            at_bats=120,
            hits=36,
            doubles=8,
            triples=1,
            home_runs=5,
            rbis=22,
            runs=18,
            stolen_bases=3,
            batting_average=0.300,
            on_base_percentage=0.350,
            slugging_percentage=0.475,
            ops=0.825,
            war=1.8
        )
        session.add(batter_stats)
        print(f"   ✓ Created batter stats: {batter_stats}")
    
    print("\n3. Querying data...")
    
    with get_db_session() as session:
        # Query player with relationships
        player = session.query(Player).filter_by(name='田中太郎').first()
        
        print(f"   Player: {player.name}")
        print(f"   Draft Info: {player.draft_pick.year}年 {player.draft_pick.round}巡目 {player.draft_pick.team}")
        print(f"   Pitcher Stats: {len(player.pitcher_stats)} seasons")
        print(f"   Batter Stats: {len(player.batter_stats)} seasons")
        
        if player.pitcher_stats:
            p_stats = player.pitcher_stats[0]
            print(f"   2023 Pitching: {p_stats.wins}勝{p_stats.losses}敗 防御率{p_stats.era}")
        
        if player.batter_stats:
            b_stats = player.batter_stats[0]
            print(f"   2023 Batting: 打率{b_stats.batting_average} {b_stats.home_runs}本塁打")
    
    print("\n4. Testing validation...")
    
    try:
        # Test invalid data
        invalid_pick = DraftPick(
            year=1800,  # Invalid year
            round=1,
            player_name='無効選手',
            team='テストチーム'
        )
        print("   ❌ Validation should have failed!")
    except ValueError as e:
        print(f"   ✓ Validation working: {e}")
    
    try:
        # Test calculation methods
        stats = PitcherStats(
            player_id='test',
            year=2023,
            earned_runs=27,
            innings_pitched=90.0
        )
        calculated_era = stats.calculate_era()
        print(f"   ✓ ERA calculation: {calculated_era}")
        
        batter = BatterStats(
            player_id='test',
            year=2023,
            at_bats=400,
            hits=120
        )
        calculated_avg = batter.calculate_batting_average()
        print(f"   ✓ Batting average calculation: {calculated_avg}")
        
    except Exception as e:
        print(f"   ❌ Calculation error: {e}")
    
    print("\n=== Demo completed successfully! ===")

if __name__ == '__main__':
    main()