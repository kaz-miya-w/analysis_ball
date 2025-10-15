"""
Baseball Analytics Web Application
Main Flask application entry point
"""
import logging
import os
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, jsonify, session, request, g
from flask_session import Session
from config import get_analytics_config
from database import init_db

def create_app(config_class=None):
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Configure Flask app with default settings
    app.config.update({
        'SECRET_KEY': 'baseball-analytics-secret-key-change-in-production',
        'SESSION_TIMEOUT': 3600,
        'DEBUG': True,
        'TESTING': False
    })
    
    # Configure session
    configure_session(app)
    
    # Initialize database
    init_db()
    
    # Configure logging
    configure_logging(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register request handlers
    register_request_handlers(app)
    
    return app

def configure_session(app):
    """Configure session management"""
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['SESSION_PERMANENT'] = False
    app.config['SESSION_USE_SIGNER'] = True
    app.config['SESSION_KEY_PREFIX'] = 'baseball_analytics:'
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(
        seconds=app.config.get('SESSION_TIMEOUT', 3600)
    )
    
    Session(app)

def configure_logging(app):
    """Configure application logging"""
    if not app.debug and not app.testing:
        # Create logs directory if it doesn't exist
        if not os.path.exists('logs'):
            os.mkdir('logs')
        
        # Configure file handler
        file_handler = RotatingFileHandler(
            'logs/baseball_analytics.log',
            maxBytes=10240000,  # 10MB
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        
        app.logger.setLevel(logging.INFO)
        app.logger.info('Baseball Analytics application startup')

def register_blueprints(app):
    """Register application blueprints"""
    from web_app.routes.main import main_bp
    from web_app.routes.api import api_bp
    from web_app.routes.data_collection import data_collection_bp
    from web_app.routes.analytics import analytics_bp
    from web_app.routes.visualization import visualization_bp
    from web_app.routes.session import session_bp
    from web_app.routes.data_quality import data_quality_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(data_collection_bp, url_prefix='/api/data')
    app.register_blueprint(analytics_bp, url_prefix='/api/analytics')
    app.register_blueprint(visualization_bp, url_prefix='/api/viz')
    app.register_blueprint(session_bp, url_prefix='/api/session')
    app.register_blueprint(data_quality_bp)

def register_error_handlers(app):
    """Register error handlers"""
    
    @app.errorhandler(404)
    def not_found_error(error):
        """404エラーハンドラー"""
        app.logger.warning(f'404 error: {error}')
        
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({
                'error': 'Not Found',
                'message': 'The requested resource was not found'
            }), 404
        
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """500エラーハンドラー"""
        app.logger.error(f'Internal server error: {error}')
        
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({
                'error': 'Internal Server Error',
                'message': 'An internal server error occurred'
            }), 500
        
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(403)
    def forbidden_error(error):
        """403エラーハンドラー"""
        app.logger.warning(f'403 error: {error}')
        
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({
                'error': 'Forbidden',
                'message': 'Access to this resource is forbidden'
            }), 403
        
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(400)
    def bad_request_error(error):
        """400エラーハンドラー"""
        app.logger.warning(f'400 error: {error}')
        
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({
                'error': 'Bad Request',
                'message': 'The request could not be understood by the server'
            }), 400
        
        return render_template('errors/404.html'), 400  # Use 404 template for bad requests in web interface

def register_request_handlers(app):
    """Register request handlers for session management and progress tracking"""
    
    @app.before_request
    def before_request():
        """リクエスト前処理"""
        # セッション初期化
        if 'user_id' not in session:
            session['user_id'] = generate_session_id()
            session['created_at'] = datetime.utcnow().isoformat()
        
        # セッションタイムアウトチェック
        if 'last_activity' in session:
            last_activity = datetime.fromisoformat(session['last_activity'])
            timeout = timedelta(seconds=app.config.get('SESSION_TIMEOUT', 3600))
            
            if datetime.utcnow() - last_activity > timeout:
                session.clear()
                if request.is_json:
                    return jsonify({
                        'error': 'Session Timeout',
                        'message': 'Your session has expired. Please refresh the page.'
                    }), 401
        
        # 最終アクティビティ時刻を更新
        session['last_activity'] = datetime.utcnow().isoformat()
        session.permanent = True
        
        # リクエスト情報をグローバル変数に設定
        g.user_id = session.get('user_id')
        g.request_start_time = datetime.utcnow()
    
    @app.after_request
    def after_request(response):
        """リクエスト後処理"""
        # レスポンス時間をログに記録
        if hasattr(g, 'request_start_time'):
            duration = (datetime.utcnow() - g.request_start_time).total_seconds()
            app.logger.info(f'Request completed in {duration:.3f}s - {request.method} {request.path}')
        
        # セキュリティヘッダーを追加
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        return response

def generate_session_id():
    """セッションIDを生成"""
    import uuid
    return str(uuid.uuid4())



if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)