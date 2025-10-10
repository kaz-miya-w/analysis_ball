"""
Visualization API routes
"""
from flask import Blueprint, jsonify, request, current_app
import pandas as pd
from visualization.chart_generator import ChartGenerator
from visualization.interactive_chart import InteractiveChart
from analytics.draft_success_analyzer import DraftSuccessAnalyzer
from analytics.player_career_analyzer import PlayerCareerAnalyzer
from analytics.comparison_analyzer import ComparisonAnalyzer
import json

visualization_bp = Blueprint('visualization', __name__)

@visualization_bp.route('/chart/generate', methods=['POST'])
def generate_chart():
    """グラフ生成API"""
    try:
        data = request.get_json()
        chart_type = data.get('chart_type')
        data_source = data.get('data_source')
        time_period = data.get('time_period', 'all')
        filters = data.get('filters', {})
        
        current_app.logger.info(f'Chart generation requested: {chart_type}, {data_source}')
        
        # データソースに基づいてデータを取得
        chart_data = _get_chart_data(data_source, time_period, filters)
        
        if chart_data.empty:
            return jsonify({
                'success': False,
                'message': 'データが見つかりません'
            }), 404
        
        # グラフを生成
        chart_generator = ChartGenerator()
        config = _get_chart_config(chart_type, data_source)
        
        if chart_type == 'bar':
            chart_json = chart_generator.get_chart_json(chart_data, 'bar', config)
        elif chart_type == 'line':
            chart_json = chart_generator.get_chart_json(chart_data, 'line', config)
        elif chart_type == 'scatter':
            chart_json = chart_generator.get_chart_json(chart_data, 'scatter', config)
        elif chart_type == 'pie':
            chart_json = _generate_pie_chart_data(chart_data, config)
        elif chart_type == 'heatmap':
            chart_json = _generate_heatmap_data(chart_data, config)
        elif chart_type == 'box':
            chart_json = _generate_box_plot_data(chart_data, config)
        else:
            return jsonify({
                'success': False,
                'message': f'サポートされていないグラフタイプ: {chart_type}'
            }), 400
        
        return jsonify({
            'success': True,
            'chart_data': json.loads(chart_json),
            'data_info': {
                'total_records': len(chart_data),
                'columns': list(chart_data.columns),
                'date_range': _get_date_range(chart_data)
            }
        })
        
    except Exception as e:
        current_app.logger.error(f'Chart generation failed: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'グラフ生成に失敗しました: {str(e)}'
        }), 500

@visualization_bp.route('/chart/interactive', methods=['POST'])
def generate_interactive_chart():
    """インタラクティブグラフ生成API"""
    try:
        data = request.get_json()
        chart_type = data.get('chart_type')
        data_source = data.get('data_source')
        interactive_config = data.get('interactive_config', {})
        
        current_app.logger.info(f'Interactive chart requested: {chart_type}, {data_source}')
        
        # データを取得
        chart_data = _get_chart_data(data_source, 'all', {})
        
        if chart_data.empty:
            return jsonify({
                'success': False,
                'message': 'データが見つかりません'
            }), 404
        
        # インタラクティブグラフを生成
        interactive_chart = InteractiveChart()
        config = _get_chart_config(chart_type, data_source)
        config.update(interactive_config)
        
        if interactive_config.get('enable_filters'):
            filter_columns = interactive_config.get('filter_columns', [])
            html_chart = interactive_chart.create_filterable_chart(
                chart_data, chart_type, config, filter_columns
            )
        elif interactive_config.get('enable_drill_down'):
            drill_config = interactive_config.get('drill_down_config', {})
            html_chart = interactive_chart.create_drill_down_chart(
                chart_data, chart_type, config, drill_config
            )
        else:
            html_chart = interactive_chart.create_zoomable_chart(
                chart_data, chart_type, config
            )
        
        return jsonify({
            'success': True,
            'html_chart': html_chart,
            'data_info': {
                'total_records': len(chart_data),
                'columns': list(chart_data.columns)
            }
        })
        
    except Exception as e:
        current_app.logger.error(f'Interactive chart generation failed: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'インタラクティブグラフ生成に失敗しました: {str(e)}'
        }), 500

