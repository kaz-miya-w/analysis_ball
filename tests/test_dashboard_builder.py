"""
DashboardBuilderクラスのテスト
"""

import pytest
import pandas as pd
import numpy as np
from visualization.dashboard_builder import DashboardBuilder


class TestDashboardBuilder:
    """DashboardBuilderクラスのテストケース"""
    
    def setup_method(self):
        """テスト用データの準備"""
        self.dashboard_builder = DashboardBuilder()
        
        # テスト用データフレーム
        np.random.seed(42)
        self.test_data = pd.DataFrame({
            'year': [2020, 2021, 2022, 2023, 2024],
            'wins': [15, 18, 12, 20, 16],
            'losses': [10, 8, 15, 5, 12],
            'era': [3.45, 2.98, 4.12, 2.75, 3.22],
            'team': ['A', 'A', 'B', 'B', 'A'],
            'war': [2.1, 3.5, 1.8, 4.2, 2.9],
            'date': pd.date_range('2020-01-01', periods=5, freq='YE')
        })
        
        # 比較用データセット
        self.comparison_data = {
            'Team A': self.test_data[self.test_data['team'] == 'A'].copy(),
            'Team B': self.test_data[self.test_data['team'] == 'B'].copy()
        }
    
    def test_create_dashboard_basic(self):
        """基本ダッシュボード作成のテスト"""
        dashboard_config = {
            'title': 'Test Dashboard',
            'layout': 'grid_2x2',
            'charts': [
                {
                    'chart_type': 'line',
                    'config': {
                        'x_column': 'year',
                        'y_column': 'wins',
                        'title': 'Wins Trend'
                    }
                },
                {
                    'chart_type': 'bar',
                    'config': {
                        'x_column': 'team',
                        'y_column': 'era',
                        'title': 'ERA by Team'
                    }
                }
            ]
        }
        
        result = self.dashboard_builder.create_dashboard(self.test_data, dashboard_config)
        
        assert isinstance(result, str)
        assert 'Test Dashboard' in result or 'plotly' in result.lower()
        assert 'Wins Trend' in result or 'ERA by Team' in result
    
    def test_create_dashboard_with_filters(self):
        """フィルタ付きダッシュボード作成のテスト"""
        dashboard_config = {
            'title': 'Filtered Dashboard',
            'layout': 'grid_2x2',
            'charts': [
                {
                    'chart_type': 'line',
                    'config': {
                        'x_column': 'year',
                        'y_column': 'wins',
                        'title': 'Wins Trend'
                    }
                }
            ],
            'filters': {
                'columns': ['team', 'year'],
                'position': 'top'
            }
        }
        
        result = self.dashboard_builder.create_dashboard(self.test_data, dashboard_config)
        
        assert isinstance(result, str)
        assert 'dashboard-filters' in result
        assert 'applyDashboardFilters' in result
        assert 'resetDashboardFilters' in result
    
    def test_create_dashboard_empty_charts(self):
        """空のグラフ設定でのエラーテスト"""
        dashboard_config = {
            'title': 'Empty Dashboard',
            'charts': []
        }
        
        with pytest.raises(ValueError, match="グラフ設定が空です"):
            self.dashboard_builder.create_dashboard(self.test_data, dashboard_config)
    
    def test_create_kpi_dashboard(self):
        """KPIダッシュボード作成のテスト"""
        kpi_config = {
            'kpis': [
                {
                    'name': 'Total Wins',
                    'column': 'wins',
                    'calculation': 'sum',
                    'format': 'number'
                },
                {
                    'name': 'Average ERA',
                    'column': 'era',
                    'calculation': 'mean',
                    'format': 'decimal'
                }
            ],
            'charts': [
                {
                    'chart_type': 'line',
                    'config': {
                        'x_column': 'year',
                        'y_column': 'wins',
                        'title': 'Wins Trend'
                    }
                }
            ],
            'layout': 'kpi_with_charts'
        }
        
        result = self.dashboard_builder.create_kpi_dashboard(self.test_data, kpi_config)
        
        assert isinstance(result, str)
        assert 'Total Wins' in result
        assert 'Average ERA' in result
        # Check for KPI card styling
        assert 'background: white' in result
        assert 'border-radius: 8px' in result
    
    def test_create_kpi_dashboard_only(self):
        """KPIのみのダッシュボード作成のテスト"""
        kpi_config = {
            'kpis': [
                {
                    'name': 'Max WAR',
                    'column': 'war',
                    'calculation': 'max',
                    'format': 'decimal'
                }
            ],
            'charts': [],
            'layout': 'kpi_only'
        }
        
        result = self.dashboard_builder.create_kpi_dashboard(self.test_data, kpi_config)
        
        assert isinstance(result, str)
        assert 'Max WAR' in result
    
    def test_create_comparison_dashboard_side_by_side(self):
        """サイドバイサイド比較ダッシュボード作成のテスト"""
        comparison_config = {
            'comparison_type': 'side_by_side',
            'charts': [
                {
                    'chart_type': 'line',
                    'config': {
                        'x_column': 'year',
                        'y_column': 'wins',
                        'title': 'Wins Comparison'
                    }
                }
            ],
            'metrics': ['wins', 'losses']
        }
        
        result = self.dashboard_builder.create_comparison_dashboard(
            self.comparison_data, comparison_config
        )
        
        assert isinstance(result, str)
        assert 'Comparison Dashboard' in result
        assert 'Team A' in result or 'Team B' in result
    
    def test_create_comparison_dashboard_overlay(self):
        """オーバーレイ比較ダッシュボード作成のテスト"""
        comparison_config = {
            'comparison_type': 'overlay',
            'charts': [
                {
                    'chart_type': 'line',
                    'config': {
                        'x_column': 'year',
                        'y_column': 'wins',
                        'title': 'Wins Overlay'
                    }
                }
            ],
            'metrics': ['wins']
        }
        
        result = self.dashboard_builder.create_comparison_dashboard(
            self.comparison_data, comparison_config
        )
        
        assert isinstance(result, str)
        assert 'Overlay Comparison Dashboard' in result
    
    def test_create_comparison_dashboard_empty_data(self):
        """空のデータセットでの比較ダッシュボードエラーテスト"""
        comparison_config = {
            'comparison_type': 'side_by_side',
            'charts': [],
            'metrics': []
        }
        
        with pytest.raises(ValueError, match="比較用データセットが空です"):
            self.dashboard_builder.create_comparison_dashboard({}, comparison_config)
    
    def test_create_comparison_dashboard_invalid_type(self):
        """無効な比較タイプでのエラーテスト"""
        comparison_config = {
            'comparison_type': 'invalid_type',
            'charts': [],
            'metrics': []
        }
        
        with pytest.raises(ValueError, match="サポートされていない比較タイプ"):
            self.dashboard_builder.create_comparison_dashboard(
                self.comparison_data, comparison_config
            )
    
    def test_create_time_series_dashboard(self):
        """時系列ダッシュボード作成のテスト"""
        time_config = {
            'time_column': 'date',
            'metrics': ['wins', 'losses'],
            'aggregation': {
                'frequency': 'YE',
                'function': 'sum'
            },
            'range_selector': True
        }
        
        result = self.dashboard_builder.create_time_series_dashboard(
            self.test_data, time_config
        )
        
        assert isinstance(result, str)
        assert 'Time Series Dashboard' in result
        assert 'rangeselector' in result or 'rangeslider' in result
    
    def test_create_time_series_dashboard_invalid_column(self):
        """無効な時間軸カラムでのエラーテスト"""
        time_config = {
            'time_column': 'invalid_column',
            'metrics': ['wins']
        }
        
        with pytest.raises(ValueError, match="時間軸カラムが存在しません"):
            self.dashboard_builder.create_time_series_dashboard(
                self.test_data, time_config
            )
    
    def test_calculate_kpi_values(self):
        """KPI値計算のテスト"""
        kpis = [
            {
                'name': 'Total Wins',
                'column': 'wins',
                'calculation': 'sum',
                'format': 'number'
            },
            {
                'name': 'Win Rate',
                'column': 'wins',
                'calculation': 'mean',
                'format': 'percentage'
            },
            {
                'name': 'Max ERA',
                'column': 'era',
                'calculation': 'max',
                'format': 'decimal'
            }
        ]
        
        result = self.dashboard_builder._calculate_kpi_values(self.test_data, kpis)
        
        assert isinstance(result, dict)
        assert 'Total Wins' in result
        assert 'Win Rate' in result
        assert 'Max ERA' in result
        
        # Check calculated values
        assert result['Total Wins']['value'] == self.test_data['wins'].sum()
        assert result['Win Rate']['value'] == self.test_data['wins'].mean()
        assert result['Max ERA']['value'] == self.test_data['era'].max()
        
        # Check formatting
        assert '%' in result['Win Rate']['formatted']
        assert '.' in result['Max ERA']['formatted']
    
    def test_generate_kpi_cards_html(self):
        """KPIカードHTML生成のテスト"""
        kpi_values = {
            'Test KPI': {
                'value': 100,
                'formatted': '100',
                'format': 'number'
            }
        }
        
        result = self.dashboard_builder._generate_kpi_cards_html(kpi_values)
        
        assert isinstance(result, str)
        assert 'Test KPI' in result
        assert '100' in result
        assert 'background: white' in result
        assert 'border-radius: 8px' in result
    
    def test_prepare_time_series_data(self):
        """時系列データ準備のテスト"""
        aggregation = {
            'frequency': 'YE',
            'function': 'sum'
        }
        
        result = self.dashboard_builder._prepare_time_series_data(
            self.test_data, 'date', aggregation
        )
        
        assert isinstance(result, pd.DataFrame)
        assert 'date' in result.columns
        assert pd.api.types.is_datetime64_any_dtype(result['date'])
    
    def test_layout_templates(self):
        """レイアウトテンプレートのテスト"""
        templates = self.dashboard_builder.layout_templates
        
        assert 'grid_2x2' in templates
        assert 'vertical' in templates
        assert 'horizontal' in templates
        
        assert templates['grid_2x2']['rows'] == 2
        assert templates['grid_2x2']['cols'] == 2
        assert templates['vertical']['rows'] == 4
        assert templates['vertical']['cols'] == 1
    
    def test_default_dashboard_config(self):
        """デフォルトダッシュボード設定のテスト"""
        config = self.dashboard_builder.default_dashboard_config
        
        assert 'title' in config
        assert 'template' in config
        assert 'width' in config
        assert 'height' in config
        assert 'margin' in config
        assert 'font' in config
        
        assert config['width'] == 1200
        assert config['height'] == 800
        assert config['template'] == 'plotly_white'
    
    def test_generate_dashboard_filter_ui(self):
        """ダッシュボードフィルタUI生成のテスト"""
        filter_columns = ['team', 'year']
        
        result = self.dashboard_builder._generate_dashboard_filter_ui(
            self.test_data, filter_columns
        )
        
        assert isinstance(result, str)
        assert 'dashboard-filters' in result
        assert 'dashboard-filter-team' in result
        assert 'dashboard-filter-year' in result
        assert 'applyDashboardFilters()' in result
        assert 'resetDashboardFilters()' in result
    
    def test_generate_dashboard_filter_js(self):
        """ダッシュボードフィルタJavaScript生成のテスト"""
        filter_columns = ['team']
        
        result = self.dashboard_builder._generate_dashboard_filter_js(
            self.test_data, filter_columns
        )
        
        assert isinstance(result, str)
        assert 'dashboardData' in result
        assert 'applyDashboardFilters' in result
        assert 'resetDashboardFilters' in result
        assert 'dashboard-filter-' in result