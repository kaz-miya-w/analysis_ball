"""
Data collection API routes
"""
from flask import Blueprint, jsonify, request, current_app, session
import threading
import uuid
from datetime import datetime
from data_collector.draft_collector import DraftDataCollector
from data_collector.pitcher_stats_collector import PitcherStatsCollector
from data_collector.batter_stats_collector import BatterStatsCollector
from web_app.utils.progress_tracker import ProgressTracker, NotificationManager
from web_app.utils.api_validators import APIValidator, ValidationError, handle_api_errors, validate_request
from database import get_db_session
from models import DraftPick, Player, PitcherStats, BatterStats

data_collection_bp = Blueprint('data_collection', __name__)

@data_collection_bp.route('/draft-picks')
def get_draft_picks():
    """ドラフト指名データ取得API"""
    current_app.logger.info('Draft picks data requested')
    # TODO: データベースからドラフト指名データを取得
    return jsonify({
        'data': [],
        'message': 'Draft picks data endpoint - implementation pending'
    })

@data_collection_bp.route('/draft-picks/<int:year>')
def get_draft_picks_by_year(year):
    """年別ドラフト指名データ取得API"""
    current_app.logger.info(f'Draft picks data for year {year} requested')
    # TODO: 指定年のドラフト指名データを取得
    return jsonify({
        'year': year,
        'data': [],
        'message': f'Draft picks data for {year} - implementation pending'
    })

@data_collection_bp.route('/players')
def get_players():
    """選手データ取得API"""
    current_app.logger.info('Players data requested')
    # TODO: データベースから選手データを取得
    return jsonify({
        'data': [],
        'message': 'Players data endpoint - implementation pending'
    })

@data_collection_bp.route('/players/<player_id>')
def get_player_details(player_id):
    """選手詳細データ取得API"""
    current_app.logger.info(f'Player details for {player_id} requested')
    # TODO: 指定選手の詳細データを取得
    return jsonify({
        'player_id': player_id,
        'data': {},
        'message': f'Player details for {player_id} - implementation pending'
    })

@data_collection_bp.route('/stats/pitchers')
def get_pitcher_stats():
    """投手成績データ取得API"""
    current_app.logger.info('Pitcher stats requested')
    # TODO: データベースから投手成績データを取得
    return jsonify({
        'data': [],
        'message': 'Pitcher stats endpoint - implementation pending'
    })

@data_collection_bp.route('/stats/batters')
def get_batter_stats():
    """打者成績データ取得API"""
    current_app.logger.info('Batter stats requested')
    # TODO: データベースから打者成績データを取得
    return jsonify({
        'data': [],
        'message': 'Batter stats endpoint - implementation pending'
    })

@data_collection_bp.route('/collect/draft/<int:year>', methods=['POST'])
@validate_request({
    'url_params': {
        'year': APIValidator.validate_year
    }
})
@handle_api_errors
def trigger_draft_collection(year):
    """ドラフトデータ収集トリガーAPI"""
    try:
        # Validate year
        current_year = datetime.now().year
        if year < 1936 or year > current_year:
            return jsonify({
                'status': 'error',
                'message': f'Invalid year: {year}. Must be between 1936 and {current_year}'
            }), 400
        
        # Generate unique task ID
        task_id = f'draft_collection_{year}_{uuid.uuid4().hex[:8]}'
        
        # Start background task
        thread = threading.Thread(
            target=_collect_draft_data_background,
            args=(task_id, year)
        )
        thread.daemon = True
        thread.start()
        
        current_app.logger.info(f'Draft data collection started for year {year}, task_id: {task_id}')
        
        return jsonify({
            'status': 'started',
            'task_id': task_id,
            'year': year,
            'message': f'Draft data collection for {year} started'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error starting draft collection for {year}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to start draft collection: {str(e)}'
        }), 500