@visualization_bp.route('/chart/preset/<preset_id>')
def load_preset_chart(preset_id):
    """プリセットグラフ読み込みAPI"""
    try:
        current_app.logger.info(f'Preset chart requested: {preset_id}')
        
        preset_configs = {
            'draft-success-by-round': {
                'chart_type': 'bar',
                'data_source': 'draft-success',
                'config': {
                    'title': '指名順位別成功率',
                    'x_column': 'round',
                    'y_column': 'success_rate',
                    'x_title': '指名順位',
                    'y_title': '成功率 (%)'
                }
            },
            'team-performance-trend': {
                'chart_type': 'line',
                'data_source': 'team-performance',
                'config': {
                    'title': '球団成績推移',
                    'x_column': 'year',
                    'y_column': 'success_rate',
                    'x_title': '年度',
                    'y_title': '成功率 (%)',
                    'group_column': 'team'
                }
            },
            'position-distribution': {
                'chart_type': 'pie',
                'data_source': 'position-analysis',
                'config': {
                    'title': 'ポジション分布',
                    'value_column': 'count',
                    'label_column': 'position'
                }
            },
            'war-correlation': {
                'chart_type': 'scatter',
                'data_source': 'player-stats',
                'config': {
                    'title': 'WAR vs 指名順位',
                    'x_column': 'draft_round',
                    'y_column': 'career_war',
                    'x_title': '指名順位',
                    'y_title': 'WAR'
                }
            },
            'performance-heatmap': {
                'chart_type': 'heatmap',
                'data_source': 'team-position-analysis',
                'config': {
                    'title': '球団×ポジション成績ヒートマップ',
                    'x_column': 'team',
                    'y_column': 'position',
                    'z_column': 'avg_war'
                }
            },
            'stats-distribution': {
                'chart_type': 'box',
                'data_source': 'player-stats',
                'config': {
                    'title': 'WAR分布（箱ひげ図）',
                    'column': 'career_war'
                }
            }
        }
        
        if preset_id not in preset_configs:
            return jsonify({
                'success': False,
                'message': f'プリセット「{preset_id}」が見つかりません'
            }), 404
        
        preset = preset_configs[preset_id]
        
        # プリセット設定でグラフを生成
        chart_data = _get_chart_data(preset['data_source'], 'all', {})
        
        if chart_data.empty:
            # サンプルデータを生成
            chart_data = _generate_sample_data(preset['data_source'])
        
        chart_generator = ChartGenerator()
        chart_json = chart_generator.get_chart_json(
            chart_data, preset['chart_type'], preset['config']
        )
        
        return jsonify({
            'success': True,
            'preset_id': preset_id,
            'chart_data': json.loads(chart_json),
            'config': preset
        })
        
    except Exception as e:
        current_app.logger.error(f'Preset chart loading failed: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'プリセットグラフの読み込みに失敗しました: {str(e)}'
        }), 500

@visualization_bp.route('/chart/export', methods=['POST'])
def export_chart():
    """グラフエクスポートAPI"""
    try:
        data = request.get_json()
        chart_data = data.get('chart_data')
        export_format = data.get('format', 'png')
        filename = data.get('filename', 'chart')
        
        current_app.logger.info(f'Chart export requested: {export_format}, {filename}')
        
        # エクスポート処理（実際の実装では、Plotlyのエクスポート機能を使用）
        export_url = f"/static/exports/{filename}.{export_format}"
        
        return jsonify({
            'success': True,
            'export_url': export_url,
            'filename': f"{filename}.{export_format}"
        })
        
    except Exception as e:
        current_app.logger.error(f'Chart export failed: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'グラフのエクスポートに失敗しました: {str(e)}'
        }), 500

def _get_chart_data(data_source, time_period, filters):
    """データソースからグラフ用データを取得"""
    try:
        if data_source == 'draft-success':
            analyzer = DraftSuccessAnalyzer()
            return analyzer.get_success_rate_by_round()
        elif data_source == 'team-performance':
            analyzer = DraftSuccessAnalyzer()
            return analyzer.get_team_performance_trend()
        elif data_source == 'player-stats':
            analyzer = PlayerCareerAnalyzer()
            return analyzer.get_player_stats_summary()
        elif data_source == 'position-analysis':
            analyzer = ComparisonAnalyzer()
            return analyzer.get_position_distribution()
        else:
            # サンプルデータを返す
            return _generate_sample_data(data_source)
    except Exception as e:
        current_app.logger.warning(f'Failed to get real data for {data_source}: {str(e)}')
        return _generate_sample_data(data_source)

