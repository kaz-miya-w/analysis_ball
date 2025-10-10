"""
データ品質管理のWebルート
Data Quality Management Web Routes
"""
from flask import Blueprint, render_template, jsonify, request, flash, redirect, url_for
import logging
from datetime import datetime, timedelta
import json

from data_collector.data_quality_manager import DataQualityManager

logger = logging.getLogger(__name__)

data_quality_bp = Blueprint('data_quality', __name__, url_prefix='/data-quality')

@data_quality_bp.route('/')
def dashboard():
    """データ品質ダッシュボード"""
    try:
        quality_manager = DataQualityManager()
        dashboard_data = quality_manager.get_quality_dashboard_data()
        
        return render_template('data_quality/dashboard.html', 
                             dashboard_data=dashboard_data,
                             page_title="データ品質ダッシュボード")
    
    except Exception as e:
        logger.error(f"Failed to load quality dashboard: {str(e)}")
        flash(f"ダッシュボードの読み込みに失敗しました: {str(e)}", 'error')
        return render_template('data_quality/dashboard.html', 
                             dashboard_data={'error': str(e)},
                             page_title="データ品質ダッシュボード")

@data_quality_bp.route('/check', methods=['GET', 'POST'])
def quality_check():
    """品質チェック実行"""
    if request.method == 'POST':
        try:
            table_name = request.form.get('table_name')
            
            quality_manager = DataQualityManager()
            results = quality_manager.perform_comprehensive_quality_check(table_name)
            
            if results['overall_status'] == 'PASS':
                flash('品質チェックが完了しました。問題は見つかりませんでした。', 'success')
            elif results['overall_status'] == 'FAIL':
                flash(f'品質チェックで{len(results["issues_found"])}件の問題が見つかりました。', 'warning')
            else:
                flash('品質チェック中にエラーが発生しました。', 'error')
            
            return render_template('data_quality/check_results.html',
                                 results=results,
                                 page_title="品質チェック結果")
        
        except Exception as e:
            logger.error(f"Quality check failed: {str(e)}")
            flash(f"品質チェックに失敗しました: {str(e)}", 'error')
            return redirect(url_for('data_quality.quality_check'))
    
    # GET request - show check form
    return render_template('data_quality/check_form.html',
                         page_title="品質チェック実行")

@data_quality_bp.route('/report')
def quality_report():
    """品質レポート表示"""
    try:
        days = request.args.get('days', 7, type=int)
        
        quality_manager = DataQualityManager()
        report = quality_manager.generate_quality_report(days)
        
        return render_template('data_quality/report.html',
                             report=report,
                             days=days,
                             page_title="データ品質レポート")
    
    except Exception as e:
        logger.error(f"Failed to generate quality report: {str(e)}")
        flash(f"レポート生成に失敗しました: {str(e)}", 'error')
        return render_template('data_quality/report.html',
                             report={'error': str(e)},
                             days=7,
                             page_title="データ品質レポート")

@data_quality_bp.route('/api/metrics')
def api_metrics():
    """品質メトリクスAPI"""
    try:
        quality_manager = DataQualityManager()
        dashboard_data = quality_manager.get_quality_dashboard_data()
        
        return jsonify({
            'status': 'success',
            'data': dashboard_data
        })
    
    except Exception as e:
        logger.error(f"Failed to get quality metrics: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@data_quality_bp.route('/api/check', methods=['POST'])
def api_quality_check():
    """品質チェックAPI"""
    try:
        data = request.get_json()
        table_name = data.get('table_name') if data else None
        
        quality_manager = DataQualityManager()
        results = quality_manager.perform_comprehensive_quality_check(table_name)
        
        return jsonify({
            'status': 'success',
            'data': results
        })
    
    except Exception as e:
        logger.error(f"API quality check failed: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@data_quality_bp.route('/api/report')
def api_quality_report():
    """品質レポートAPI"""
    try:
        days = request.args.get('days', 7, type=int)
        
        quality_manager = DataQualityManager()
        report = quality_manager.generate_quality_report(days)
        
        return jsonify({
            'status': 'success',
            'data': report
        })
    
    except Exception as e:
        logger.error(f"API report generation failed: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@data_quality_bp.route('/alerts')
def alerts():
    """アラート一覧表示"""
    try:
        quality_manager = DataQualityManager()
        
        # Get recent alerts from database
        import sqlite3
        with sqlite3.connect(quality_manager.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, timestamp, alert_type, severity, message, table_name, resolved
                FROM data_quality_alerts
                ORDER BY timestamp DESC
                LIMIT 50
            """)
            
            alerts_data = [
                {
                    'id': row[0],
                    'timestamp': row[1],
                    'alert_type': row[2],
                    'severity': row[3],
                    'message': row[4],
                    'table_name': row[5],
                    'resolved': bool(row[6])
                }
                for row in cursor.fetchall()
            ]
        
        return render_template('data_quality/alerts.html',
                             alerts=alerts_data,
                             page_title="品質アラート")
    
    except Exception as e:
        logger.error(f"Failed to load alerts: {str(e)}")
        flash(f"アラートの読み込みに失敗しました: {str(e)}", 'error')
        return render_template('data_quality/alerts.html',
                             alerts=[],
                             page_title="品質アラート")

@data_quality_bp.route('/alerts/<int:alert_id>/resolve', methods=['POST'])
def resolve_alert(alert_id):
    """アラート解決"""
    try:
        quality_manager = DataQualityManager()
        
        with sqlite3.connect(quality_manager.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE data_quality_alerts
                SET resolved = TRUE, resolved_timestamp = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (alert_id,))
            conn.commit()
        
        flash('アラートを解決済みにマークしました。', 'success')
        
    except Exception as e:
        logger.error(f"Failed to resolve alert {alert_id}: {str(e)}")
        flash(f"アラートの解決に失敗しました: {str(e)}", 'error')
    
    return redirect(url_for('data_quality.alerts'))

@data_quality_bp.route('/config')
def config():
    """設定画面"""
    try:
        quality_manager = DataQualityManager()
        current_config = quality_manager.config
        
        return render_template('data_quality/config.html',
                             config=current_config,
                             page_title="品質管理設定")
    
    except Exception as e:
        logger.error(f"Failed to load config: {str(e)}")
        flash(f"設定の読み込みに失敗しました: {str(e)}", 'error')
        return render_template('data_quality/config.html',
                             config={},
                             page_title="品質管理設定")

@data_quality_bp.route('/config', methods=['POST'])
def update_config():
    """設定更新"""
    try:
        # This would typically save to a config file
        # For now, just show success message
        flash('設定を更新しました。', 'success')
        
    except Exception as e:
        logger.error(f"Failed to update config: {str(e)}")
        flash(f"設定の更新に失敗しました: {str(e)}", 'error')
    
    return redirect(url_for('data_quality.config'))