@data_collection_bp.route('/collect/stats/<player_id>', methods=['POST'])
@validate_request({
    'url_params': {
        'player_id': APIValidator.validate_player_id
    },
    'json_params': {
        'start_year': {'validator': APIValidator.validate_year, 'required': False},
        'end_year': {'validator': APIValidator.validate_year, 'required': False},
        'stats_type': {'validator': APIValidator.validate_stats_type, 'required': False, 'default': 'both'}
    }
})
@handle_api_errors
def trigger_stats_collection(player_id):
    """選手成績データ収集トリガーAPI"""
    try:
        # Validate player_id
        if not player_id or not player_id.strip():
            return jsonify({
                'status': 'error',
                'message': 'Player ID cannot be empty'
            }), 400
        
        # Get optional parameters
        start_year = request.json.get('start_year') if request.json else None
        end_year = request.json.get('end_year') if request.json else None
        stats_type = request.json.get('stats_type', 'both') if request.json else 'both'  # 'pitcher', 'batter', or 'both'
        
        # Generate unique task ID
        task_id = f'stats_collection_{player_id}_{uuid.uuid4().hex[:8]}'
        
        # Start background task
        thread = threading.Thread(
            target=_collect_player_stats_background,
            args=(task_id, player_id, start_year, end_year, stats_type)
        )
        thread.daemon = True
        thread.start()
        
        current_app.logger.info(f'Stats collection started for player {player_id}, task_id: {task_id}')
        
        return jsonify({
            'status': 'started',
            'task_id': task_id,
            'player_id': player_id,
            'start_year': start_year,
            'end_year': end_year,
            'stats_type': stats_type,
            'message': f'Stats collection for {player_id} started'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error starting stats collection for {player_id}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to start stats collection: {str(e)}'
        }), 500

@data_collection_bp.route('/collect/team-stats/<team>/<int:year>', methods=['POST'])
@validate_request({
    'url_params': {
        'team': APIValidator.validate_team_name,
        'year': APIValidator.validate_year
    },
    'json_params': {
        'stats_type': {'validator': APIValidator.validate_stats_type, 'required': False, 'default': 'both'}
    }
})
@handle_api_errors
def trigger_team_stats_collection(team, year):
    """球団成績データ収集トリガーAPI"""
    try:
        # Validate parameters
        current_year = datetime.now().year
        if year < 1936 or year > current_year:
            return jsonify({
                'status': 'error',
                'message': f'Invalid year: {year}. Must be between 1936 and {current_year}'
            }), 400
        
        if not team or not team.strip():
            return jsonify({
                'status': 'error',
                'message': 'Team name cannot be empty'
            }), 400
        
        # Get optional parameters
        stats_type = request.json.get('stats_type', 'both') if request.json else 'both'
        
        # Generate unique task ID
        task_id = f'team_stats_collection_{team}_{year}_{uuid.uuid4().hex[:8]}'
        
        # Start background task
        thread = threading.Thread(
            target=_collect_team_stats_background,
            args=(task_id, team, year, stats_type)
        )
        thread.daemon = True
        thread.start()
        
        current_app.logger.info(f'Team stats collection started for {team} {year}, task_id: {task_id}')
        
        return jsonify({
            'status': 'started',
            'task_id': task_id,
            'team': team,
            'year': year,
            'stats_type': stats_type,
            'message': f'Team stats collection for {team} {year} started'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error starting team stats collection for {team} {year}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to start team stats collection: {str(e)}'
        }), 500

@data_collection_bp.route('/progress/<task_id>')
@handle_api_errors
def get_collection_progress(task_id):
    """収集進捗確認API"""
    try:
        tracker = ProgressTracker.get_from_session(task_id)
        
        if not tracker:
            return jsonify({
                'status': 'not_found',
                'message': f'Task {task_id} not found'
            }), 404
        
        return jsonify(tracker.to_dict())
        
    except Exception as e:
        current_app.logger.error(f'Error getting progress for task {task_id}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to get progress: {str(e)}'
        }), 500