def _generate_sample_data(data_source):
    """サンプルデータを生成"""
    if data_source == 'draft-success':
        return pd.DataFrame({
            'round': ['1位', '2位', '3位', '4位', '5位', '6位以降'],
            'success_rate': [78.5, 52.3, 41.7, 32.1, 24.8, 15.2]
        })
    elif data_source == 'team-performance':
        return pd.DataFrame({
            'year': [2019, 2020, 2021, 2022, 2023],
            'success_rate': [35.2, 38.1, 33.7, 41.3, 36.8],
            'team': ['巨人'] * 5
        })
    elif data_source == 'player-stats':
        return pd.DataFrame({
            'draft_round': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            'career_war': [8.2, 6.5, 5.1, 4.3, 3.8, 3.2, 2.9, 2.1, 1.8, 1.2]
        })
    elif data_source == 'position-analysis':
        return pd.DataFrame({
            'position': ['投手', '捕手', '内野手', '外野手'],
            'count': [45, 15, 25, 15]
        })
    else:
        return pd.DataFrame()

def _get_chart_config(chart_type, data_source):
    """グラフタイプとデータソースに基づいて設定を取得"""
    base_configs = {
        'draft-success': {
            'x_column': 'round',
            'y_column': 'success_rate',
            'title': 'ドラフト成功率',
            'x_title': '指名順位',
            'y_title': '成功率 (%)'
        },
        'team-performance': {
            'x_column': 'year',
            'y_column': 'success_rate',
            'title': '球団成績',
            'x_title': '年度',
            'y_title': '成功率 (%)'
        },
        'player-stats': {
            'x_column': 'draft_round',
            'y_column': 'career_war',
            'title': '選手成績',
            'x_title': '指名順位',
            'y_title': 'WAR'
        },
        'position-analysis': {
            'value_column': 'count',
            'label_column': 'position',
            'title': 'ポジション分析'
        }
    }
    
    return base_configs.get(data_source, {})

def _generate_pie_chart_data(data, config):
    """円グラフデータを生成"""
    label_col = config.get('label_column', 'label')
    value_col = config.get('value_column', 'value')
    
    chart_data = {
        'data': [{
            'labels': data[label_col].tolist() if label_col in data.columns else [],
            'values': data[value_col].tolist() if value_col in data.columns else [],
            'type': 'pie'
        }],
        'layout': {
            'title': config.get('title', ''),
            'margin': {'t': 60, 'b': 60, 'l': 60, 'r': 60}
        }
    }
    
    return json.dumps(chart_data, ensure_ascii=False)

def _generate_heatmap_data(data, config):
    """ヒートマップデータを生成"""
    # サンプルヒートマップデータ
    chart_data = {
        'data': [{
            'z': [[1, 20, 30], [20, 1, 60], [30, 60, 1]],
            'x': ['巨人', '阪神', '広島'],
            'y': ['投手', '野手', '捕手'],
            'type': 'heatmap',
            'colorscale': 'Viridis'
        }],
        'layout': {
            'title': config.get('title', ''),
            'margin': {'t': 60, 'b': 60, 'l': 60, 'r': 60}
        }
    }
    
    return json.dumps(chart_data, ensure_ascii=False)

def _generate_box_plot_data(data, config):
    """箱ひげ図データを生成"""
    column = config.get('column', 'value')
    
    chart_data = {
        'data': [{
            'y': data[column].tolist() if column in data.columns else [2.1, 3.5, 4.2, 5.8, 6.1, 7.3, 8.9, 9.2, 10.1, 11.5],
            'type': 'box',
            'name': config.get('title', 'データ分布')
        }],
        'layout': {
            'title': config.get('title', ''),
            'yaxis': {'title': column},
            'margin': {'t': 60, 'b': 60, 'l': 60, 'r': 60}
        }
    }
    
    return json.dumps(chart_data, ensure_ascii=False)

def _get_date_range(data):
    """データの日付範囲を取得"""
    date_columns = ['year', 'date', 'created_at']
    for col in date_columns:
        if col in data.columns:
            try:
                min_date = data[col].min()
                max_date = data[col].max()
                return {'start': str(min_date), 'end': str(max_date)}
            except:
                continue
    return None