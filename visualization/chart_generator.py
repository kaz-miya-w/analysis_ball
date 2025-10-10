"""
基本グラフ生成機能の実装

ChartGeneratorクラス: Plotlyを使用した基本的なグラフ生成機能を提供
- 棒グラフ、線グラフ、散布図の生成
- グラフ設定とスタイリング機能
- HTML形式での出力対応
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Union, Any
import json


class ChartGenerator:
    """基本グラフ生成クラス
    
    Plotlyを使用して棒グラフ、線グラフ、散布図などの基本的なグラフを生成する
    """
    
    def __init__(self):
        """ChartGeneratorの初期化"""
        self.default_config = {
            'displayModeBar': True,
            'displaylogo': False,
            'modeBarButtonsToRemove': ['pan2d', 'lasso2d', 'select2d']
        }
        
        self.default_layout = {
            'font': {'family': 'Arial, sans-serif', 'size': 12},
            'plot_bgcolor': 'white',
            'paper_bgcolor': 'white',
            'margin': {'l': 60, 'r': 30, 't': 60, 'b': 60}
        }
    
    def create_bar_chart(self, data: pd.DataFrame, config: Dict[str, Any]) -> str:
        """棒グラフを生成
        
        Args:
            data: グラフ用データ
            config: グラフ設定
                - x_column: X軸のカラム名
                - y_column: Y軸のカラム名
                - title: グラフタイトル
                - x_title: X軸タイトル
                - y_title: Y軸タイトル
                - color_column: 色分け用カラム名（オプション）
                - orientation: 'v'（縦）または 'h'（横）
        
        Returns:
            HTML形式のグラフ文字列
        """
        x_col = config.get('x_column')
        y_col = config.get('y_column')
        color_col = config.get('color_column')
        orientation = config.get('orientation', 'v')
        
        if x_col not in data.columns or y_col not in data.columns:
            raise ValueError(f"指定されたカラムがデータに存在しません: {x_col}, {y_col}")
        
        # 棒グラフの作成
        if color_col and color_col in data.columns:
            fig = px.bar(
                data, 
                x=x_col if orientation == 'v' else y_col,
                y=y_col if orientation == 'v' else x_col,
                color=color_col,
                orientation=orientation,
                title=config.get('title', ''),
                color_discrete_sequence=px.colors.qualitative.Set3
            )
        else:
            fig = go.Figure(data=[
                go.Bar(
                    x=data[x_col] if orientation == 'v' else data[y_col],
                    y=data[y_col] if orientation == 'v' else data[x_col],
                    orientation=orientation,
                    marker_color='#1f77b4'
                )
            ])
        
        # レイアウト設定
        layout_updates = self.default_layout.copy()
        layout_updates.update({
            'title': {
                'text': config.get('title', ''),
                'x': 0.5,
                'xanchor': 'center'
            },
            'xaxis': {'title': config.get('x_title', x_col)},
            'yaxis': {'title': config.get('y_title', y_col)}
        })
        
        fig.update_layout(**layout_updates)
        
        return fig.to_html(config=self.default_config, include_plotlyjs='cdn')
    
    def create_line_chart(self, data: pd.DataFrame, config: Dict[str, Any]) -> str:
        """線グラフを生成
        
        Args:
            data: グラフ用データ
            config: グラフ設定
                - x_column: X軸のカラム名
                - y_column: Y軸のカラム名またはカラム名のリスト
                - title: グラフタイトル
                - x_title: X軸タイトル
                - y_title: Y軸タイトル
                - group_column: グループ分け用カラム名（オプション）
                - line_mode: 'lines', 'markers', 'lines+markers'
        
        Returns:
            HTML形式のグラフ文字列
        """
        x_col = config.get('x_column')
        y_cols = config.get('y_column')
        group_col = config.get('group_column')
        line_mode = config.get('line_mode', 'lines+markers')
        
        if x_col not in data.columns:
            raise ValueError(f"X軸カラムがデータに存在しません: {x_col}")
        
        # Y軸カラムの処理
        if isinstance(y_cols, str):
            y_cols = [y_cols]
        
        for y_col in y_cols:
            if y_col not in data.columns:
                raise ValueError(f"Y軸カラムがデータに存在しません: {y_col}")
        
        fig = go.Figure()
        
        # グループ分けがある場合
        if group_col and group_col in data.columns:
            for group in data[group_col].unique():
                group_data = data[data[group_col] == group]
                for y_col in y_cols:
                    fig.add_trace(go.Scatter(
                        x=group_data[x_col],
                        y=group_data[y_col],
                        mode=line_mode,
                        name=f"{group} - {y_col}" if len(y_cols) > 1 else str(group),
                        line=dict(width=2)
                    ))
        else:
            # 複数のY軸カラムを表示
            colors = px.colors.qualitative.Set1
            for i, y_col in enumerate(y_cols):
                fig.add_trace(go.Scatter(
                    x=data[x_col],
                    y=data[y_col],
                    mode=line_mode,
                    name=y_col,
                    line=dict(color=colors[i % len(colors)], width=2)
                ))
        
        # レイアウト設定
        layout_updates = self.default_layout.copy()
        layout_updates.update({
            'title': {
                'text': config.get('title', ''),
                'x': 0.5,
                'xanchor': 'center'
            },
            'xaxis': {'title': config.get('x_title', x_col)},
            'yaxis': {'title': config.get('y_title', ', '.join(y_cols))},
            'hovermode': 'x unified'
        })
        
        fig.update_layout(**layout_updates)
        
        return fig.to_html(config=self.default_config, include_plotlyjs='cdn')
    
    def create_scatter_plot(self, data: pd.DataFrame, config: Dict[str, Any]) -> str:
        """散布図を生成
        
        Args:
            data: グラフ用データ
            config: グラフ設定
                - x_column: X軸のカラム名
                - y_column: Y軸のカラム名
                - title: グラフタイトル
                - x_title: X軸タイトル
                - y_title: Y軸タイトル
                - size_column: マーカーサイズ用カラム名（オプション）
                - color_column: 色分け用カラム名（オプション）
                - hover_columns: ホバー表示用カラム名のリスト（オプション）
        
        Returns:
            HTML形式のグラフ文字列
        """
        x_col = config.get('x_column')
        y_col = config.get('y_column')
        size_col = config.get('size_column')
        color_col = config.get('color_column')
        hover_cols = config.get('hover_columns', [])
        
        if x_col not in data.columns or y_col not in data.columns:
            raise ValueError(f"指定されたカラムがデータに存在しません: {x_col}, {y_col}")
        
        # 散布図の作成
        scatter_kwargs = {
            'data_frame': data,
            'x': x_col,
            'y': y_col,
            'title': config.get('title', '')
        }
        
        # サイズ設定
        if size_col and size_col in data.columns:
            scatter_kwargs['size'] = size_col
        
        # 色分け設定
        if color_col and color_col in data.columns:
            scatter_kwargs['color'] = color_col
            scatter_kwargs['color_continuous_scale'] = 'Viridis'
        
        # ホバー情報設定
        if hover_cols:
            valid_hover_cols = [col for col in hover_cols if col in data.columns]
            if valid_hover_cols:
                scatter_kwargs['hover_data'] = valid_hover_cols
        
        fig = px.scatter(**scatter_kwargs)
        
        # レイアウト設定
        layout_updates = self.default_layout.copy()
        layout_updates.update({
            'title': {
                'text': config.get('title', ''),
                'x': 0.5,
                'xanchor': 'center'
            },
            'xaxis': {'title': config.get('x_title', x_col)},
            'yaxis': {'title': config.get('y_title', y_col)}
        })
        
        fig.update_layout(**layout_updates)
        
        return fig.to_html(config=self.default_config, include_plotlyjs='cdn')
    
    def create_histogram(self, data: pd.DataFrame, config: Dict[str, Any]) -> str:
        """ヒストグラムを生成
        
        Args:
            data: グラフ用データ
            config: グラフ設定
                - column: 対象カラム名
                - title: グラフタイトル
                - x_title: X軸タイトル
                - y_title: Y軸タイトル
                - bins: ビン数（オプション）
                - color_column: 色分け用カラム名（オプション）
        
        Returns:
            HTML形式のグラフ文字列
        """
        col = config.get('column')
        color_col = config.get('color_column')
        bins = config.get('bins')
        
        if col not in data.columns:
            raise ValueError(f"指定されたカラムがデータに存在しません: {col}")
        
        # ヒストグラムの作成
        hist_kwargs = {
            'data_frame': data,
            'x': col,
            'title': config.get('title', ''),
            'nbins': bins
        }
        
        if color_col and color_col in data.columns:
            hist_kwargs['color'] = color_col
        
        fig = px.histogram(**hist_kwargs)
        
        # レイアウト設定
        layout_updates = self.default_layout.copy()
        layout_updates.update({
            'title': {
                'text': config.get('title', ''),
                'x': 0.5,
                'xanchor': 'center'
            },
            'xaxis': {'title': config.get('x_title', col)},
            'yaxis': {'title': config.get('y_title', '頻度')}
        })
        
        fig.update_layout(**layout_updates)
        
        return fig.to_html(config=self.default_config, include_plotlyjs='cdn')
    
    def apply_custom_styling(self, fig: go.Figure, style_config: Dict[str, Any]) -> go.Figure:
        """カスタムスタイリングを適用
        
        Args:
            fig: Plotlyフィギュアオブジェクト
            style_config: スタイル設定
                - color_scheme: カラースキーム名
                - font_size: フォントサイズ
                - background_color: 背景色
                - grid_color: グリッド色
        
        Returns:
            スタイリング適用後のフィギュア
        """
        # カラースキーム適用
        color_scheme = style_config.get('color_scheme')
        if color_scheme:
            if hasattr(px.colors.qualitative, color_scheme):
                colors = getattr(px.colors.qualitative, color_scheme)
                fig.update_traces(marker_color=colors[0] if colors else None)
        
        # フォントサイズ
        font_size = style_config.get('font_size')
        if font_size:
            fig.update_layout(font_size=font_size)
        
        # 背景色
        bg_color = style_config.get('background_color')
        if bg_color:
            fig.update_layout(
                plot_bgcolor=bg_color,
                paper_bgcolor=bg_color
            )
        
        # グリッド色
        grid_color = style_config.get('grid_color')
        if grid_color:
            fig.update_xaxes(gridcolor=grid_color)
            fig.update_yaxes(gridcolor=grid_color)
        
        return fig
    
    def get_chart_json(self, data: pd.DataFrame, chart_type: str, config: Dict[str, Any]) -> str:
        """グラフをJSON形式で取得
        
        Args:
            data: グラフ用データ
            chart_type: グラフタイプ ('bar', 'line', 'scatter', 'histogram')
            config: グラフ設定
        
        Returns:
            JSON形式のグラフデータ
        """
        chart_methods = {
            'bar': self.create_bar_chart,
            'line': self.create_line_chart,
            'scatter': self.create_scatter_plot,
            'histogram': self.create_histogram
        }
        
        if chart_type not in chart_methods:
            raise ValueError(f"サポートされていないグラフタイプ: {chart_type}")
        
        # HTMLを生成してからJSONを抽出（簡易実装）
        html_chart = chart_methods[chart_type](data, config)
        
        # 実際の実装では、Plotlyのto_json()メソッドを使用
        # ここでは簡易的にHTMLを返す
        return json.dumps({
            'html': html_chart,
            'type': chart_type,
            'config': config
        }, ensure_ascii=False)