@data_collection_bp.route('/progress')
@handle_api_errors
def get_all_collection_progress():
    """全収集進捗確認API"""
    try:
        trackers = ProgressTracker.get_all_from_session()
        
        return jsonify({
            'tasks': {task_id: tracker.to_dict() for task_id, tracker in trackers.items()}
        })
        
    except Exception as e:
        current_app.logger.error(f'Error getting all progress: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to get progress: {str(e)}'
        }), 500

@data_collection_bp.route('/progress/<task_id>/cancel', methods=['POST'])
@handle_api_errors
def cancel_collection_task(task_id):
    """収集タスクキャンセルAPI"""
    try:
        tracker = ProgressTracker.get_from_session(task_id)
        
        if not tracker:
            return jsonify({
                'status': 'not_found',
                'message': f'Task {task_id} not found'
            }), 404
        
        # Mark task as cancelled
        tracker.error('ユーザーによりキャンセルされました')
        
        return jsonify({
            'status': 'cancelled',
            'task_id': task_id,
            'message': 'Task cancelled successfully'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error cancelling task {task_id}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to cancel task: {str(e)}'
        }), 500

@data_collection_bp.route('/collect/draft/range', methods=['POST'])
@validate_request({
    'json_params': {
        'start_year': {'validator': APIValidator.validate_year, 'required': True},
        'end_year': {'validator': APIValidator.validate_year, 'required': True},
        'overwrite': {'validator': lambda x: isinstance(x, bool), 'required': False, 'default': False}
    }
})
@handle_api_errors
def trigger_draft_range_collection():
    """ドラフトデータ範囲収集トリガーAPI"""
    try:
        start_year = request.json.get('start_year')
        end_year = request.json.get('end_year')
        overwrite = request.json.get('overwrite', False)
        
        # Validate year range
        current_year = datetime.now().year
        if start_year < 1936 or end_year > current_year or start_year > end_year:
            return jsonify({
                'status': 'error',
                'message': f'Invalid year range: {start_year}-{end_year}'
            }), 400
        
        # Generate unique task ID
        task_id = f'draft_range_collection_{start_year}_{end_year}_{uuid.uuid4().hex[:8]}'
        
        # Start background task
        thread = threading.Thread(
            target=_collect_draft_range_background,
            args=(task_id, start_year, end_year, overwrite)
        )
        thread.daemon = True
        thread.start()
        
        current_app.logger.info(f'Draft range collection started for {start_year}-{end_year}, task_id: {task_id}')
        
        return jsonify({
            'status': 'started',
            'task_id': task_id,
            'start_year': start_year,
            'end_year': end_year,
            'overwrite': overwrite,
            'message': f'Draft data collection for {start_year}-{end_year} started'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error starting draft range collection: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to start draft range collection: {str(e)}'
        }), 500

@data_collection_bp.route('/collection-history')
@handle_api_errors
def get_collection_history():
    """収集履歴取得API"""
    try:
        # TODO: Implement actual database query for collection history
        # For now, return sample data
        sample_history = [
            {
                'id': 'hist_001',
                'datetime': '2024-01-15T14:30:00Z',
                'type': 'ドラフト',
                'target': '2023年度',
                'status': '完了',
                'count': 123,
                'duration': '2分30秒',
                'success_count': 123,
                'error_count': 0
            },
            {
                'id': 'hist_002',
                'datetime': '2024-01-15T10:15:00Z',
                'type': '選手成績',
                'target': '田中将大',
                'status': '完了',
                'count': 15,
                'duration': '45秒',
                'success_count': 15,
                'error_count': 0
            },
            {
                'id': 'hist_003',
                'datetime': '2024-01-14T16:45:00Z',
                'type': 'ドラフト',
                'target': '2022年度',
                'status': 'エラー',
                'count': 0,
                'duration': '1分15秒',
                'success_count': 0,
                'error_count': 1
            }
        ]
        
        return jsonify({
            'history': sample_history,
            'total': len(sample_history)
        })
        
    except Exception as e:
        current_app.logger.error(f'Error getting collection history: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to get collection history: {str(e)}'
        }), 500

