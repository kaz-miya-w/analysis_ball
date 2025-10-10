"""
API request validation utilities
"""
from functools import wraps
from flask import request, jsonify, current_app
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
import re

class ValidationError(Exception):
    """Custom validation error"""
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(message)

class APIValidator:
    """API request validation class"""
    
    @staticmethod
    def validate_year(year: int, field_name: str = 'year') -> int:
        """Validate year parameter"""
        current_year = datetime.now().year
        min_year = 1936  # NPB founding year
        
        if not isinstance(year, int):
            raise ValidationError(f'{field_name} must be an integer', field_name)
        
        if year < min_year or year > current_year:
            raise ValidationError(
                f'{field_name} must be between {min_year} and {current_year}',
                field_name
            )
        
        return year
    
    @staticmethod
    def validate_year_range(start_year: int, end_year: int) -> tuple:
        """Validate year range parameters"""
        start_year = APIValidator.validate_year(start_year, 'start_year')
        end_year = APIValidator.validate_year(end_year, 'end_year')
        
        if start_year > end_year:
            raise ValidationError('start_year cannot be greater than end_year')
        
        # Limit range to prevent excessive queries
        if end_year - start_year > 50:
            raise ValidationError('Year range cannot exceed 50 years')
        
        return start_year, end_year
    
    @staticmethod
    def validate_player_id(player_id: str) -> str:
        """Validate player ID parameter"""
        if not player_id or not isinstance(player_id, str):
            raise ValidationError('player_id is required and must be a string', 'player_id')
        
        player_id = player_id.strip()
        if not player_id:
            raise ValidationError('player_id cannot be empty', 'player_id')
        
        # Basic format validation (alphanumeric and underscores)
        if not re.match(r'^[a-zA-Z0-9_]+$', player_id):
            raise ValidationError(
                'player_id must contain only alphanumeric characters and underscores',
                'player_id'
            )
        
        if len(player_id) > 50:
            raise ValidationError('player_id cannot exceed 50 characters', 'player_id')
        
        return player_id
    
    @staticmethod
    def validate_team_name(team: str) -> str:
        """Validate team name parameter"""
        if not team or not isinstance(team, str):
            raise ValidationError('team is required and must be a string', 'team')
        
        team = team.strip()
        if not team:
            raise ValidationError('team cannot be empty', 'team')
        
        # List of valid NPB team names
        valid_teams = [
            '巨人', 'ヤクルト', '阪神', '中日', '広島', 'DeNA',
            'ソフトバンク', '日本ハム', 'ロッテ', '西武', 'オリックス', '楽天',
            # Alternative names
            '読売', '東京ヤクルト', '阪神タイガース', '中日ドラゴンズ', 
            '広島カープ', '横浜DeNA', 'ソフトバンクホークス', '日本ハムファイターズ',
            '千葉ロッテ', '西武ライオンズ', 'オリックスバファローズ', '楽天イーグルス'
        ]
        
        if team not in valid_teams:
            raise ValidationError(
                f'Invalid team name. Valid teams: {", ".join(valid_teams[:12])}',
                'team'
            )
        
        return team
    
    @staticmethod
    def validate_position(position: str) -> str:
        """Validate position parameter"""
        if not position or not isinstance(position, str):
            raise ValidationError('position is required and must be a string', 'position')
        
        position = position.strip()
        if not position:
            raise ValidationError('position cannot be empty', 'position')
        
        valid_positions = ['投手', '捕手', '内野手', '外野手']
        
        if position not in valid_positions:
            raise ValidationError(
                f'Invalid position. Valid positions: {", ".join(valid_positions)}',
                'position'
            )
        
        return position
    
    @staticmethod
    def validate_stats_type(stats_type: str) -> str:
        """Validate stats type parameter"""
        if not stats_type or not isinstance(stats_type, str):
            raise ValidationError('stats_type is required and must be a string', 'stats_type')
        
        stats_type = stats_type.strip().lower()
        valid_types = ['pitcher', 'batter', 'both']
        
        if stats_type not in valid_types:
            raise ValidationError(
                f'Invalid stats_type. Valid types: {", ".join(valid_types)}',
                'stats_type'
            )
        
        return stats_type
    
    @staticmethod
    def validate_comparison_type(comparison_type: str) -> str:
        """Validate comparison type parameter"""
        if not comparison_type or not isinstance(comparison_type, str):
            raise ValidationError('comparison_type is required and must be a string', 'comparison_type')
        
        comparison_type = comparison_type.strip().lower()
        valid_types = ['players', 'years', 'teams']
        
        if comparison_type not in valid_types:
            raise ValidationError(
                f'Invalid comparison_type. Valid types: {", ".join(valid_types)}',
                'comparison_type'
            )
        
        return comparison_type
    
    @staticmethod
    def validate_chart_type(chart_type: str) -> str:
        """Validate chart type parameter"""
        if not chart_type or not isinstance(chart_type, str):
            raise ValidationError('chart_type is required and must be a string', 'chart_type')
        
        chart_type = chart_type.strip().lower()
        valid_types = ['draft_success_trend', 'position_comparison', 'round_efficiency']
        
        if chart_type not in valid_types:
            raise ValidationError(
                f'Invalid chart_type. Valid types: {", ".join(valid_types)}',
                'chart_type'
            )
        
        return chart_type
    
    @staticmethod
    def validate_player_list(players: List[str], max_count: int = 10) -> List[str]:
        """Validate list of player IDs"""
        if not players or not isinstance(players, list):
            raise ValidationError('players must be a non-empty list', 'players')
        
        if len(players) > max_count:
            raise ValidationError(f'Cannot compare more than {max_count} players', 'players')
        
        validated_players = []
        for i, player_id in enumerate(players):
            try:
                validated_player = APIValidator.validate_player_id(player_id)
                validated_players.append(validated_player)
            except ValidationError as e:
                raise ValidationError(f'Invalid player at index {i}: {e.message}', 'players')
        
        # Check for duplicates
        if len(set(validated_players)) != len(validated_players):
            raise ValidationError('Duplicate players are not allowed', 'players')
        
        return validated_players
    
    @staticmethod
    def validate_year_list(years: List[Union[str, int]], max_count: int = 20) -> List[int]:
        """Validate list of years"""
        if not years or not isinstance(years, list):
            raise ValidationError('years must be a non-empty list', 'years')
        
        if len(years) > max_count:
            raise ValidationError(f'Cannot compare more than {max_count} years', 'years')
        
        validated_years = []
        for i, year in enumerate(years):
            try:
                year_int = int(year)
                validated_year = APIValidator.validate_year(year_int)
                validated_years.append(validated_year)
            except (ValueError, ValidationError) as e:
                raise ValidationError(f'Invalid year at index {i}: {str(e)}', 'years')
        
        # Check for duplicates
        if len(set(validated_years)) != len(validated_years):
            raise ValidationError('Duplicate years are not allowed', 'years')
        
        return sorted(validated_years)
    
    @staticmethod
    def validate_team_list(teams: List[str], max_count: int = 12) -> List[str]:
        """Validate list of team names"""
        if not teams or not isinstance(teams, list):
            raise ValidationError('teams must be a non-empty list', 'teams')
        
        if len(teams) > max_count:
            raise ValidationError(f'Cannot compare more than {max_count} teams', 'teams')
        
        validated_teams = []
        for i, team in enumerate(teams):
            try:
                validated_team = APIValidator.validate_team_name(team)
                validated_teams.append(validated_team)
            except ValidationError as e:
                raise ValidationError(f'Invalid team at index {i}: {e.message}', 'teams')
        
        # Check for duplicates
        if len(set(validated_teams)) != len(validated_teams):
            raise ValidationError('Duplicate teams are not allowed', 'teams')
        
        return validated_teams

