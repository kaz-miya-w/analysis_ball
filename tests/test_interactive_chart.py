"""
InteractiveChartクラスのテスト
"""

import pytest
import pandas as pd
import numpy as np
from visualization.interactive_chart import InteractiveChart


class TestInteractiveChart:
    """InteractiveChartクラスのテストケース"""
    
    def setup_method(self):
        """テスト用データの準備"""
        self.interactive_chart = InteractiveChart()
        
        # テスト用データフレーム
        np.random.seed(42)
        self.test_data = pd.DataFrame({
            'year': [2020, 2021, 2022, 2023, 2024],
            'wins': [15, 18, 12, 20, 16],
            'losses': [10, 8, 15, 5, 12],
            'era': [3.45, 2.98, 4.12, 2.75, 3.22],
            'team': ['A', 'A', 'B', 'B', 'A'],
            'war': [2.1, 3.5, 1.8, 4.2, 2.9]
        })
    
    def test_create_zoomable_chart_bar(self):
        """ズーム機能付き棒グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'title': 'ズーム可能な棒グラフ'
        }
        
        result = self.interactive_chart.create_zoomable_chart(
            self.test_data, 'bar', config
        )
        
        assert isinstance(result, str)
        assert 'plotly' in result.lower()
        assert 'scrollZoom' in result or 'responsive' in result
    
    def test_create_zoomable_chart_line(self):
        """ズーム機能付き線グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'era',
            'title': 'ズーム可能な線グラフ'
        }
        
        result = self.interactive_chart.create_zoomable_chart(
            self.test_data, 'line', config
        )
        
        assert isinstance(result, str)
        assert 'plotly' in result.lower()
    
    def test_create_zoomable_chart_scatter(self):
        """ズーム機能付き散布図生成のテスト"""
        config = {
            'x_column': 'wins',
            'y_column': 'era',
            'title': 'ズーム可能な散布図'
        }
        
        result = self.interactive_chart.create_zoomable_chart(
            self.test_data, 'scatter', config
        )
        
        assert isinstance(result, str)
        assert 'plotly' in result.lower()
    
    def test_create_zoomable_chart_invalid_type(self):
        """無効なグラフタイプのエラーテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins'
        }
        
        with pytest.raises(ValueError, match="サポートされていないグラフタイプ"):
            self.interactive_chart.create_zoomable_chart(
                self.test_data, 'invalid', config
            )
    
    def test_create_filterable_chart(self):
        """フィルタ機能付きグラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'title': 'フィルタ可能なグラフ'
        }
        filter_columns = ['team', 'year']
        
        result = self.interactive_chart.create_filterable_chart(
            self.test_data, 'bar', config, filter_columns
        )
        
        assert isinstance(result, str)
        assert 'filter-controls' in result
        assert 'applyFilters' in result
        assert 'resetFilters' in result
        # Check for filter UI elements
        assert 'filter-team' in result
        assert 'filter-year' in result
    
    def test_create_drill_down_chart(self):
        """ドリルダウン機能付きグラフ生成のテスト"""
        config = {
            'x_column': 'team',
            'y_column': 'wins',
            'title': 'ドリルダウン可能なグラフ'
        }
        drill_down_config = {
            'drill_column': 'team',
            'detail_columns': ['wins', 'losses'],
            'aggregation_func': 'sum'
        }
        
        result = self.interactive_chart.create_drill_down_chart(
            self.test_data, 'bar', config, drill_down_config
        )
        
        assert isinstance(result, str)
        assert 'drillDownData' in result
        assert 'plotly_click' in result
        assert 'showDrillDownData' in result
    
    def test_create_drill_down_chart_invalid_column(self):
        """無効なドリルダウンカラムのエラーテスト"""
        config = {
            'x_column': 'team',
            'y_column': 'wins'
        }
        drill_down_config = {
            'drill_column': 'invalid_column',
            'detail_columns': ['wins'],
            'aggregation_func': 'sum'
        }
        
        with pytest.raises(ValueError, match="ドリルダウンカラムがデータに存在しません"):
            self.interactive_chart.create_drill_down_chart(
                self.test_data, 'bar', config, drill_down_config
            )
    
    def test_create_real_time_chart(self):
        """リアルタイム更新グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'title': 'リアルタイム更新グラフ'
        }
        update_config = {
            'update_interval': 3000,
            'data_source_func': 'get_latest_data',
            'max_points': 50
        }
        
        result = self.interactive_chart.create_real_time_chart(
            self.test_data, 'line', config, update_config
        )
        
        assert isinstance(result, str)
        assert 'updateInterval' in result
        assert 'startRealTimeUpdates' in result
        assert 'stopRealTimeUpdates' in result
        assert '3000' in result  # Check update interval
    
    def test_create_multi_view_chart(self):
        """複数ビューグラフ生成のテスト"""
        chart_configs = [
            {
                'chart_type': 'line',
                'config': {
                    'x_column': 'year',
                    'y_column': 'wins',
                    'title': 'Wins Trend'
                },
                'position': {'row': 1, 'col': 1}
            },
            {
                'chart_type': 'bar',
                'config': {
                    'x_column': 'team',
                    'y_column': 'era',
                    'title': 'ERA by Team'
                },
                'position': {'row': 1, 'col': 2}
            }
        ]
        
        result = self.interactive_chart.create_multi_view_chart(
            self.test_data, chart_configs
        )
        
        assert isinstance(result, str)
        assert 'plotly' in result.lower()
        assert 'Wins Trend' in result or 'ERA by Team' in result
    
    def test_create_multi_view_chart_empty_config(self):
        """空の設定での複数ビューグラフエラーテスト"""
        with pytest.raises(ValueError, match="グラフ設定が空です"):
            self.interactive_chart.create_multi_view_chart(self.test_data, [])
    
    def test_generate_filter_ui(self):
        """フィルタUI生成のテスト"""
        filter_columns = ['team', 'year']
        
        result = self.interactive_chart._generate_filter_ui(
            self.test_data, filter_columns
        )
        
        assert isinstance(result, str)
        assert 'filter-controls' in result
        assert 'filter-team' in result
        assert 'filter-year' in result
        assert 'applyFilters()' in result
        assert 'resetFilters()' in result
    
    def test_prepare_drill_down_data_sum(self):
        """ドリルダウンデータ準備（合計）のテスト"""
        result = self.interactive_chart._prepare_drill_down_data(
            self.test_data, 'team', ['wins', 'losses'], 'sum'
        )
        
        assert isinstance(result, dict)
        assert 'A' in result
        assert 'B' in result
        assert isinstance(result['A'], pd.DataFrame)
        assert isinstance(result['B'], pd.DataFrame)
    
    def test_prepare_drill_down_data_mean(self):
        """ドリルダウンデータ準備（平均）のテスト"""
        result = self.interactive_chart._prepare_drill_down_data(
            self.test_data, 'team', ['wins', 'losses'], 'mean'
        )
        
        assert isinstance(result, dict)
        assert 'A' in result
        assert 'B' in result
    
    def test_prepare_drill_down_data_count(self):
        """ドリルダウンデータ準備（カウント）のテスト"""
        result = self.interactive_chart._prepare_drill_down_data(
            self.test_data, 'team', ['wins', 'losses'], 'count'
        )
        
        assert isinstance(result, dict)
        assert 'A' in result
        assert 'B' in result
    
    def test_create_traces_for_subplot_line(self):
        """サブプロット用線グラフトレース作成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins'
        }
        
        traces = self.interactive_chart._create_traces_for_subplot(
            self.test_data, 'line', config
        )
        
        assert isinstance(traces, list)
        assert len(traces) > 0
        assert hasattr(traces[0], 'x')
        assert hasattr(traces[0], 'y')
    
    def test_create_traces_for_subplot_multiple_y(self):
        """サブプロット用複数Y軸線グラフトレース作成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': ['wins', 'losses']
        }
        
        traces = self.interactive_chart._create_traces_for_subplot(
            self.test_data, 'line', config
        )
        
        assert isinstance(traces, list)
        assert len(traces) == 2  # wins and losses
    
    def test_create_traces_for_subplot_bar(self):
        """サブプロット用棒グラフトレース作成のテスト"""
        config = {
            'x_column': 'team',
            'y_column': 'wins'
        }
        
        traces = self.interactive_chart._create_traces_for_subplot(
            self.test_data, 'bar', config
        )
        
        assert isinstance(traces, list)
        assert len(traces) > 0
    
    def test_create_traces_for_subplot_scatter(self):
        """サブプロット用散布図トレース作成のテスト"""
        config = {
            'x_column': 'wins',
            'y_column': 'era'
        }
        
        traces = self.interactive_chart._create_traces_for_subplot(
            self.test_data, 'scatter', config
        )
        
        assert isinstance(traces, list)
        assert len(traces) > 0
    
    def test_create_traces_for_subplot_missing_columns(self):
        """カラム不足時のサブプロットトレース作成テスト"""
        config = {
            'x_column': None,
            'y_column': 'wins'
        }
        
        traces = self.interactive_chart._create_traces_for_subplot(
            self.test_data, 'line', config
        )
        
        assert isinstance(traces, list)
        assert len(traces) == 0  # Should return empty list
    
    def test_interactive_config_initialization(self):
        """インタラクティブ設定の初期化テスト"""
        config = self.interactive_chart.interactive_config
        
        assert 'displayModeBar' in config
        assert 'scrollZoom' in config
        assert 'responsive' in config
        assert config['displayModeBar'] is True
        assert config['scrollZoom'] is True
        assert config['responsive'] is True