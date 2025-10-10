"""
Unit tests for database functionality
"""
import pytest
import os
import tempfile
from datetime import date, datetime
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from database import init_db, get_session, get_db_session, create_tables_sql, close_db
from models import Base, DraftPick, Player, PitcherStats, BatterStats

class TestDatabase:
    """Test database initialization and table creation"""
    
    def setup_method(self):
        """Setup test database"""
        self.test_db_fd, self.test_db_path = tempfile.mkstemp()
        self.test_db_url = f'sqlite:///{self.test_db_path}'
        
    def teardown_method(self):
        """Cleanup test database"""
        close_db()
        os.close(self.test_db_fd)
        try:
            os.unlink(self.test_db_path)
        except PermissionError:
            # File may still be in use on Windows
            pass
    
    def test_init_db(self):
        """Test database initialization"""
        engine = init_db(database_url=self.test_db_url)
        assert engine is not None
        
        # Check if tables exist
        inspector = engine.dialect.get_table_names(engine.connect())
        expected_tables = ['draft_picks', 'players', 'pitcher_stats', 'batter_stats']
        
        for table in expected_tables:
            assert table in inspector
    
    def test_session_management(self):
        """Test database session management"""
        init_db(database_url=self.test_db_url)
        
        # Test get_session
        session = get_session()
        assert session is not None
        session.close()
        
        # Test context manager
        with get_db_session() as session:
            draft_pick = DraftPick(
                year=2023,
                round=1,
                player_name='テスト選手',
                team='テストチーム'
            )
            session.add(draft_pick)
        
        # Verify data was saved
        with get_db_session() as session:
            saved_pick = session.query(DraftPick).filter_by(player_name='テスト選手').first()
            assert saved_pick is not None
            assert saved_pick.year == 2023
    
    def test_create_tables_sql(self):
        """Test SQL table creation statements"""
        sql_statements = create_tables_sql()
        assert len(sql_statements) == 4
        
        # Check that each statement contains CREATE TABLE
        for sql in sql_statements:
            assert 'CREATE TABLE' in sql

class TestDraftPickModel:
    """Test DraftPick model functionality"""
    
    def setup_method(self):
        """Setup test database"""
        self.test_db_fd, self.test_db_path = tempfile.mkstemp()
        self.test_db_url = f'sqlite:///{self.test_db_path}'
        init_db(database_url=self.test_db_url)
        
    def teardown_method(self):
        """Cleanup test database"""
        close_db()
        os.close(self.test_db_fd)
        try:
            os.unlink(self.test_db_path)
        except PermissionError:
            pass
    
    def test_draft_pick_creation(self):
        """Test DraftPick model creation"""
        draft_pick = DraftPick(
            year=2023,
            round=1,
            pick_number=1,
            player_name='テスト選手',
            team='テストチーム',
            position='投手'
        )
        assert draft_pick.year == 2023
        assert draft_pick.round == 1
        assert draft_pick.player_name == 'テスト選手'
        
        # Test with explicit ID
        draft_pick_with_id = DraftPick(
            id='test_id',
            year=2023,
            round=1,
            player_name='テスト選手',
            team='テストチーム'
        )
        assert draft_pick_with_id.id == 'test_id'
    
    def test_draft_pick_validation(self):
        """Test DraftPick validation"""
        # Test invalid year
        with pytest.raises(ValueError, match="Invalid draft year"):
            DraftPick(year=1900, round=1, player_name='テスト', team='テスト')
        
        # Test invalid round
        with pytest.raises(ValueError, match="Invalid draft round"):
            DraftPick(year=2023, round=25, player_name='テスト', team='テスト')
        
        # Test empty player name
        with pytest.raises(ValueError, match="Player name cannot be empty"):
            DraftPick(year=2023, round=1, player_name='', team='テスト')
    
    def test_draft_pick_database_operations(self):
        """Test DraftPick database operations"""
        with get_db_session() as session:
            draft_pick = DraftPick(
                year=2023,
                round=1,
                player_name='データベーステスト選手',
                team='テストチーム'
            )
            session.add(draft_pick)
            session.flush()
            pick_id = draft_pick.id
            
            # UUID should be generated when persisted
            assert pick_id is not None
            assert len(pick_id) > 0
        
        # Verify data was saved
        with get_db_session() as session:
            saved_pick = session.query(DraftPick).filter_by(id=pick_id).first()
            assert saved_pick is not None
            assert saved_pick.player_name == 'データベーステスト選手'

