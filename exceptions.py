"""
Baseball Analytics System - Custom Exceptions

This module defines custom exception classes for better error handling
and more specific error reporting throughout the application.
"""

class BaseballAnalyticsException(Exception):
    """
    Base exception class for Baseball Analytics System
    All custom exceptions should inherit from this class
    """
    def __init__(self, message: str, error_code: str = None, details: dict = None):
        """
        Initialize base exception
        
        Args:
            message: Human-readable error message
            error_code: Machine-readable error code
            details: Additional error details
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
    
    def to_dict(self) -> dict:
        """Convert exception to dictionary for JSON serialization"""
        return {
            'error_type': self.__class__.__name__,
            'error_code': self.error_code,
            'message': self.message,
            'details': self.details
        }

# Data Collection Exceptions
class DataCollectionException(BaseballAnalyticsException):
    """Base exception for data collection operations"""
    pass

class ScrapingException(DataCollectionException):
    """Exception raised during web scraping operations"""
    pass

class DataValidationException(DataCollectionException):
    """Exception raised when data validation fails"""
    pass

class DataSourceException(DataCollectionException):
    """Exception raised when data source is unavailable or invalid"""
    pass

class RateLimitException(ScrapingException):
    """Exception raised when rate limiting is triggered"""
    pass

class ParsingException(ScrapingException):
    """Exception raised when HTML/data parsing fails"""
    pass

# Database Exceptions
class DatabaseException(BaseballAnalyticsException):
    """Base exception for database operations"""
    pass

class ConnectionException(DatabaseException):
    """Exception raised when database connection fails"""
    pass

class QueryException(DatabaseException):
    """Exception raised when database query fails"""
    pass

class IntegrityException(DatabaseException):
    """Exception raised when data integrity constraints are violated"""
    pass

class MigrationException(DatabaseException):
    """Exception raised during database migrations"""
    pass

# Analytics Exceptions
class AnalyticsException(BaseballAnalyticsException):
    """Base exception for analytics operations"""
    pass

class InsufficientDataException(AnalyticsException):
    """Exception raised when insufficient data is available for analysis"""
    pass

class CalculationException(AnalyticsException):
    """Exception raised when statistical calculations fail"""
    pass

class ConfigurationException(AnalyticsException):
    """Exception raised when analytics configuration is invalid"""
    pass

class ModelException(AnalyticsException):
    """Exception raised during predictive modeling operations"""
    pass

# Visualization Exceptions
class VisualizationException(BaseballAnalyticsException):
    """Base exception for visualization operations"""
    pass

class ChartGenerationException(VisualizationException):
    """Exception raised when chart generation fails"""
    pass

class RenderingException(VisualizationException):
    """Exception raised when rendering fails"""
    pass

# API Exceptions
class APIException(BaseballAnalyticsException):
    """Base exception for API operations"""
    pass

class AuthenticationException(APIException):
    """Exception raised when authentication fails"""
    pass

class AuthorizationException(APIException):
    """Exception raised when authorization fails"""
    pass

class ValidationException(APIException):
    """Exception raised when API input validation fails"""
    pass

class ResourceNotFoundException(APIException):
    """Exception raised when requested resource is not found"""
    pass

class RateLimitExceededException(APIException):
    """Exception raised when API rate limit is exceeded"""
    pass

# Configuration Exceptions
class ConfigException(BaseballAnalyticsException):
    """Base exception for configuration operations"""
    pass

class ConfigFileException(ConfigException):
    """Exception raised when configuration file operations fail"""
    pass

class ConfigValidationException(ConfigException):
    """Exception raised when configuration validation fails"""
    pass

# Data Quality Exceptions
class DataQualityException(BaseballAnalyticsException):
    """Base exception for data quality operations"""
    pass

class QualityCheckException(DataQualityException):
    """Exception raised when quality checks fail"""
    pass

class CleaningException(DataQualityException):
    """Exception raised during data cleaning operations"""
    pass

class AlertException(DataQualityException):
    """Exception raised when quality alerts cannot be sent"""
    pass

# Utility functions for exception handling
def handle_database_error(func):
    """
    Decorator to handle database-related exceptions
    Converts SQLAlchemy exceptions to custom exceptions
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # Import here to avoid circular imports
            import sqlalchemy.exc as sa_exc
            
            if isinstance(e, sa_exc.OperationalError):
                raise ConnectionException(
                    "Database connection failed",
                    error_code="DB_CONNECTION_ERROR",
                    details={'original_error': str(e)}
                )
            elif isinstance(e, sa_exc.IntegrityError):
                raise IntegrityException(
                    "Data integrity constraint violated",
                    error_code="DB_INTEGRITY_ERROR",
                    details={'original_error': str(e)}
                )
            elif isinstance(e, sa_exc.SQLAlchemyError):
                raise DatabaseException(
                    "Database operation failed",
                    error_code="DB_OPERATION_ERROR",
                    details={'original_error': str(e)}
                )
            else:
                # Re-raise non-database exceptions
                raise
    
    return wrapper

