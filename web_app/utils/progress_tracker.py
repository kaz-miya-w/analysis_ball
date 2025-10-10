"""
Progress tracking utilities for long-running operations
"""
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from flask import session, current_app

class ProgressTracker:
    """進捗追跡クラス"""
    
    def __init__(self, task_id: str, total_steps: int = 100):
        self.task_id = task_id
        self.total_steps = total_steps
        self.current_step = 0
        self.start_time = datetime.utcnow()
        self.status = 'running'
        self.message = ''
        self.details = {}
        self.error = None
        
        # セッションに進捗情報を保存
        self._save_to_session()
    
    def update(self, step: int, message: str = '', details: Dict[str, Any] = None):
        """進捗を更新"""
        self.current_step = min(step, self.total_steps)
        self.message = message
        if details:
            self.details.update(details)
        
        self._save_to_session()
        current_app.logger.info(f'Progress {self.task_id}: {self.get_percentage():.1f}% - {message}')
    
    def complete(self, message: str = '完了'):
        """タスクを完了状態にする"""
        self.current_step = self.total_steps
        self.status = 'completed'
        self.message = message
        self._save_to_session()
        current_app.logger.info(f'Task {self.task_id} completed')
    
    def error(self, error_message: str, error_details: Dict[str, Any] = None):
        """エラー状態にする"""
        self.status = 'error'
        self.error = error_message
        self.message = f'エラー: {error_message}'
        if error_details:
            self.details.update(error_details)
        
        self._save_to_session()
        current_app.logger.error(f'Task {self.task_id} failed: {error_message}')
    
    def cancel(self):
        """タスクをキャンセル"""
        self.status = 'cancelled'
        self.message = 'キャンセルされました'
        self._save_to_session()
        current_app.logger.info(f'Task {self.task_id} cancelled')
    
    def get_percentage(self) -> float:
        """進捗率を取得"""
        return (self.current_step / self.total_steps) * 100 if self.total_steps > 0 else 0
    
    def get_elapsed_time(self) -> timedelta:
        """経過時間を取得"""
        return datetime.utcnow() - self.start_time
    
    def get_estimated_remaining_time(self) -> Optional[timedelta]:
        """推定残り時間を取得"""
        if self.current_step == 0:
            return None
        
        elapsed = self.get_elapsed_time()
        remaining_steps = self.total_steps - self.current_step
        
        if remaining_steps <= 0:
            return timedelta(0)
        
        time_per_step = elapsed / self.current_step
        return time_per_step * remaining_steps
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式で進捗情報を取得"""
        estimated_remaining = self.get_estimated_remaining_time()
        
        return {
            'task_id': self.task_id,
            'status': self.status,
            'current_step': self.current_step,
            'total_steps': self.total_steps,
            'percentage': self.get_percentage(),
            'message': self.message,
            'details': self.details,
            'error': self.error,
            'start_time': self.start_time.isoformat(),
            'elapsed_time': str(self.get_elapsed_time()),
            'estimated_remaining_time': str(estimated_remaining) if estimated_remaining else None
        }
    
    def _save_to_session(self):
        """セッションに進捗情報を保存"""
        if 'progress_tasks' not in session:
            session['progress_tasks'] = {}
        
        session['progress_tasks'][self.task_id] = self.to_dict()
        session.modified = True
    
    @classmethod
    def get_from_session(cls, task_id: str) -> Optional['ProgressTracker']:
        """セッションから進捗情報を取得"""
        if 'progress_tasks' not in session or task_id not in session['progress_tasks']:
            return None
        
        data = session['progress_tasks'][task_id]
        tracker = cls(task_id, data['total_steps'])
        tracker.current_step = data['current_step']
        tracker.status = data['status']
        tracker.message = data['message']
        tracker.details = data['details']
        tracker.error = data['error']
        tracker.start_time = datetime.fromisoformat(data['start_time'])
        
        return tracker
    
    @classmethod
    def get_all_from_session(cls) -> Dict[str, 'ProgressTracker']:
        """セッションから全ての進捗情報を取得"""
        if 'progress_tasks' not in session:
            return {}
        
        trackers = {}
        for task_id in session['progress_tasks']:
            tracker = cls.get_from_session(task_id)
            if tracker:
                trackers[task_id] = tracker
        
        return trackers
    
    @classmethod
    def cleanup_completed_tasks(cls, max_age_hours: int = 24):
        """完了したタスクをクリーンアップ"""
        if 'progress_tasks' not in session:
            return
        
        current_time = datetime.utcnow()
        tasks_to_remove = []
        
        for task_id, task_data in session['progress_tasks'].items():
            start_time = datetime.fromisoformat(task_data['start_time'])
            age = current_time - start_time
            
            if (task_data['status'] in ['completed', 'error', 'cancelled'] and 
                age > timedelta(hours=max_age_hours)):
                tasks_to_remove.append(task_id)
        
        for task_id in tasks_to_remove:
            del session['progress_tasks'][task_id]
        
        if tasks_to_remove:
            session.modified = True
            current_app.logger.info(f'Cleaned up {len(tasks_to_remove)} completed tasks')


class NotificationManager:
    """通知管理クラス"""
    
    @staticmethod
    def add_notification(message: str, category: str = 'info', persistent: bool = False):
        """通知を追加"""
        if 'notifications' not in session:
            session['notifications'] = []
        
        notification = {
            'id': f'notif_{int(time.time() * 1000)}',
            'message': message,
            'category': category,
            'timestamp': datetime.utcnow().isoformat(),
            'persistent': persistent,
            'read': False
        }
        
        session['notifications'].append(notification)
        session.modified = True
        
        current_app.logger.info(f'Notification added: {category} - {message}')
    
    @staticmethod
    def get_notifications(unread_only: bool = False) -> list:
        """通知を取得"""
        if 'notifications' not in session:
            return []
        
        notifications = session['notifications']
        
        if unread_only:
            notifications = [n for n in notifications if not n['read']]
        
        return notifications
    
    @staticmethod
    def mark_as_read(notification_id: str):
        """通知を既読にする"""
        if 'notifications' not in session:
            return
        
        for notification in session['notifications']:
            if notification['id'] == notification_id:
                notification['read'] = True
                session.modified = True
                break
    
    @staticmethod
    def clear_notifications(category: str = None):
        """通知をクリア"""
        if 'notifications' not in session:
            return
        
        if category:
            session['notifications'] = [
                n for n in session['notifications'] 
                if n['category'] != category or n['persistent']
            ]
        else:
            session['notifications'] = [
                n for n in session['notifications'] 
                if n['persistent']
            ]
        
        session.modified = True
    
    @staticmethod
    def cleanup_old_notifications(max_age_hours: int = 24):
        """古い通知をクリーンアップ"""
        if 'notifications' not in session:
            return
        
        current_time = datetime.utcnow()
        notifications_to_keep = []
        
        for notification in session['notifications']:
            timestamp = datetime.fromisoformat(notification['timestamp'])
            age = current_time - timestamp
            
            if notification['persistent'] or age <= timedelta(hours=max_age_hours):
                notifications_to_keep.append(notification)
        
        if len(notifications_to_keep) != len(session['notifications']):
            session['notifications'] = notifications_to_keep
            session.modified = True