class TestPlayerModel:
    """Test Player model functionality"""
    
    def setup_method(self):
        """Setup test database"""
        self.test_db_fd, self.test_db_path = tempfile.mkstemp()
        self.test_db_url = f'sqlite:///{self.test_db_path}'
        init_db(database_url=self.test_db_url)
        
    def teardown_method(self):
        """Cleanup test database"""
        close_db()
        os.close(self.test_db_fd)
        try:
            os.unlink(self.test_db_path)
        except PermissionError:
            pass
    
    def test_player_creation(self):
        """Test Player model creation"""
        player = Player(
            name='テスト選手',
            primary_position='投手',
            throws='右',
            bats='右'
        )
        assert player.name == 'テスト選手'
        assert player.throws == '右'
        
        # Test with explicit ID
        player_with_id = Player(
            id='test_player_id',
            name='テスト選手',
            primary_position='投手'
        )
        assert player_with_id.id == 'test_player_id'
    
    def test_player_validation(self):
        """Test Player validation"""
        # Test empty name
        with pytest.raises(ValueError, match="Player name cannot be empty"):
            Player(name='')
        
        # Test invalid throws
        with pytest.raises(ValueError, match="Invalid throws value"):
            Player(name='テスト', throws='無効')
        
        # Test invalid bats
        with pytest.raises(ValueError, match="Invalid bats value"):
            Player(name='テスト', bats='無効')
    
    def test_player_relationships(self):
        """Test Player relationships with other models"""
        with get_db_session() as session:
            # Create draft pick
            draft_pick = DraftPick(
                year=2023,
                round=1,
                player_name='関係テスト選手',
                team='テストチーム'
            )
            session.add(draft_pick)
            session.flush()
            
            # Create player linked to draft pick
            player = Player(
                name='関係テスト選手',
                draft_pick_id=draft_pick.id,
                primary_position='投手'
            )
            session.add(player)
            session.flush()
            
            # Verify relationship
            assert player.draft_pick == draft_pick
            assert draft_pick.player == player

class TestPitcherStatsModel:
    """Test PitcherStats model functionality"""
    
    def setup_method(self):
        """Setup test database"""
        self.test_db_fd, self.test_db_path = tempfile.mkstemp()
        self.test_db_url = f'sqlite:///{self.test_db_path}'
        init_db(database_url=self.test_db_url)
        
    def teardown_method(self):
        """Cleanup test database"""
        close_db()
        os.close(self.test_db_fd)
        try:
            os.unlink(self.test_db_path)
        except PermissionError:
            pass
    
    def test_pitcher_stats_creation(self):
        """Test PitcherStats model creation"""
        with get_db_session() as session:
            player = Player(name='投手テスト')
            session.add(player)
            session.flush()
            
            pitcher_stats = PitcherStats(
                player_id=player.id,
                year=2023,
                wins=10,
                losses=5,
                era=3.50,
                innings_pitched=150.0
            )
            assert pitcher_stats.wins == 10
            assert pitcher_stats.era == 3.50
    
    def test_pitcher_stats_validation(self):
        """Test PitcherStats validation"""
        # Test invalid year
        with pytest.raises(ValueError, match="Invalid stats year"):
            PitcherStats(player_id='test', year=1900)
        
        # Test negative values
        with pytest.raises(ValueError, match="wins cannot be negative"):
            PitcherStats(player_id='test', year=2023, wins=-1)
    
    def test_pitcher_stats_calculations(self):
        """Test PitcherStats calculation methods"""
        stats = PitcherStats(
            player_id='test',
            year=2023,
            earned_runs=50,
            innings_pitched=150.0,
            walks=40
        )
        
        # Test ERA calculation
        calculated_era = stats.calculate_era()
        expected_era = round((50 * 9) / 150.0, 2)
        assert calculated_era == expected_era