def validate_request(validation_rules: Dict[str, Any]):
    """Decorator for API request validation"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Validate URL parameters
                for param_name, validation_func in validation_rules.get('url_params', {}).items():
                    if param_name in kwargs:
                        kwargs[param_name] = validation_func(kwargs[param_name])
                
                # Validate query parameters
                for param_name, validation_config in validation_rules.get('query_params', {}).items():
                    validation_func = validation_config['validator']
                    required = validation_config.get('required', False)
                    default = validation_config.get('default')
                    
                    param_value = request.args.get(param_name, type=validation_config.get('type'))
                    
                    if param_value is None:
                        if required:
                            raise ValidationError(f'{param_name} is required', param_name)
                        elif default is not None:
                            param_value = default
                    
                    if param_value is not None:
                        request.validated_params = getattr(request, 'validated_params', {})
                        request.validated_params[param_name] = validation_func(param_value)
                
                # Validate JSON body parameters
                if validation_rules.get('json_params') and request.is_json:
                    json_data = request.get_json()
                    if json_data:
                        for param_name, validation_config in validation_rules['json_params'].items():
                            validation_func = validation_config['validator']
                            required = validation_config.get('required', False)
                            default = validation_config.get('default')
                            
                            param_value = json_data.get(param_name, default)
                            
                            if param_value is None and required:
                                raise ValidationError(f'{param_name} is required', param_name)
                            
                            if param_value is not None:
                                request.validated_json = getattr(request, 'validated_json', {})
                                request.validated_json[param_name] = validation_func(param_value)
                
                return f(*args, **kwargs)
                
            except ValidationError as e:
                current_app.logger.warning(f'Validation error in {f.__name__}: {e.message}')
                return jsonify({
                    'status': 'error',
                    'error_type': 'validation_error',
                    'message': e.message,
                    'field': e.field
                }), 400
            except Exception as e:
                current_app.logger.error(f'Unexpected error in validation for {f.__name__}: {str(e)}')
                return jsonify({
                    'status': 'error',
                    'error_type': 'internal_error',
                    'message': 'An unexpected error occurred during validation'
                }), 500
        
        return decorated_function
    return decorator

def handle_api_errors(f):
    """Decorator for standardized API error handling"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValidationError as e:
            current_app.logger.warning(f'Validation error in {f.__name__}: {e.message}')
            return jsonify({
                'status': 'error',
                'error_type': 'validation_error',
                'message': e.message,
                'field': e.field
            }), 400
        except ValueError as e:
            current_app.logger.warning(f'Value error in {f.__name__}: {str(e)}')
            return jsonify({
                'status': 'error',
                'error_type': 'value_error',
                'message': str(e)
            }), 400
        except Exception as e:
            current_app.logger.error(f'Unexpected error in {f.__name__}: {str(e)}')
            return jsonify({
                'status': 'error',
                'error_type': 'internal_error',
                'message': 'An internal server error occurred'
            }), 500
    
    return decorated_function