def handle_requests_error(func):
    """
    Decorator to handle HTTP request-related exceptions
    Converts requests exceptions to custom exceptions
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # Import here to avoid circular imports
            import requests.exceptions as req_exc
            
            if isinstance(e, req_exc.ConnectionError):
                raise DataSourceException(
                    "Failed to connect to data source",
                    error_code="CONNECTION_ERROR",
                    details={'original_error': str(e)}
                )
            elif isinstance(e, req_exc.Timeout):
                raise DataSourceException(
                    "Request timed out",
                    error_code="TIMEOUT_ERROR",
                    details={'original_error': str(e)}
                )
            elif isinstance(e, req_exc.HTTPError):
                raise ScrapingException(
                    f"HTTP error occurred: {e.response.status_code}",
                    error_code="HTTP_ERROR",
                    details={
                        'status_code': e.response.status_code,
                        'original_error': str(e)
                    }
                )
            elif isinstance(e, req_exc.RequestException):
                raise ScrapingException(
                    "Request failed",
                    error_code="REQUEST_ERROR",
                    details={'original_error': str(e)}
                )
            else:
                # Re-raise non-requests exceptions
                raise
    
    return wrapper

def handle_validation_error(func):
    """
    Decorator to handle validation-related exceptions
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except (ValueError, TypeError, KeyError) as e:
            raise DataValidationException(
                f"Data validation failed: {str(e)}",
                error_code="VALIDATION_ERROR",
                details={'original_error': str(e)}
            )
        except Exception:
            # Re-raise other exceptions
            raise
    
    return wrapper

# Exception context manager for better error handling
class ExceptionContext:
    """
    Context manager for handling exceptions with additional context
    """
    def __init__(self, operation: str, **context):
        """
        Initialize exception context
        
        Args:
            operation: Description of the operation being performed
            **context: Additional context information
        """
        self.operation = operation
        self.context = context
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # Add context to the exception if it's one of our custom exceptions
            if isinstance(exc_val, BaseballAnalyticsException):
                exc_val.details.update({
                    'operation': self.operation,
                    **self.context
                })
        
        # Don't suppress the exception
        return False

# Error reporting utilities
def format_error_for_logging(exception: Exception) -> dict:
    """
    Format exception for structured logging
    
    Args:
        exception: Exception to format
        
    Returns:
        Dictionary with formatted error information
    """
    if isinstance(exception, BaseballAnalyticsException):
        return exception.to_dict()
    else:
        return {
            'error_type': exception.__class__.__name__,
            'error_code': 'UNKNOWN_ERROR',
            'message': str(exception),
            'details': {}
        }

def format_error_for_api(exception: Exception) -> dict:
    """
    Format exception for API response
    
    Args:
        exception: Exception to format
        
    Returns:
        Dictionary suitable for JSON API response
    """
    error_info = format_error_for_logging(exception)
    
    # Remove sensitive details for API response
    api_response = {
        'error': error_info['error_type'],
        'message': error_info['message'],
        'code': error_info['error_code']
    }
    
    # Only include details that are safe for API consumers
    safe_details = {}
    details = error_info.get('details', {})
    
    for key, value in details.items():
        if key not in ['original_error', 'traceback']:
            safe_details[key] = value
    
    if safe_details:
        api_response['details'] = safe_details
    
    return api_response