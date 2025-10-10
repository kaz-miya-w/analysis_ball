"""
Main routes for the Baseball Analytics web application
"""
from flask import Blueprint, render_template, current_app

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """ホームページ"""
    current_app.logger.info('Home page accessed')
    return render_template('index.html')

@main_bp.route('/dashboard')
def dashboard():
    """ダッシュボードページ"""
    current_app.logger.info('Dashboard page accessed')
    return render_template('dashboard.html')

@main_bp.route('/data-collection')
def data_collection():
    """データ収集ページ"""
    current_app.logger.info('Data collection page accessed')
    return render_template('data_collection.html')

@main_bp.route('/analytics')
def analytics():
    """分析ページ"""
    current_app.logger.info('Analytics page accessed')
    return render_template('analytics.html')

@main_bp.route('/visualization')
def visualization():
    """可視化ページ"""
    current_app.logger.info('Visualization page accessed')
    return render_template('visualization.html')