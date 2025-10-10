"""
General API routes for the Baseball Analytics application
"""
from flask import Blueprint, jsonify, current_app

api_bp = Blueprint('api', __name__)

@api_bp.route('/health')
def health_check():
    """ヘルスチェックAPI"""
    current_app.logger.info('Health check requested')
    return jsonify({
        'status': 'healthy',
        'message': 'Baseball Analytics API is running',
        'version': '1.0.0'
    })

@api_bp.route('/status')
def system_status():
    """システム状態確認API"""
    current_app.logger.info('System status requested')
    return jsonify({
        'status': 'operational',
        'database': 'connected',
        'services': {
            'data_collection': 'available',
            'analytics': 'available',
            'visualization': 'available'
        }
    })