"""
Database initialization and table creation
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from models import Base
import os
import logging

# Global engine and session factory
_engine = None
_session_factory = None

def init_db(app=None, database_url=None):
    """Initialize database and create tables"""
    global _engine, _session_factory
    
    if database_url:
        db_url = database_url
    elif app:
        db_url = app.config['SQLALCHEMY_DATABASE_URI']
    else:
        db_url = os.environ.get('DATABASE_URL', 'sqlite:///baseball_analytics.db')
    
    # Configure engine with appropriate settings
    if db_url.startswith('sqlite'):
        _engine = create_engine(
            db_url,
            poolclass=StaticPool,
            connect_args={'check_same_thread': False},
            echo=False
        )
    else:
        _engine = create_engine(db_url, echo=False)
    
    # Create session factory
    _session_factory = scoped_session(sessionmaker(bind=_engine))
    
    # Create all tables
    Base.metadata.create_all(_engine)
    
    logging.info(f"Database initialized with URL: {db_url}")
    return _engine

def get_engine():
    """Get the database engine"""
    global _engine
    if _engine is None:
        init_db()
    return _engine

def get_session():
    """Get database session"""
    global _session_factory
    if _session_factory is None:
        init_db()
    return _session_factory()

@contextmanager
def get_db_session():
    """Context manager for database sessions with automatic cleanup"""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Database session error: {e}")
        raise
    finally:
        session.close()

def close_db():
    """Close database connections"""
    global _session_factory
    if _session_factory:
        _session_factory.remove()

def create_tables_sql():
    """Generate SQL for table creation"""
    sql_statements = [
        """
        CREATE TABLE IF NOT EXISTS draft_picks (
            id VARCHAR(50) PRIMARY KEY,
            year INTEGER NOT NULL,
            round INTEGER NOT NULL,
            pick_number INTEGER,
            player_name VARCHAR(100) NOT NULL,
            team VARCHAR(50) NOT NULL,
            position VARCHAR(20),
            high_school VARCHAR(100),
            university VARCHAR(100),
            draft_type VARCHAR(20),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS players (
            id VARCHAR(50) PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            draft_pick_id VARCHAR(50),
            birth_date DATE,
            debut_date DATE,
            retirement_date DATE,
            primary_position VARCHAR(20),
            throws VARCHAR(10),
            bats VARCHAR(10),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (draft_pick_id) REFERENCES draft_picks(id)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS pitcher_stats (
            id VARCHAR(50) PRIMARY KEY,
            player_id VARCHAR(50) NOT NULL,
            year INTEGER NOT NULL,
            team VARCHAR(50),
            games INTEGER DEFAULT 0,
            wins INTEGER DEFAULT 0,
            losses INTEGER DEFAULT 0,
            saves INTEGER DEFAULT 0,
            innings_pitched DECIMAL(5,1) DEFAULT 0.0,
            earned_runs INTEGER DEFAULT 0,
            era DECIMAL(4,2) DEFAULT 0.00,
            strikeouts INTEGER DEFAULT 0,
            walks INTEGER DEFAULT 0,
            whip DECIMAL(4,2) DEFAULT 0.00,
            war DECIMAL(4,1) DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (player_id) REFERENCES players(id),
            UNIQUE(player_id, year)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS batter_stats (
            id VARCHAR(50) PRIMARY KEY,
            player_id VARCHAR(50) NOT NULL,
            year INTEGER NOT NULL,
            team VARCHAR(50),
            games INTEGER DEFAULT 0,
            at_bats INTEGER DEFAULT 0,
            hits INTEGER DEFAULT 0,
            doubles INTEGER DEFAULT 0,
            triples INTEGER DEFAULT 0,
            home_runs INTEGER DEFAULT 0,
            rbis INTEGER DEFAULT 0,
            runs INTEGER DEFAULT 0,
            stolen_bases INTEGER DEFAULT 0,
            batting_average DECIMAL(4,3) DEFAULT 0.000,
            on_base_percentage DECIMAL(4,3) DEFAULT 0.000,
            slugging_percentage DECIMAL(4,3) DEFAULT 0.000,
            ops DECIMAL(4,3) DEFAULT 0.000,
            war DECIMAL(4,1) DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (player_id) REFERENCES players(id),
            UNIQUE(player_id, year)
        );
        """
    ]
    return sql_statements

def execute_table_creation():
    """Execute table creation SQL statements"""
    engine = init_db()
    sql_statements = create_tables_sql()
    
    with engine.connect() as connection:
        for sql in sql_statements:
            connection.execute(text(sql))
        connection.commit()
    
    print("Database tables created successfully!")

if __name__ == '__main__':
    execute_table_creation()