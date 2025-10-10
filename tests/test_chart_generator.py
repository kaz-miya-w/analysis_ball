"""
ChartGeneratorクラスのテスト
"""

import pytest
import pandas as pd
import numpy as np
from visualization.chart_generator import ChartGenerator


class TestChartGenerator:
    """ChartGeneratorクラスのテストケース"""
    
    def setup_method(self):
        """テスト用データの準備"""
        self.chart_generator = ChartGenerator()
        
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
    
    def test_create_bar_chart_basic(self):
        """基本的な棒グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'title': '年別勝利数',
            'x_title': '年度',
            'y_title': '勝利数'
        }
        
        result = self.chart_generator.create_bar_chart(self.test_data, config)
        
        assert isinstance(result, str)
        assert 'plotly' in result.lower()
        # Check for Unicode encoded Japanese text or raw text
        assert ('年別勝利数' in result or '\\u5e74\\u5225\\u52dd\\u5229\\u6570' in result)
        # Check that the chart contains bar type
        assert '"type":"bar"' in result
    
    def test_create_bar_chart_with_color(self):
        """色分け付き棒グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'color_column': 'team',
            'title': 'チーム別年別勝利数'
        }
        
        result = self.chart_generator.create_bar_chart(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('チーム別年別勝利数' in result or '\\u30c1\\u30fc\\u30e0\\u5225\\u5e74\\u5225\\u52dd\\u5229\\u6570' in result)
    
    def test_create_line_chart_single_line(self):
        """単一線グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'era',
            'title': 'ERA推移',
            'x_title': '年度',
            'y_title': 'ERA'
        }
        
        result = self.chart_generator.create_line_chart(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('ERA推移' in result or 'ERA\\u63a8\\u79fb' in result)
        assert 'era' in result
    
    def test_create_line_chart_multiple_lines(self):
        """複数線グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': ['wins', 'losses'],
            'title': '勝敗推移',
            'line_mode': 'lines+markers'
        }
        
        result = self.chart_generator.create_line_chart(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('勝敗推移' in result or '\\u52dd\\u6557\\u63a8\\u79fb' in result)
    
    def test_create_line_chart_with_groups(self):
        """グループ分け線グラフ生成のテスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'group_column': 'team',
            'title': 'チーム別勝利数推移'
        }
        
        result = self.chart_generator.create_line_chart(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('チーム別勝利数推移' in result or '\\u30c1\\u30fc\\u30e0\\u5225\\u52dd\\u5229\\u6570\\u63a8\\u79fb' in result)
    
    def test_create_scatter_plot_basic(self):
        """基本的な散布図生成のテスト"""
        config = {
            'x_column': 'wins',
            'y_column': 'era',
            'title': '勝利数とERAの関係',
            'x_title': '勝利数',
            'y_title': 'ERA'
        }
        
        result = self.chart_generator.create_scatter_plot(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('勝利数とERAの関係' in result or '\\u52dd\\u5229\\u6570\\u3068ERA\\u306e\\u95a2\\u4fc2' in result)
    
    def test_create_scatter_plot_with_size_and_color(self):
        """サイズ・色分け付き散布図生成のテスト"""
        config = {
            'x_column': 'wins',
            'y_column': 'era',
            'size_column': 'war',
            'color_column': 'losses',
            'title': '詳細散布図',
            'hover_columns': ['team', 'year']
        }
        
        result = self.chart_generator.create_scatter_plot(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('詳細散布図' in result or '\\u8a73\\u7d30\\u6563\\u5e03\\u56f3' in result)
    
    def test_create_histogram(self):
        """ヒストグラム生成のテスト"""
        config = {
            'column': 'wins',
            'title': '勝利数分布',
            'bins': 5
        }
        
        result = self.chart_generator.create_histogram(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('勝利数分布' in result or '\\u52dd\\u5229\\u6570\\u5206\\u5e03' in result)
    
    def test_create_histogram_with_color(self):
        """色分け付きヒストグラム生成のテスト"""
        config = {
            'column': 'wins',
            'color_column': 'team',
            'title': 'チーム別勝利数分布'
        }
        
        result = self.chart_generator.create_histogram(self.test_data, config)
        
        assert isinstance(result, str)
        assert ('チーム別勝利数分布' in result or '\\u30c1\\u30fc\\u30e0\\u5225\\u52dd\\u5229\\u6570\\u5206\\u5e03' in result)
    
    def test_invalid_column_error(self):
        """存在しないカラム指定時のエラーテスト"""
        config = {
            'x_column': 'invalid_column',
            'y_column': 'wins',
            'title': 'エラーテスト'
        }
        
        with pytest.raises(ValueError, match="指定されたカラムがデータに存在しません"):
            self.chart_generator.create_bar_chart(self.test_data, config)
    
    def test_get_chart_json(self):
        """JSON形式でのグラフ取得テスト"""
        config = {
            'x_column': 'year',
            'y_column': 'wins',
            'title': 'JSONテスト'
        }
        
        result = self.chart_generator.get_chart_json(self.test_data, 'bar', config)
        
        assert isinstance(result, str)
        # JSONとして解析可能かチェック
        import json
        parsed = json.loads(result)
        assert 'html' in parsed
        assert 'type' in parsed
        assert parsed['type'] == 'bar'
    
    def test_unsupported_chart_type_error(self):
        """サポートされていないグラフタイプのエラーテスト"""
        config = {'x_column': 'year', 'y_column': 'wins'}
        
        with pytest.raises(ValueError, match="サポートされていないグラフタイプ"):
            self.chart_generator.get_chart_json(self.test_data, 'invalid_type', config)
    
    def test_default_config_and_layout(self):
        """デフォルト設定の確認テスト"""
        assert 'displayModeBar' in self.chart_generator.default_config
        assert 'font' in self.chart_generator.default_layout
        assert self.chart_generator.default_layout['plot_bgcolor'] == 'white'