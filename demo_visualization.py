"""
データ可視化機能のデモンストレーション

ChartGenerator, InteractiveChart, DashboardBuilderの使用例を示す
"""

import pandas as pd
import numpy as np
from visualization import ChartGenerator, InteractiveChart, DashboardBuilder


def create_sample_data():
    """サンプルデータを作成"""
    np.random.seed(42)
    
    # 野球チームの成績データ
    data = pd.DataFrame({
        'year': list(range(2020, 2025)) * 2,
        'team': ['Giants'] * 5 + ['Tigers'] * 5,
        'wins': [85, 88, 92, 78, 85, 75, 82, 88, 95, 80],
        'losses': [77, 74, 70, 84, 77, 87, 80, 74, 67, 82],
        'era': [3.45, 3.12, 2.98, 4.15, 3.22, 4.02, 3.78, 3.45, 2.85, 3.95],
        'home_runs': [180, 195, 210, 165, 188, 155, 175, 190, 220, 170],
        'attendance': [2.8, 3.1, 3.5, 2.2, 2.9, 2.5, 2.7, 3.0, 3.8, 2.6]
    })
    
    return data


def demo_chart_generator():
    """ChartGeneratorのデモ"""
    print("=== ChartGenerator Demo ===")
    
    data = create_sample_data()
    chart_gen = ChartGenerator()
    
    # 棒グラフの作成
    bar_config = {
        'x_column': 'year',
        'y_column': 'wins',
        'color_column': 'team',
        'title': 'チーム別年間勝利数',
        'x_title': '年度',
        'y_title': '勝利数'
    }
    
    bar_chart = chart_gen.create_bar_chart(data, bar_config)
    print(f"棒グラフ生成完了: {len(bar_chart)} 文字")
    
    # 線グラフの作成
    line_config = {
        'x_column': 'year',
        'y_column': ['wins', 'losses'],
        'title': '勝敗数推移',
        'x_title': '年度',
        'y_title': '試合数'
    }
    
    line_chart = chart_gen.create_line_chart(data, line_config)
    print(f"線グラフ生成完了: {len(line_chart)} 文字")
    
    # 散布図の作成
    scatter_config = {
        'x_column': 'wins',
        'y_column': 'era',
        'size_column': 'home_runs',
        'color_column': 'team',
        'title': '勝利数とERAの関係',
        'x_title': '勝利数',
        'y_title': 'ERA'
    }
    
    scatter_chart = chart_gen.create_scatter_plot(data, scatter_config)
    print(f"散布図生成完了: {len(scatter_chart)} 文字")


def demo_interactive_chart():
    """InteractiveChartのデモ"""
    print("\n=== InteractiveChart Demo ===")
    
    data = create_sample_data()
    interactive_chart = InteractiveChart()
    
    # ズーム機能付きグラフ
    config = {
        'x_column': 'year',
        'y_column': 'wins',
        'title': 'インタラクティブな勝利数推移'
    }
    
    zoomable_chart = interactive_chart.create_zoomable_chart(data, 'line', config)
    print(f"ズーム機能付きグラフ生成完了: {len(zoomable_chart)} 文字")
    
    # フィルタ機能付きグラフ
    filterable_chart = interactive_chart.create_filterable_chart(
        data, 'bar', config, ['team', 'year']
    )
    print(f"フィルタ機能付きグラフ生成完了: {len(filterable_chart)} 文字")
    
    # ドリルダウン機能付きグラフ
    drill_config = {
        'drill_column': 'team',
        'detail_columns': ['wins', 'losses'],
        'aggregation_func': 'sum'
    }
    
    drill_chart = interactive_chart.create_drill_down_chart(
        data, 'bar', config, drill_config
    )
    print(f"ドリルダウン機能付きグラフ生成完了: {len(drill_chart)} 文字")


def demo_dashboard_builder():
    """DashboardBuilderのデモ"""
    print("\n=== DashboardBuilder Demo ===")
    
    data = create_sample_data()
    dashboard_builder = DashboardBuilder()
    
    # 基本ダッシュボード
    dashboard_config = {
        'title': '野球チーム成績ダッシュボード',
        'layout': 'grid_2x2',
        'charts': [
            {
                'chart_type': 'line',
                'config': {
                    'x_column': 'year',
                    'y_column': 'wins',
                    'title': '勝利数推移'
                }
            },
            {
                'chart_type': 'bar',
                'config': {
                    'x_column': 'team',
                    'y_column': 'era',
                    'title': 'チーム別ERA'
                }
            },
            {
                'chart_type': 'scatter',
                'config': {
                    'x_column': 'wins',
                    'y_column': 'attendance',
                    'title': '勝利数と観客動員数'
                }
            }
        ],
        'filters': {
            'columns': ['team', 'year'],
            'position': 'top'
        }
    }
    
    dashboard = dashboard_builder.create_dashboard(data, dashboard_config)
    print(f"基本ダッシュボード生成完了: {len(dashboard)} 文字")
    
    # KPIダッシュボード
    kpi_config = {
        'kpis': [
            {
                'name': '総勝利数',
                'column': 'wins',
                'calculation': 'sum',
                'format': 'number'
            },
            {
                'name': '平均ERA',
                'column': 'era',
                'calculation': 'mean',
                'format': 'decimal'
            },
            {
                'name': '最大本塁打数',
                'column': 'home_runs',
                'calculation': 'max',
                'format': 'number'
            }
        ],
        'charts': [
            {
                'chart_type': 'line',
                'config': {
                    'x_column': 'year',
                    'y_column': 'home_runs',
                    'title': '本塁打数推移'
                }
            }
        ],
        'layout': 'kpi_with_charts'
    }
    
    kpi_dashboard = dashboard_builder.create_kpi_dashboard(data, kpi_config)
    print(f"KPIダッシュボード生成完了: {len(kpi_dashboard)} 文字")
    
    # 比較ダッシュボード
    giants_data = data[data['team'] == 'Giants'].copy()
    tigers_data = data[data['team'] == 'Tigers'].copy()
    
    comparison_data = {
        'Giants': giants_data,
        'Tigers': tigers_data
    }
    
    comparison_config = {
        'comparison_type': 'side_by_side',
        'charts': [
            {
                'chart_type': 'line',
                'config': {
                    'x_column': 'year',
                    'y_column': 'wins',
                    'title': '勝利数比較'
                }
            }
        ],
        'metrics': ['wins', 'losses']
    }
    
    comparison_dashboard = dashboard_builder.create_comparison_dashboard(
        comparison_data, comparison_config
    )
    print(f"比較ダッシュボード生成完了: {len(comparison_dashboard)} 文字")


def main():
    """メイン関数"""
    print("データ可視化機能デモンストレーション開始")
    print("=" * 50)
    
    try:
        demo_chart_generator()
        demo_interactive_chart()
        demo_dashboard_builder()
        
        print("\n" + "=" * 50)
        print("全ての可視化機能のデモが正常に完了しました！")
        print("\n生成されたグラフの特徴:")
        print("- ChartGenerator: 基本的なグラフ生成（棒グラフ、線グラフ、散布図）")
        print("- InteractiveChart: インタラクティブ機能（ズーム、フィルタ、ドリルダウン）")
        print("- DashboardBuilder: 複合ダッシュボード（基本、KPI、比較）")
        
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()