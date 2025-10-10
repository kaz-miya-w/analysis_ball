"""
Configuration settings for the Baseball Analytics application
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration class"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///baseball_analytics.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Data collection settings
    REQUEST_TIMEOUT = 30
    RETRY_ATTEMPTS = 3
    RATE_LIMIT_DELAY = 1.0
    
    # Session configuration
    SESSION_TIMEOUT = 3600  # 1 hour in seconds
    PERMANENT_SESSION_LIFETIME = 3600
    
    # Logging configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    LOG_FILE = os.environ.get('LOG_FILE') or 'logs/baseball_analytics.log'
    LOG_MAX_BYTES = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT = 10
    
    # Application settings
    ITEMS_PER_PAGE = 20
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file upload
    
    # API settings
    API_RATE_LIMIT = '100 per hour'
    API_TIMEOUT = 30
    
    # Flask-Session settings
    SESSION_TYPE = 'filesystem'
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    SESSION_KEY_PREFIX = 'baseball_analytics:'
    SESSION_FILE_DIR = os.path.join(os.getcwd(), 'flask_session')
    SESSION_FILE_THRESHOLD = 500
    SESSION_FILE_MODE = 384

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    LOG_LEVEL = 'WARNING'

config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}