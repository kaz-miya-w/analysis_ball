"""
SQLAlchemy ORM models for baseball analytics data
"""
from sqlalchemy import Column, String, Integer, Date, DateTime, Numeric, ForeignKey
from sqlalchemy.orm import declarative_base, validates
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid
import re

def generate_uuid():
    """Generate UUID string for primary keys"""
    return str(uuid.uuid4())

def utc_now():
    """Get current UTC time"""
    return datetime.now(timezone.utc)

Base = declarative_base()

class DraftPick(Base):
    """ドラフト指名データモデル"""
    __tablename__ = 'draft_picks'
    
    id = Column(String(50), primary_key=True, default=generate_uuid)
    year = Column(Integer, nullable=False)
    round = Column(Integer, nullable=False)
    pick_number = Column(Integer)
    player_name = Column(String(100), nullable=False)
    team = Column(String(50), nullable=False)
    position = Column(String(20))
    high_school = Column(String(100))
    university = Column(String(100))
    draft_type = Column(String(20))
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    # Relationship
    player = relationship("Player", back_populates="draft_pick", uselist=False)
    
    @validates('year')
    def validate_year(self, key, year):
        """Validate draft year"""
        if year < 1936 or year > datetime.now().year:
            raise ValueError(f"Invalid draft year: {year}")
        return year
    
    @validates('round')
    def validate_round(self, key, round_num):
        """Validate draft round"""
        if round_num < 1 or round_num > 20:
            raise ValueError(f"Invalid draft round: {round_num}")
        return round_num
    
    @validates('player_name')
    def validate_player_name(self, key, name):
        """Validate player name"""
        if not name or len(name.strip()) == 0:
            raise ValueError("Player name cannot be empty")
        return name.strip()
    
    def __repr__(self):
        return f"<DraftPick(year={self.year}, round={self.round}, player='{self.player_name}', team='{self.team}')>"

