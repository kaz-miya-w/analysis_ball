"""
Analytics API routes
"""
from flask import Blueprint, jsonify, request, current_app
from analytics.draft_success_analyzer import DraftSuccessAnalyzer
from analytics.player_career_analyzer import PlayerCareerAnalyzer
from analytics.comparison_analyzer import ComparisonAnalyzer
from web_app.utils.api_validators import APIValidator, ValidationError, handle_api_errors, validate_request
from database import get_db_session
from datetime import datetime

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/draft-success')
@validate_request({
    'query_params': {
        'start_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': 2010},
        'end_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': datetime.now().year - 1}
    }
})
@handle_api_errors
def draft_success_analysis():
    """ドラフト成功率分析API"""
    try:
        # Get query parameters
        start_year = request.args.get('start_year', type=int)
        end_year = request.args.get('end_year', type=int)
        
        # Set default years if not provided
        if not start_year:
            start_year = 2010
        if not end_year:
            end_year = datetime.now().year - 1
        
        # Validate years
        if start_year > end_year:
            return jsonify({
                'status': 'error',
                'message': 'Start year cannot be greater than end year'
            }), 400
        
        current_app.logger.info(f'Draft success analysis requested for years {start_year}-{end_year}')
        
        db_session = get_db_session()
        try:
            analyzer = DraftSuccessAnalyzer(db_session)
            comparison_analyzer = ComparisonAnalyzer(db_session)
            
            # Get draft class comparison for the period
            years = list(range(start_year, end_year + 1))
            draft_classes = comparison_analyzer.compare_draft_classes_by_year(years)
            
            # Get position success rates
            position_success = comparison_analyzer.analyze_position_success_rates(years)
            
            # Convert DataFrames to dictionaries for JSON response
            draft_classes_data = draft_classes.to_dict('records') if not draft_classes.empty else []
            position_data = position_success.to_dict('records') if not position_success.empty else []
            
            return jsonify({
                'status': 'success',
                'period': f'{start_year}-{end_year}',
                'draft_classes': draft_classes_data,
                'position_success_rates': position_data,
                'summary': {
                    'total_years_analyzed': len(years),
                    'avg_success_rate': draft_classes['success_rate'].mean() if not draft_classes.empty else 0,
                    'best_year': {
                        'year': int(draft_classes.loc[draft_classes['success_rate'].idxmax(), 'year']) if not draft_classes.empty else None,
                        'success_rate': float(draft_classes['success_rate'].max()) if not draft_classes.empty else 0
                    } if not draft_classes.empty else None
                }
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in draft success analysis: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analytics_bp.route('/draft-success/<int:year>')
@validate_request({
    'url_params': {
        'year': APIValidator.validate_year
    }
})
@handle_api_errors
def draft_success_by_year(year):
    """年別ドラフト成功率分析API"""
    try:
        # Validate year
        current_year = datetime.now().year
        if year < 1936 or year > current_year:
            return jsonify({
                'status': 'error',
                'message': f'Invalid year: {year}. Must be between 1936 and {current_year}'
            }), 400
        
        current_app.logger.info(f'Draft success analysis for year {year} requested')
        
        db_session = get_db_session()
        try:
            analyzer = DraftSuccessAnalyzer(db_session)
            
            # Get round-by-round success rates for the year
            round_success = analyzer.calculate_success_rate_by_round(year)
            
            # Convert DataFrame to dictionary for JSON response
            round_data = round_success.to_dict('records') if not round_success.empty else []
            
            # Calculate summary statistics
            summary = {}
            if not round_success.empty:
                summary = {
                    'total_picks': int(round_success['total_picks'].sum()),
                    'successful_picks': int(round_success['successful_picks'].sum()),
                    'overall_success_rate': float(round_success['successful_picks'].sum() / round_success['total_picks'].sum()),
                    'avg_war': float(round_success['avg_war'].mean()),
                    'best_round': {
                        'round': int(round_success.loc[round_success['success_rate'].idxmax(), 'round']),
                        'success_rate': float(round_success['success_rate'].max())
                    }
                }
            
            return jsonify({
                'status': 'success',
                'year': year,
                'round_analysis': round_data,
                'summary': summary
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in draft success analysis for year {year}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analytics_bp.route('/team-performance/<team>')
@validate_request({
    'url_params': {
        'team': APIValidator.validate_team_name
    },
    'query_params': {
        'start_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': 2010},
        'end_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': datetime.now().year - 1}
    }
})
@handle_api_errors
def team_draft_performance(team):
    """球団別ドラフト成績分析API"""
    try:
        # Get query parameters
        start_year = request.args.get('start_year', type=int)
        end_year = request.args.get('end_year', type=int)
        
        # Set default years if not provided
        if not start_year:
            start_year = 2010
        if not end_year:
            end_year = datetime.now().year - 1
        
        # Validate parameters
        if start_year > end_year:
            return jsonify({
                'status': 'error',
                'message': 'Start year cannot be greater than end year'
            }), 400
        
        if not team or not team.strip():
            return jsonify({
                'status': 'error',
                'message': 'Team name cannot be empty'
            }), 400
        
        current_app.logger.info(f'Team draft performance for {team} requested ({start_year}-{end_year})')
        
        db_session = get_db_session()
        try:
            analyzer = DraftSuccessAnalyzer(db_session)
            
            # Get team draft performance analysis
            years = list(range(start_year, end_year + 1))
            team_performance = analyzer.analyze_team_draft_performance(team, years)
            
            if not team_performance:
                return jsonify({
                    'status': 'success',
                    'team': team,
                    'period': f'{start_year}-{end_year}',
                    'message': f'No draft data found for {team} in the specified period',
                    'data': {}
                })
            
            return jsonify({
                'status': 'success',
                'team': team,
                'period': f'{start_year}-{end_year}',
                'data': team_performance
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in team draft performance analysis for {team}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analytics_bp.route('/player-career/<player_id>')
@validate_request({
    'url_params': {
        'player_id': APIValidator.validate_player_id
    }
})
@handle_api_errors
def player_career_analysis(player_id):
    """選手キャリア分析API"""
    try:
        # Validate player_id
        if not player_id or not player_id.strip():
            return jsonify({
                'status': 'error',
                'message': 'Player ID cannot be empty'
            }), 400
        
        current_app.logger.info(f'Player career analysis for {player_id} requested')
        
        db_session = get_db_session()
        try:
            analyzer = PlayerCareerAnalyzer(db_session)
            
            # Get comprehensive career analysis
            career_trajectory = analyzer.analyze_career_trajectory(player_id)
            
            if not career_trajectory:
                return jsonify({
                    'status': 'success',
                    'player_id': player_id,
                    'message': f'No career data found for player {player_id}',
                    'data': {}
                })
            
            # Get peak performance years
            peak_years = analyzer.get_peak_performance_years(player_id)
            
            # Get career WAR
            career_war = analyzer.calculate_career_war(player_id)
            
            return jsonify({
                'status': 'success',
                'player_id': player_id,
                'career_trajectory': career_trajectory,
                'peak_years': peak_years,
                'career_war': career_war
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in player career analysis for {player_id}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analytics_bp.route('/comparison')
@handle_api_errors
def comparison_analysis():
    """比較分析API"""
    try:
        # Get query parameters
        players = request.args.getlist('players')
        years = request.args.getlist('years')
        teams = request.args.getlist('teams')
        comparison_type = request.args.get('type', 'players')  # 'players', 'years', 'teams'
        
        current_app.logger.info(f'Comparison analysis requested: type={comparison_type}')
        
        db_session = get_db_session()
        try:
            analyzer = ComparisonAnalyzer(db_session)
            career_analyzer = PlayerCareerAnalyzer(db_session)
            
            result = {'status': 'success', 'comparison_type': comparison_type}
            
            if comparison_type == 'players' and players:
                # Player comparison
                player_comparison = career_analyzer.compare_players(players)
                result['data'] = player_comparison.to_dict('records') if not player_comparison.empty else []
                result['summary'] = {
                    'players_compared': len(players),
                    'best_player': {
                        'player_id': player_comparison.loc[player_comparison['overall_rank'].idxmin(), 'player_id'] if not player_comparison.empty else None,
                        'player_name': player_comparison.loc[player_comparison['overall_rank'].idxmin(), 'player_name'] if not player_comparison.empty else None
                    } if not player_comparison.empty else None
                }
                
            elif comparison_type == 'years' and years:
                # Draft class comparison
                year_list = [int(y) for y in years]
                draft_classes = analyzer.compare_draft_classes_by_year(year_list)
                result['data'] = draft_classes.to_dict('records') if not draft_classes.empty else []
                result['summary'] = {
                    'years_compared': len(year_list),
                    'best_year': {
                        'year': int(draft_classes.loc[draft_classes['overall_rank'].idxmin(), 'year']) if not draft_classes.empty else None,
                        'success_rate': float(draft_classes.loc[draft_classes['overall_rank'].idxmin(), 'success_rate']) if not draft_classes.empty else 0
                    } if not draft_classes.empty else None
                }
                
            elif comparison_type == 'teams' and teams:
                # Team comparison
                start_year = int(request.args.get('start_year', 2010))
                end_year = int(request.args.get('end_year', datetime.now().year - 1))
                year_list = list(range(start_year, end_year + 1))
                
                team_comparison = analyzer.compare_teams_draft_performance(teams, year_list)
                result['data'] = team_comparison.to_dict('records') if not team_comparison.empty else []
                result['period'] = f'{start_year}-{end_year}'
                result['summary'] = {
                    'teams_compared': len(teams),
                    'best_team': {
                        'team': team_comparison.loc[team_comparison['overall_rank'].idxmin(), 'team'] if not team_comparison.empty else None,
                        'success_rate': float(team_comparison.loc[team_comparison['overall_rank'].idxmin(), 'overall_success_rate']) if not team_comparison.empty else 0
                    } if not team_comparison.empty else None
                }
                
            else:
                return jsonify({
                    'status': 'error',
                    'message': 'Invalid comparison type or missing parameters'
                }), 400
            
            return jsonify(result)
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in comparison analysis: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analytics_bp.route('/position-success')
@validate_request({
    'query_params': {
        'start_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': 2010},
        'end_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': datetime.now().year - 1},
        'position': {'validator': APIValidator.validate_position, 'required': False}
    }
})
@handle_api_errors
def position_success_analysis():
    """ポジション別成功率分析API"""
    try:
        # Get query parameters
        start_year = request.args.get('start_year', type=int)
        end_year = request.args.get('end_year', type=int)
        position = request.args.get('position')  # Optional: filter by specific position
        
        # Set default years if not provided
        if not start_year:
            start_year = 2010
        if not end_year:
            end_year = datetime.now().year - 1
        
        # Validate years
        if start_year > end_year:
            return jsonify({
                'status': 'error',
                'message': 'Start year cannot be greater than end year'
            }), 400
        
        current_app.logger.info(f'Position success analysis requested ({start_year}-{end_year})')
        
        db_session = get_db_session()
        try:
            analyzer = ComparisonAnalyzer(db_session)
            
            # Get position success rates
            years = list(range(start_year, end_year + 1))
            position_success = analyzer.analyze_position_success_rates(years)
            
            # Filter by specific position if requested
            if position and not position_success.empty:
                position_success = position_success[position_success['position'] == position]
            
            # Convert DataFrame to dictionary for JSON response
            position_data = position_success.to_dict('records') if not position_success.empty else []
            
            # Calculate summary statistics
            summary = {}
            if not position_success.empty:
                summary = {
                    'positions_analyzed': len(position_success),
                    'period': f'{start_year}-{end_year}',
                    'best_position': {
                        'position': position_success.loc[position_success['success_rate'].idxmax(), 'position'],
                        'success_rate': float(position_success['success_rate'].max())
                    },
                    'avg_success_rate': float(position_success['success_rate'].mean()),
                    'total_picks_analyzed': int(position_success['total_picks'].sum())
                }
            
            return jsonify({
                'status': 'success',
                'period': f'{start_year}-{end_year}',
                'position_filter': position,
                'data': position_data,
                'summary': summary
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in position success analysis: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analytics_bp.route('/players/search')
@validate_request({
    'query_params': {
        'q': {'validator': lambda x: len(x.strip()) >= 2, 'required': True}
    }
})
@handle_api_errors
def search_players():
    """選手検索API"""
    try:
        query = request.args.get('q', '').strip()
        
        if len(query) < 2:
            return jsonify({
                'status': 'error',
                'message': 'Search query must be at least 2 characters'
            }), 400
        
        current_app.logger.info(f'Player search requested: {query}')
        
        db_session = get_db_session()
        try:
            from models import Player, DraftPick
            
            # Search players by name (case-insensitive partial match)
            players = db_session.query(Player).join(DraftPick, Player.draft_pick_id == DraftPick.id)\
                .filter(Player.name.ilike(f'%{query}%'))\
                .limit(10)\
                .all()
            
            player_list = []
            for player in players:
                draft_pick = db_session.query(DraftPick).filter(DraftPick.id == player.draft_pick_id).first()
                player_list.append({
                    'id': player.id,
                    'name': player.name,
                    'team': draft_pick.team if draft_pick else 'Unknown',
                    'position': player.primary_position or 'Unknown',
                    'draft_year': draft_pick.year if draft_pick else None
                })
            
            return jsonify({
                'status': 'success',
                'query': query,
                'players': player_list,
                'count': len(player_list)
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error in player search: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Search failed: {str(e)}'
        }), 500

@analytics_bp.route('/visualization-data')
@validate_request({
    'query_params': {
        'type': {'validator': APIValidator.validate_chart_type, 'required': True},
        'start_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': 2010},
        'end_year': {'validator': APIValidator.validate_year, 'required': False, 'type': int, 'default': datetime.now().year - 1}
    }
})
@handle_api_errors
def get_visualization_data():
    """可視化データ取得API"""
    try:
        # Get query parameters
        chart_type = request.args.get('type', 'draft_success_trend')
        start_year = request.args.get('start_year', type=int, default=2010)
        end_year = request.args.get('end_year', type=int, default=datetime.now().year - 1)
        
        current_app.logger.info(f'Visualization data requested: type={chart_type}')
        
        db_session = get_db_session()
        try:
            analyzer = ComparisonAnalyzer(db_session)
            
            years = list(range(start_year, end_year + 1))
            
            if chart_type == 'draft_success_trend':
                # Draft success rate trend over years
                draft_classes = analyzer.compare_draft_classes_by_year(years)
                data = {
                    'labels': [str(year) for year in draft_classes['year'].tolist()] if not draft_classes.empty else [],
                    'datasets': [{
                        'label': 'Success Rate',
                        'data': draft_classes['success_rate'].tolist() if not draft_classes.empty else [],
                        'type': 'line'
                    }, {
                        'label': 'Average WAR',
                        'data': draft_classes['average_war_per_player'].tolist() if not draft_classes.empty else [],
                        'type': 'bar'
                    }] if not draft_classes.empty else []
                }
                
            elif chart_type == 'position_comparison':
                # Position success rate comparison
                position_success = analyzer.analyze_position_success_rates(years)
                data = {
                    'labels': position_success['position'].tolist() if not position_success.empty else [],
                    'datasets': [{
                        'label': 'Success Rate',
                        'data': position_success['success_rate'].tolist() if not position_success.empty else [],
                        'type': 'bar'
                    }] if not position_success.empty else []
                }
                
            elif chart_type == 'round_efficiency':
                # Draft round efficiency analysis
                round_efficiency = analyzer.analyze_draft_round_efficiency(years)
                data = {
                    'labels': [f'Round {r}' for r in round_efficiency['round'].tolist()] if not round_efficiency.empty else [],
                    'datasets': [{
                        'label': 'Success Rate',
                        'data': round_efficiency['success_rate'].tolist() if not round_efficiency.empty else [],
                        'type': 'bar'
                    }, {
                        'label': 'Average WAR',
                        'data': round_efficiency['avg_war'].tolist() if not round_efficiency.empty else [],
                        'type': 'line'
                    }] if not round_efficiency.empty else []
                }
                
            else:
                return jsonify({
                    'status': 'error',
                    'message': f'Unknown chart type: {chart_type}'
                }), 400
            
            return jsonify({
                'status': 'success',
                'chart_type': chart_type,
                'period': f'{start_year}-{end_year}',
                'data': data
            })
            
        finally:
            db_session.close()
            
    except Exception as e:
        current_app.logger.error(f'Error getting visualization data: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to get visualization data: {str(e)}'
        }), 500