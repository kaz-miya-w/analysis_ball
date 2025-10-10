"""
Session management and progress tracking API routes
"""
from flask import Blueprint, jsonify, request, session, current_app
from web_app.utils.progress_tracker import ProgressTracker, NotificationManager

session_bp = Blueprint('session', __name__)

@session_bp.route('/status')
def session_status():
    """セッション状態確認API"""
    current_app.logger.info('Session status requested')
    
    return jsonify({
        'session_id': session.get('user_id'),
        'created_at': session.get('created_at'),
        'last_activity': session.get('last_activity'),
        'is_active': True,
        'timeout_in_seconds': current_app.config.get('SESSION_TIMEOUT', 3600)
    })

@session_bp.route('/extend', methods=['POST'])
def extend_session():
    """セッション延長API"""
    current_app.logger.info('Session extension requested')
    
    # セッションの最終アクティビティ時刻を更新（before_requestで自動的に行われる）
    return jsonify({
        'status': 'extended',
        'message': 'Session has been extended',
        'last_activity': session.get('last_activity')
    })

@session_bp.route('/progress/<task_id>')
def get_progress(task_id):
    """進捗状況取得API"""
    tracker = ProgressTracker.get_from_session(task_id)
    
    if not tracker:
        return jsonify({
            'error': 'Task not found',
            'message': f'Progress tracker for task {task_id} not found'
        }), 404
    
    return jsonify(tracker.to_dict())

@session_bp.route('/progress')
def get_all_progress():
    """全進捗状況取得API"""
    trackers = ProgressTracker.get_all_from_session()
    
    return jsonify({
        'tasks': {task_id: tracker.to_dict() for task_id, tracker in trackers.items()},
        'count': len(trackers)
    })

@session_bp.route('/progress/<task_id>/cancel', methods=['POST'])
def cancel_progress(task_id):
    """進捗キャンセルAPI"""
    tracker = ProgressTracker.get_from_session(task_id)
    
    if not tracker:
        return jsonify({
            'error': 'Task not found',
            'message': f'Progress tracker for task {task_id} not found'
        }), 404
    
    tracker.cancel()
    
    return jsonify({
        'status': 'cancelled',
        'message': f'Task {task_id} has been cancelled',
        'progress': tracker.to_dict()
    })

@session_bp.route('/progress/cleanup', methods=['POST'])
def cleanup_progress():
    """完了した進捗をクリーンアップAPI"""
    max_age_hours = request.json.get('max_age_hours', 24) if request.is_json else 24
    
    ProgressTracker.cleanup_completed_tasks(max_age_hours)
    
    return jsonify({
        'status': 'cleaned',
        'message': f'Completed tasks older than {max_age_hours} hours have been cleaned up'
    })

@session_bp.route('/notifications')
def get_notifications():
    """通知取得API"""
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    notifications = NotificationManager.get_notifications(unread_only)
    
    return jsonify({
        'notifications': notifications,
        'count': len(notifications)
    })

@session_bp.route('/notifications', methods=['POST'])
def add_notification():
    """通知追加API"""
    if not request.is_json:
        return jsonify({
            'error': 'Bad Request',
            'message': 'Request must be JSON'
        }), 400
    
    data = request.get_json()
    message = data.get('message')
    category = data.get('category', 'info')
    persistent = data.get('persistent', False)
    
    if not message:
        return jsonify({
            'error': 'Bad Request',
            'message': 'Message is required'
        }), 400
    
    NotificationManager.add_notification(message, category, persistent)
    
    return jsonify({
        'status': 'added',
        'message': 'Notification has been added'
    })

@session_bp.route('/notifications/<notification_id>/read', methods=['POST'])
def mark_notification_read(notification_id):
    """通知既読API"""
    NotificationManager.mark_as_read(notification_id)
    
    return jsonify({
        'status': 'marked_read',
        'message': f'Notification {notification_id} marked as read'
    })

@session_bp.route('/notifications/clear', methods=['POST'])
def clear_notifications():
    """通知クリアAPI"""
    category = request.json.get('category') if request.is_json else None
    
    NotificationManager.clear_notifications(category)
    
    return jsonify({
        'status': 'cleared',
        'message': f'Notifications cleared' + (f' for category {category}' if category else '')
    })

@session_bp.route('/notifications/cleanup', methods=['POST'])
def cleanup_notifications():
    """古い通知クリーンアップAPI"""
    max_age_hours = request.json.get('max_age_hours', 24) if request.is_json else 24
    
    NotificationManager.cleanup_old_notifications(max_age_hours)
    
    return jsonify({
        'status': 'cleaned',
        'message': f'Notifications older than {max_age_hours} hours have been cleaned up'
    })

@session_bp.route('/heartbeat', methods=['POST'])
def heartbeat():
    """ハートビートAPI（セッション維持用）"""
    return jsonify({
        'status': 'alive',
        'timestamp': session.get('last_activity'),
        'session_id': session.get('user_id')
    })