@data_collection_bp.route('/collection-history/<history_id>')
@handle_api_errors
def get_collection_history_details(history_id):
    """収集履歴詳細取得API"""
    try:
        # TODO: Implement actual database query for history details
        return jsonify({
            'id': history_id,
            'details': 'Collection history details not yet implemented',
            'message': 'History details endpoint - implementation pending'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error getting history details for {history_id}: {str(e)}')
        return jsonify({
            'status': 'error',
            'message': f'Failed to get history details: {str(e)}'
        }), 500

def _collect_draft_data_background(task_id: str, year: int):
    """バックグラウンドでドラフトデータを収集"""
    tracker = ProgressTracker(task_id, 100)
    
    try:
        tracker.update(10, f'{year}年ドラフトデータ収集を開始')
        
        # Initialize collector
        collector = DraftDataCollector()
        
        tracker.update(20, 'ドラフトデータを取得中...')
        
        # Collect draft data
        draft_data = collector.collect_draft_data(year)
        
        if draft_data.empty:
            tracker.error(f'{year}年のドラフトデータが見つかりませんでした')
            return
        
        tracker.update(60, f'{len(draft_data)}件のドラフト指名データを取得')
        
        # Save to database
        db_session = get_db_session()
        try:
            saved_count = 0
            for _, row in draft_data.iterrows():
                # Check if record already exists
                existing = db_session.query(DraftPick).filter_by(
                    year=row['year'],
                    round=row['round'],
                    player_name=row['player_name']
                ).first()
                
                if not existing:
                    draft_pick = DraftPick(
                        id=f"{row['year']}_{row['round']}_{row['pick_number']}",
                        year=row['year'],
                        round=row['round'],
                        pick_number=row.get('pick_number'),
                        player_name=row['player_name'],
                        team=row['team'],
                        position=row.get('position'),
                        high_school=row.get('high_school'),
                        university=row.get('university'),
                        draft_type=row.get('draft_type')
                    )
                    db_session.add(draft_pick)
                    saved_count += 1
            
            db_session.commit()
            tracker.update(90, f'{saved_count}件のデータをデータベースに保存')
            
        except Exception as e:
            db_session.rollback()
            raise e
        finally:
            db_session.close()
        
        tracker.complete(f'{year}年ドラフトデータ収集完了 ({saved_count}件保存)')
        NotificationManager.add_notification(
            f'{year}年ドラフトデータ収集が完了しました ({saved_count}件)',
            'success'
        )
        
    except Exception as e:
        tracker.error(f'ドラフトデータ収集エラー: {str(e)}')
        NotificationManager.add_notification(
            f'{year}年ドラフトデータ収集でエラーが発生しました: {str(e)}',
            'error'
        )

def _collect_player_stats_background(task_id: str, player_id: str, start_year: int = None, end_year: int = None, stats_type: str = 'both'):
    """バックグラウンドで選手成績データを収集"""
    tracker = ProgressTracker(task_id, 100)
    
    try:
        tracker.update(10, f'選手 {player_id} の成績データ収集を開始')
        
        # Set default years if not provided
        if start_year is None:
            start_year = 2000
        if end_year is None:
            end_year = datetime.now().year
        
        total_years = end_year - start_year + 1
        progress_per_year = 70 / total_years  # 70% for data collection
        
        db_session = get_db_session()
        saved_count = 0
        
        try:
            # Collect pitcher stats if requested
            if stats_type in ['pitcher', 'both']:
                tracker.update(20, '投手成績データを収集中...')
                pitcher_collector = PitcherStatsCollector()
                
                for i, year in enumerate(range(start_year, end_year + 1)):
                    try:
                        pitcher_stats = pitcher_collector.collect_pitcher_stats(player_id, year)
                        
                        if not pitcher_stats.empty:
                            for _, row in pitcher_stats.iterrows():
                                existing = db_session.query(PitcherStats).filter_by(
                                    player_id=row['player_id'],
                                    year=row['year']
                                ).first()
                                
                                if not existing:
                                    stats = PitcherStats(
                                        id=f"{row['player_id']}_{row['year']}_P",
                                        player_id=row['player_id'],
                                        year=row['year'],
                                        team=row.get('team'),
                                        games=row.get('games', 0),
                                        wins=row.get('wins', 0),
                                        losses=row.get('losses', 0),
                                        saves=row.get('saves', 0),
                                        innings_pitched=row.get('innings_pitched', 0.0),
                                        earned_runs=row.get('earned_runs', 0),
                                        era=row.get('era', 0.0),
                                        strikeouts=row.get('strikeouts', 0),
                                        walks=row.get('walks', 0),
                                        whip=row.get('whip', 0.0),
                                        war=row.get('war', 0.0)
                                    )
                                    db_session.add(stats)
                                    saved_count += 1
                        
                        progress = 20 + (i + 1) * progress_per_year / 2
                        tracker.update(int(progress), f'投手成績 {year}年 完了')
                        
                    except Exception as e:
                        current_app.logger.warning(f'Failed to collect pitcher stats for {player_id} {year}: {str(e)}')
            
            # Collect batter stats if requested
            if stats_type in ['batter', 'both']:
                tracker.update(50, '打者成績データを収集中...')
                batter_collector = BatterStatsCollector()
                
                for i, year in enumerate(range(start_year, end_year + 1)):
                    try:
                        batter_stats = batter_collector.collect_batter_stats(player_id, year)
                        
                        if not batter_stats.empty:
                            for _, row in batter_stats.iterrows():
                                existing = db_session.query(BatterStats).filter_by(
                                    player_id=row['player_id'],
                                    year=row['year']
                                ).first()
                                
                                if not existing:
                                    stats = BatterStats(
                                        id=f"{row['player_id']}_{row['year']}_B",
                                        player_id=row['player_id'],
                                        year=row['year'],
                                        team=row.get('team'),
                                        games=row.get('games', 0),
                                        at_bats=row.get('at_bats', 0),
                                        hits=row.get('hits', 0),
                                        doubles=row.get('doubles', 0),
                                        triples=row.get('triples', 0),
                                        home_runs=row.get('home_runs', 0),
                                        rbis=row.get('rbis', 0),
                                        runs=row.get('runs', 0),
                                        stolen_bases=row.get('stolen_bases', 0),
                                        batting_average=row.get('batting_average', 0.0),
                                        on_base_percentage=row.get('on_base_percentage', 0.0),
                                        slugging_percentage=row.get('slugging_percentage', 0.0),
                                        ops=row.get('ops', 0.0),
                                        war=row.get('war', 0.0)
                                    )
                                    db_session.add(stats)
                                    saved_count += 1
                        
                        progress = 50 + (i + 1) * progress_per_year / 2
                        tracker.update(int(progress), f'打者成績 {year}年 完了')
                        
                    except Exception as e:
                        current_app.logger.warning(f'Failed to collect batter stats for {player_id} {year}: {str(e)}')
            
            db_session.commit()
            tracker.update(90, f'{saved_count}件のデータをデータベースに保存')
            
        except Exception as e:
            db_session.rollback()
            raise e
        finally:
            db_session.close()
        
        tracker.complete(f'選手 {player_id} の成績データ収集完了 ({saved_count}件保存)')
        NotificationManager.add_notification(
            f'選手 {player_id} の成績データ収集が完了しました ({saved_count}件)',
            'success'
        )
        
    except Exception as e:
        tracker.error(f'選手成績データ収集エラー: {str(e)}')
        NotificationManager.add_notification(
            f'選手 {player_id} の成績データ収集でエラーが発生しました: {str(e)}',
            'error'
        )

def _collect_team_stats_background(task_id: str, team: str, year: int, stats_type: str = 'both'):
    """バックグラウンドで球団成績データを収集"""
    tracker = ProgressTracker(task_id, 100)
    
    try:
        tracker.update(10, f'球団 {team} {year}年の成績データ収集を開始')
        
        db_session = get_db_session()
        saved_count = 0
        
        try:
            # Collect pitcher stats if requested
            if stats_type in ['pitcher', 'both']:
                tracker.update(20, '投手成績データを収集中...')
                pitcher_collector = PitcherStatsCollector()
                pitcher_stats = pitcher_collector.collect_team_pitcher_stats(team, year)
                
                if not pitcher_stats.empty:
                    for _, row in pitcher_stats.iterrows():
                        existing = db_session.query(PitcherStats).filter_by(
                            player_id=row['player_id'],
                            year=row['year']
                        ).first()
                        
                        if not existing:
                            stats = PitcherStats(
                                id=f"{row['player_id']}_{row['year']}_P",
                                player_id=row['player_id'],
                                year=row['year'],
                                team=row.get('team'),
                                games=row.get('games', 0),
                                wins=row.get('wins', 0),
                                losses=row.get('losses', 0),
                                saves=row.get('saves', 0),
                                innings_pitched=row.get('innings_pitched', 0.0),
                                earned_runs=row.get('earned_runs', 0),
                                era=row.get('era', 0.0),
                                strikeouts=row.get('strikeouts', 0),
                                walks=row.get('walks', 0),
                                whip=row.get('whip', 0.0),
                                war=row.get('war', 0.0)
                            )
                            db_session.add(stats)
                            saved_count += 1
                
                tracker.update(50, f'投手成績データ収集完了 ({len(pitcher_stats)}件)')
            
            # Collect batter stats if requested
            if stats_type in ['batter', 'both']:
                tracker.update(60, '打者成績データを収集中...')
                batter_collector = BatterStatsCollector()
                batter_stats = batter_collector.collect_team_batter_stats(team, year)
                
                if not batter_stats.empty:
                    for _, row in batter_stats.iterrows():
                        existing = db_session.query(BatterStats).filter_by(
                            player_id=row['player_id'],
                            year=row['year']
                        ).first()
                        
                        if not existing:
                            stats = BatterStats(
                                id=f"{row['player_id']}_{row['year']}_B",
                                player_id=row['player_id'],
                                year=row['year'],
                                team=row.get('team'),
                                games=row.get('games', 0),
                                at_bats=row.get('at_bats', 0),
                                hits=row.get('hits', 0),
                                doubles=row.get('doubles', 0),
                                triples=row.get('triples', 0),
                                home_runs=row.get('home_runs', 0),
                                rbis=row.get('rbis', 0),
                                runs=row.get('runs', 0),
                                stolen_bases=row.get('stolen_bases', 0),
                                batting_average=row.get('batting_average', 0.0),
                                on_base_percentage=row.get('on_base_percentage', 0.0),
                                slugging_percentage=row.get('slugging_percentage', 0.0),
                                ops=row.get('ops', 0.0),
                                war=row.get('war', 0.0)
                            )
                            db_session.add(stats)
                            saved_count += 1
                
                tracker.update(80, f'打者成績データ収集完了 ({len(batter_stats)}件)')
            
            db_session.commit()
            tracker.update(90, f'{saved_count}件のデータをデータベースに保存')
            
        except Exception as e:
            db_session.rollback()
            raise e
        finally:
            db_session.close()
        
        tracker.complete(f'球団 {team} {year}年の成績データ収集完了 ({saved_count}件保存)')
        NotificationManager.add_notification(
            f'球団 {team} {year}年の成績データ収集が完了しました ({saved_count}件)',
            'success'
        )
        
    except Exception as e:
        tracker.error(f'球団成績データ収集エラー: {str(e)}')
        NotificationManager.add_notification(
            f'球団 {team} {year}年の成績データ収集でエラーが発生しました: {str(e)}',
            'error'
        )

def _collect_draft_range_background(task_id: str, start_year: int, end_year: int, overwrite: bool = False):
    """バックグラウンドで複数年度のドラフトデータを収集"""
    tracker = ProgressTracker(task_id, 100)
    
    try:
        total_years = end_year - start_year + 1
        tracker.update(5, f'{start_year}年〜{end_year}年のドラフトデータ収集を開始 (対象: {total_years}年度)')
        
        collector = DraftDataCollector()
        db_session = get_db_session()
        
        total_saved = 0
        total_errors = 0
        progress_per_year = 85 / total_years  # 85% for data collection, 15% for setup/cleanup
        
        try:
            for i, year in enumerate(range(start_year, end_year + 1)):
                try:
                    base_progress = 10 + (i * progress_per_year)
                    tracker.update(int(base_progress), f'{year}年度のドラフトデータを取得中...')
                    
                    # Collect draft data for this year
                    draft_data = collector.collect_draft_data(year)
                    
                    if draft_data.empty:
                        tracker.update(int(base_progress + progress_per_year * 0.8), f'{year}年度: データが見つかりませんでした')
                        total_errors += 1
                        continue
                    
                    tracker.update(int(base_progress + progress_per_year * 0.6), f'{year}年度: {len(draft_data)}件のデータを処理中...')
                    
                    # Save to database
                    year_saved = 0
                    for _, row in draft_data.iterrows():
                        # Check if record already exists
                        existing = db_session.query(DraftPick).filter_by(
                            year=row['year'],
                            round=row['round'],
                            player_name=row['player_name']
                        ).first()
                        
                        if not existing or overwrite:
                            if existing and overwrite:
                                db_session.delete(existing)
                            
                            draft_pick = DraftPick(
                                id=f"{row['year']}_{row['round']}_{row['pick_number']}",
                                year=row['year'],
                                round=row['round'],
                                pick_number=row.get('pick_number'),
                                player_name=row['player_name'],
                                team=row['team'],
                                position=row.get('position'),
                                high_school=row.get('high_school'),
                                university=row.get('university'),
                                draft_type=row.get('draft_type')
                            )
                            db_session.add(draft_pick)
                            year_saved += 1
                    
                    db_session.commit()
                    total_saved += year_saved
                    
                    tracker.update(int(base_progress + progress_per_year), f'{year}年度完了: {year_saved}件保存')
                    
                except Exception as year_error:
                    current_app.logger.error(f'Error collecting draft data for {year}: {str(year_error)}')
                    tracker.update(int(base_progress + progress_per_year), f'{year}年度エラー: {str(year_error)}')
                    total_errors += 1
                    db_session.rollback()
                    continue
            
            tracker.update(95, f'データベース処理完了: 総計{total_saved}件保存')
            
        except Exception as e:
            db_session.rollback()
            raise e
        finally:
            db_session.close()
        
        if total_errors == 0:
            tracker.complete(f'{start_year}年〜{end_year}年ドラフトデータ収集完了 (総計{total_saved}件保存)')
            NotificationManager.add_notification(
                f'{start_year}年〜{end_year}年ドラフトデータ収集が完了しました (総計{total_saved}件)',
                'success'
            )
        else:
            tracker.complete(f'{start_year}年〜{end_year}年ドラフトデータ収集完了 (総計{total_saved}件保存, {total_errors}年度でエラー)')
            NotificationManager.add_notification(
                f'{start_year}年〜{end_year}年ドラフトデータ収集が完了しました (総計{total_saved}件, {total_errors}年度でエラー)',
                'warning'
            )
        
    except Exception as e:
        tracker.error(f'ドラフトデータ範囲収集エラー: {str(e)}')
        NotificationManager.add_notification(
            f'{start_year}年〜{end_year}年ドラフトデータ収集でエラーが発生しました: {str(e)}',
            'error'
        )