class Player(Base):
    """選手基本データモデル"""
    __tablename__ = 'players'
    
    id = Column(String(50), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    draft_pick_id = Column(String(50), ForeignKey('draft_picks.id'))
    birth_date = Column(Date)
    debut_date = Column(Date)
    retirement_date = Column(Date)
    primary_position = Column(String(20))
    throws = Column(String(10))
    bats = Column(String(10))
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    # Relationships
    draft_pick = relationship("DraftPick", back_populates="player")
    pitcher_stats = relationship("PitcherStats", back_populates="player", cascade="all, delete-orphan")
    batter_stats = relationship("BatterStats", back_populates="player", cascade="all, delete-orphan")
    
    @validates('name')
    def validate_name(self, key, name):
        """Validate player name"""
        if not name or len(name.strip()) == 0:
            raise ValueError("Player name cannot be empty")
        return name.strip()
    
    @validates('throws')
    def validate_throws(self, key, throws):
        """Validate throwing hand"""
        if throws and throws not in ['右', '左', 'R', 'L']:
            raise ValueError(f"Invalid throws value: {throws}")
        return throws
    
    @validates('bats')
    def validate_bats(self, key, bats):
        """Validate batting side"""
        if bats and bats not in ['右', '左', '両', 'R', 'L', 'S']:
            raise ValueError(f"Invalid bats value: {bats}")
        return bats
    
    @validates('debut_date', 'retirement_date')
    def validate_dates(self, key, date_value):
        """Validate career dates"""
        if date_value and self.birth_date and date_value < self.birth_date:
            raise ValueError(f"{key} cannot be before birth date")
        return date_value
    
    def __repr__(self):
        return f"<Player(name='{self.name}', position='{self.primary_position}')>"

class PitcherStats(Base):
    """投手年別成績モデル"""
    __tablename__ = 'pitcher_stats'
    
    id = Column(String(50), primary_key=True, default=generate_uuid)
    player_id = Column(String(50), ForeignKey('players.id'), nullable=False)
    year = Column(Integer, nullable=False)
    team = Column(String(50))
    games = Column(Integer, default=0)
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    saves = Column(Integer, default=0)
    innings_pitched = Column(Numeric(5, 1), default=0.0)
    earned_runs = Column(Integer, default=0)
    era = Column(Numeric(4, 2), default=0.00)
    strikeouts = Column(Integer, default=0)
    walks = Column(Integer, default=0)
    whip = Column(Numeric(4, 2), default=0.00)
    war = Column(Numeric(4, 1), default=0.0)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    # Relationship
    player = relationship("Player", back_populates="pitcher_stats")
    
    @validates('year')
    def validate_year(self, key, year):
        """Validate stats year"""
        if year < 1936 or year > datetime.now().year:
            raise ValueError(f"Invalid stats year: {year}")
        return year
    
    @validates('games', 'wins', 'losses', 'saves', 'earned_runs', 'strikeouts', 'walks')
    def validate_non_negative_integers(self, key, value):
        """Validate non-negative integer stats"""
        if value is not None and value < 0:
            raise ValueError(f"{key} cannot be negative")
        return value
    
    @validates('innings_pitched', 'era', 'whip')
    def validate_non_negative_decimals(self, key, value):
        """Validate non-negative decimal stats"""
        if value is not None and value < 0:
            raise ValueError(f"{key} cannot be negative")
        return value
    
    def calculate_era(self):
        """Calculate ERA from earned runs and innings pitched"""
        if self.innings_pitched and self.innings_pitched > 0:
            return round((self.earned_runs * 9) / float(self.innings_pitched), 2)
        return 0.00
    
    def calculate_whip(self):
        """Calculate WHIP from walks, hits, and innings pitched"""
        if self.innings_pitched and self.innings_pitched > 0:
            # Note: This assumes hits would be stored separately or calculated
            return round((self.walks) / float(self.innings_pitched), 2)
        return 0.00
    
    def __repr__(self):
        return f"<PitcherStats(player_id='{self.player_id}', year={self.year}, era={self.era})>"

class BatterStats(Base):
    """打者年別成績モデル"""
    __tablename__ = 'batter_stats'
    
    id = Column(String(50), primary_key=True, default=generate_uuid)
    player_id = Column(String(50), ForeignKey('players.id'), nullable=False)
    year = Column(Integer, nullable=False)
    team = Column(String(50))
    games = Column(Integer, default=0)
    at_bats = Column(Integer, default=0)
    hits = Column(Integer, default=0)
    doubles = Column(Integer, default=0)
    triples = Column(Integer, default=0)
    home_runs = Column(Integer, default=0)
    rbis = Column(Integer, default=0)
    runs = Column(Integer, default=0)
    stolen_bases = Column(Integer, default=0)
    batting_average = Column(Numeric(4, 3), default=0.000)
    on_base_percentage = Column(Numeric(4, 3), default=0.000)
    slugging_percentage = Column(Numeric(4, 3), default=0.000)
    ops = Column(Numeric(4, 3), default=0.000)
    war = Column(Numeric(4, 1), default=0.0)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    # Relationship
    player = relationship("Player", back_populates="batter_stats")
    
    @validates('year')
    def validate_year(self, key, year):
        """Validate stats year"""
        if year < 1936 or year > datetime.now().year:
            raise ValueError(f"Invalid stats year: {year}")
        return year
    
    @validates('games', 'at_bats', 'doubles', 'triples', 'home_runs', 'rbis', 'runs', 'stolen_bases')
    def validate_non_negative_integers(self, key, value):
        """Validate non-negative integer stats"""
        if value is not None and value < 0:
            raise ValueError(f"{key} cannot be negative")
        return value
    
    @validates('hits')
    def validate_hits(self, key, hits):
        """Validate hits are non-negative and don't exceed at-bats"""
        if hits is not None and hits < 0:
            raise ValueError(f"{key} cannot be negative")
        if hits is not None and self.at_bats is not None and hits > self.at_bats:
            raise ValueError("Hits cannot exceed at-bats")
        return hits
    
    @validates('batting_average', 'on_base_percentage', 'slugging_percentage', 'ops')
    def validate_percentages(self, key, value):
        """Validate percentage stats"""
        if value is not None and (value < 0 or value > 1):
            raise ValueError(f"{key} must be between 0 and 1")
        return value
    
    def calculate_batting_average(self):
        """Calculate batting average from hits and at-bats"""
        if self.at_bats and self.at_bats > 0:
            return round(self.hits / self.at_bats, 3)
        return 0.000
    
    def calculate_slugging_percentage(self):
        """Calculate slugging percentage"""
        if self.at_bats and self.at_bats > 0:
            total_bases = (self.hits - self.doubles - self.triples - self.home_runs) + \
                         (self.doubles * 2) + (self.triples * 3) + (self.home_runs * 4)
            return round(total_bases / self.at_bats, 3)
        return 0.000
    
    def calculate_ops(self):
        """Calculate OPS (On-base Plus Slugging)"""
        return round(self.on_base_percentage + self.slugging_percentage, 3)
    
    def __repr__(self):
        return f"<BatterStats(player_id='{self.player_id}', year={self.year}, avg={self.batting_average})>"