class TestBatterStatsModel:
    """Test BatterStats model functionality"""
    
    def setup_method(self):
        """Setup test database"""
        self.test_db_fd, self.test_db_path = tempfile.mkstemp()
        self.test_db_url = f'sqlite:///{self.test_db_path}'
        init_db(database_url=self.test_db_url)
        
    def teardown_method(self):
        """Cleanup test database"""
        close_db()
        os.close(self.test_db_fd)
        try:
            os.unlink(self.test_db_path)
        except PermissionError:
            pass
    
    def test_batter_stats_creation(self):
        """Test BatterStats model creation"""
        with get_db_session() as session:
            player = Player(name='打者テスト')
            session.add(player)
            session.flush()
            
            batter_stats = BatterStats(
                player_id=player.id,
                year=2023,
                at_bats=500,
                hits=150,
                home_runs=25,
                batting_average=0.300
            )
            assert batter_stats.hits == 150
            assert batter_stats.batting_average == 0.300
    
    def test_batter_stats_validation(self):
        """Test BatterStats validation"""
        # Test invalid year
        with pytest.raises(ValueError, match="Invalid stats year"):
            BatterStats(player_id='test', year=1900)
        
        # Test negative values
        with pytest.raises(ValueError, match="hits cannot be negative"):
            BatterStats(player_id='test', year=2023, hits=-1)
        
        # Test invalid percentage
        with pytest.raises(ValueError, match="batting_average must be between 0 and 1"):
            BatterStats(player_id='test', year=2023, batting_average=1.5)
    
    def test_batter_stats_calculations(self):
        """Test BatterStats calculation methods"""
        stats = BatterStats(
            player_id='test',
            year=2023,
            at_bats=500,
            hits=150,
            doubles=30,
            triples=5,
            home_runs=25,
            on_base_percentage=0.350,
            slugging_percentage=0.500
        )
        
        # Test batting average calculation
        calculated_avg = stats.calculate_batting_average()
        expected_avg = round(150 / 500, 3)
        assert calculated_avg == expected_avg
        
        # Test OPS calculation
        calculated_ops = stats.calculate_ops()
        expected_ops = round(0.350 + 0.500, 3)
        assert calculated_ops == expected_ops

class TestModelIntegration:
    """Test integration between models"""
    
    def setup_method(self):
        """Setup test database"""
        self.test_db_fd, self.test_db_path = tempfile.mkstemp()
        self.test_db_url = f'sqlite:///{self.test_db_path}'
        init_db(database_url=self.test_db_url)
        
    def teardown_method(self):
        """Cleanup test database"""
        close_db()
        os.close(self.test_db_fd)
        try:
            os.unlink(self.test_db_path)
        except PermissionError:
            pass
    
    def test_complete_player_data_flow(self):
        """Test complete data flow from draft to stats"""
        with get_db_session() as session:
            # Create draft pick
            draft_pick = DraftPick(
                year=2023,
                round=1,
                player_name='統合テスト選手',
                team='テストチーム',
                position='投手'
            )
            session.add(draft_pick)
            session.flush()
            
            # Create player
            player = Player(
                name='統合テスト選手',
                draft_pick_id=draft_pick.id,
                primary_position='投手',
                birth_date=date(1995, 4, 1),
                debut_date=date(2023, 4, 1)
            )
            session.add(player)
            session.flush()
            
            # Create pitcher stats
            pitcher_stats = PitcherStats(
                player_id=player.id,
                year=2023,
                team='テストチーム',
                wins=15,
                losses=8,
                era=2.85,
                innings_pitched=200.0
            )
            session.add(pitcher_stats)
            
            # Create batter stats (for two-way player)
            batter_stats = BatterStats(
                player_id=player.id,
                year=2023,
                team='テストチーム',
                at_bats=100,
                hits=30,
                batting_average=0.300
            )
            session.add(batter_stats)
        
        # Verify all relationships work
        with get_db_session() as session:
            saved_player = session.query(Player).filter_by(name='統合テスト選手').first()
            assert saved_player is not None
            assert saved_player.draft_pick is not None
            assert saved_player.draft_pick.year == 2023
            assert len(saved_player.pitcher_stats) == 1
            assert len(saved_player.batter_stats) == 1
            assert saved_player.pitcher_stats[0].wins == 15
            assert float(saved_player.batter_stats[0].batting_average) == 0.300

if __name__ == '__main__':
    pytest.main([__file__, '-v'])