"""
ダッシュボード機能の実装

DashboardBuilderクラス: 複数グラフの統合表示機能を提供
- 複数グラフの統合表示機能
- レイアウト管理
- ダッシュボード設定とカスタマイズ
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Union, Any, Tuple
import json
from .chart_generator import ChartGenerator
from .interactive_chart import InteractiveChart


class DashboardBuilder:
    """ダッシュボード構築クラス
    
    複数のグラフを統合してダッシュボードを作成する機能を提供
    """
    
    def __init__(self):
        """DashboardBuilderの初期化"""
        self.chart_generator = ChartGenerator()
        self.interactive_chart = InteractiveChart()
        
        self.default_dashboard_config = {
            'title': 'Baseball Analytics Dashboard',
            'template': 'plotly_white',
            'width': 1200,
            'height': 800,
            'margin': {'l': 50, 'r': 50, 't': 80, 'b': 50},
            'showlegend': True,
            'font': {'family': 'Arial, sans-serif', 'size': 12}
        }
        
        self.layout_templates = {
            'grid_2x2': {'rows': 2, 'cols': 2},
            'grid_3x2': {'rows': 3, 'cols': 2},
            'grid_2x3': {'rows': 2, 'cols': 3},
            'vertical': {'rows': 4, 'cols': 1},
            'horizontal': {'rows': 1, 'cols': 4}
        }
    
    def create_dashboard(self, data: pd.DataFrame, 
                        dashboard_config: Dict[str, Any]) -> str:
        """ダッシュボードを作成
        
        Args:
            data: ダッシュボード用データ
            dashboard_config: ダッシュボード設定
                - title: ダッシュボードタイトル
                - layout: レイアウトタイプ ('grid_2x2', 'vertical', etc.)
                - charts: グラフ設定のリスト
                - filters: 共通フィルタ設定
                - theme: テーマ設定
        
        Returns:
            HTML形式のダッシュボード
        """
        title = dashboard_config.get('title', 'Dashboard')
        layout_type = dashboard_config.get('layout', 'grid_2x2')
        charts = dashboard_config.get('charts', [])
        filters = dashboard_config.get('filters', {})
        template = dashboard_config.get('template', 'plotly_white')
        
        if not charts:
            raise ValueError("グラフ設定が空です")
        
        # レイアウト設定を取得
        layout_config = self.layout_templates.get(layout_type, self.layout_templates['grid_2x2'])
        
        # サブプロットを作成
        fig = self._create_subplot_figure(charts, layout_config, title)
        
        # 各グラフを追加
        self._add_charts_to_figure(fig, data, charts, layout_config)
        
        # ダッシュボードスタイルを適用
        self._apply_dashboard_styling(fig, dashboard_config)
        
        # HTMLを生成
        dashboard_html = fig.to_html(
            config=self.interactive_chart.interactive_config,
            include_plotlyjs='cdn'
        )
        
        # フィルタ機能を追加
        if filters:
            dashboard_html = self._add_dashboard_filters(dashboard_html, data, filters)
        
        return dashboard_html
    
    def create_kpi_dashboard(self, data: pd.DataFrame, 
                            kpi_config: Dict[str, Any]) -> str:
        """KPIダッシュボードを作成
        
        Args:
            data: KPI用データ
            kpi_config: KPI設定
                - kpis: KPI指標のリスト
                - charts: 補助グラフ設定
                - layout: レイアウト設定
        
        Returns:
            HTML形式のKPIダッシュボード
        """
        kpis = kpi_config.get('kpis', [])
        charts = kpi_config.get('charts', [])
        layout = kpi_config.get('layout', 'kpi_with_charts')
        
        # KPI値を計算
        kpi_values = self._calculate_kpi_values(data, kpis)
        
        # KPIカードとグラフを組み合わせたレイアウトを作成
        if layout == 'kpi_with_charts':
            dashboard_html = self._create_kpi_with_charts_layout(
                data, kpi_values, charts
            )
        else:
            dashboard_html = self._create_kpi_only_layout(kpi_values)
        
        return dashboard_html
    
    def create_comparison_dashboard(self, data_sets: Dict[str, pd.DataFrame],
                                  comparison_config: Dict[str, Any]) -> str:
        """比較ダッシュボードを作成
        
        Args:
            data_sets: 比較用データセット（名前: データフレーム）
            comparison_config: 比較設定
                - comparison_type: 比較タイプ ('side_by_side', 'overlay')
                - charts: グラフ設定
                - metrics: 比較指標
        
        Returns:
            HTML形式の比較ダッシュボード
        """
        comparison_type = comparison_config.get('comparison_type', 'side_by_side')
        charts = comparison_config.get('charts', [])
        metrics = comparison_config.get('metrics', [])
        
        if not data_sets:
            raise ValueError("比較用データセットが空です")
        
        if comparison_type == 'side_by_side':
            dashboard_html = self._create_side_by_side_comparison(
                data_sets, charts, metrics
            )
        elif comparison_type == 'overlay':
            dashboard_html = self._create_overlay_comparison(
                data_sets, charts, metrics
            )
        else:
            raise ValueError(f"サポートされていない比較タイプ: {comparison_type}")
        
        return dashboard_html
    
    def create_time_series_dashboard(self, data: pd.DataFrame,
                                   time_config: Dict[str, Any]) -> str:
        """時系列ダッシュボードを作成
        
        Args:
            data: 時系列データ
            time_config: 時系列設定
                - time_column: 時間軸カラム
                - metrics: 表示指標
                - aggregation: 集約設定
                - range_selector: 期間選択設定
        
        Returns:
            HTML形式の時系列ダッシュボード
        """
        time_column = time_config.get('time_column')
        metrics = time_config.get('metrics', [])
        aggregation = time_config.get('aggregation', {})
        range_selector = time_config.get('range_selector', True)
        
        if not time_column or time_column not in data.columns:
            raise ValueError(f"時間軸カラムが存在しません: {time_column}")
        
        # 時系列データを準備
        time_data = self._prepare_time_series_data(data, time_column, aggregation)
        
        # 時系列グラフを作成
        fig = self._create_time_series_figure(time_data, metrics, time_column)
        
        # 期間選択機能を追加
        if range_selector:
            self._add_range_selector(fig)
        
        return fig.to_html(
            config=self.interactive_chart.interactive_config,
            include_plotlyjs='cdn'
        )
    
    def _create_subplot_figure(self, charts: List[Dict[str, Any]], 
                              layout_config: Dict[str, int], title: str) -> go.Figure:
        """サブプロット図を作成"""
        rows = layout_config['rows']
        cols = layout_config['cols']
        
        # サブプロットタイトルを生成
        subplot_titles = []
        for i, chart in enumerate(charts[:rows * cols]):
            chart_title = chart.get('config', {}).get('title', f'Chart {i+1}')
            subplot_titles.append(chart_title)
        
        # 不足分を空文字で埋める
        while len(subplot_titles) < rows * cols:
            subplot_titles.append('')
        
        fig = make_subplots(
            rows=rows, cols=cols,
            subplot_titles=subplot_titles,
            specs=[[{"secondary_y": False} for _ in range(cols)] for _ in range(rows)],
            vertical_spacing=0.08,
            horizontal_spacing=0.08
        )
        
        return fig
    
    def _add_charts_to_figure(self, fig: go.Figure, data: pd.DataFrame,
                             charts: List[Dict[str, Any]], 
                             layout_config: Dict[str, int]) -> None:
        """図にグラフを追加"""
        rows = layout_config['rows']
        cols = layout_config['cols']
        
        for i, chart_config in enumerate(charts[:rows * cols]):
            row = (i // cols) + 1
            col = (i % cols) + 1
            
            chart_type = chart_config.get('chart_type', 'line')
            config = chart_config.get('config', {})
            
            # グラフトレースを作成
            traces = self.interactive_chart._create_traces_for_subplot(
                data, chart_type, config
            )
            
            # トレースを追加
            for trace in traces:
                fig.add_trace(trace, row=row, col=col)
    
    def _apply_dashboard_styling(self, fig: go.Figure, 
                               dashboard_config: Dict[str, Any]) -> None:
        """ダッシュボードスタイリングを適用"""
        config = self.default_dashboard_config.copy()
        config.update(dashboard_config)
        
        fig.update_layout(
            title={
                'text': config.get('title', 'Dashboard'),
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20}
            },
            width=config.get('width', 1200),
            height=config.get('height', 800),
            margin=config.get('margin', {'l': 50, 'r': 50, 't': 80, 'b': 50}),
            showlegend=config.get('showlegend', True),
            font=config.get('font', {'family': 'Arial, sans-serif', 'size': 12}),
            template=config.get('template', 'plotly_white')
        )
    
    def _add_dashboard_filters(self, dashboard_html: str, data: pd.DataFrame,
                              filters: Dict[str, Any]) -> str:
        """ダッシュボードにフィルタ機能を追加"""
        filter_columns = filters.get('columns', [])
        filter_position = filters.get('position', 'top')
        
        if not filter_columns:
            return dashboard_html
        
        # フィルタUIを生成
        filter_ui = self._generate_dashboard_filter_ui(data, filter_columns)
        
        # フィルタJavaScriptを生成
        filter_js = self._generate_dashboard_filter_js(data, filter_columns)
        
        # HTMLに統合
        if filter_position == 'top':
            enhanced_html = dashboard_html.replace(
                '<body>',
                f'<body>{filter_ui}'
            )
        else:
            enhanced_html = dashboard_html.replace(
                '</body>',
                f'{filter_ui}</body>'
            )
        
        enhanced_html = enhanced_html.replace('</body>', f'{filter_js}</body>')
        
        return enhanced_html
    
    def _calculate_kpi_values(self, data: pd.DataFrame, 
                             kpis: List[Dict[str, Any]]) -> Dict[str, Any]:
        """KPI値を計算"""
        kpi_values = {}
        
        for kpi in kpis:
            name = kpi.get('name', 'KPI')
            column = kpi.get('column')
            calculation = kpi.get('calculation', 'sum')
            format_type = kpi.get('format', 'number')
            
            if column and column in data.columns:
                if calculation == 'sum':
                    value = data[column].sum()
                elif calculation == 'mean':
                    value = data[column].mean()
                elif calculation == 'count':
                    value = data[column].count()
                elif calculation == 'max':
                    value = data[column].max()
                elif calculation == 'min':
                    value = data[column].min()
                else:
                    value = data[column].sum()
                
                # フォーマット適用
                if format_type == 'percentage':
                    formatted_value = f"{value:.1%}"
                elif format_type == 'currency':
                    formatted_value = f"¥{value:,.0f}"
                elif format_type == 'decimal':
                    formatted_value = f"{value:.2f}"
                else:
                    formatted_value = f"{value:,.0f}"
                
                kpi_values[name] = {
                    'value': value,
                    'formatted': formatted_value,
                    'format': format_type
                }
        
        return kpi_values
    
    def _create_kpi_with_charts_layout(self, data: pd.DataFrame,
                                      kpi_values: Dict[str, Any],
                                      charts: List[Dict[str, Any]]) -> str:
        """KPIカード付きチャートレイアウトを作成"""
        # KPIカードHTML
        kpi_html = self._generate_kpi_cards_html(kpi_values)
        
        # チャート部分を作成
        if charts:
            dashboard_config = {
                'title': 'KPI Dashboard',
                'layout': 'grid_2x2',
                'charts': charts
            }
            charts_html = self.create_dashboard(data, dashboard_config)
            
            # KPIカードとチャートを結合
            combined_html = f"""
            <html>
            <head><meta charset="utf-8" /></head>
            <body>
                {kpi_html}
                {charts_html.split('<body>')[1].split('</body>')[0]}
            </body>
            </html>
            """
        else:
            combined_html = f"""
            <html>
            <head><meta charset="utf-8" /></head>
            <body>
                {kpi_html}
            </body>
            </html>
            """
        
        return combined_html
    
    def _create_kpi_only_layout(self, kpi_values: Dict[str, Any]) -> str:
        """KPIのみのレイアウトを作成"""
        kpi_html = self._generate_kpi_cards_html(kpi_values)
        
        return f"""
        <html>
        <head><meta charset="utf-8" /></head>
        <body>
            {kpi_html}
        </body>
        </html>
        """
    
    def _generate_kpi_cards_html(self, kpi_values: Dict[str, Any]) -> str:
        """KPIカードHTMLを生成"""
        cards_html = '<div style="display: flex; flex-wrap: wrap; margin-bottom: 20px;">'
        
        for name, kpi_data in kpi_values.items():
            formatted_value = kpi_data['formatted']
            cards_html += f"""
            <div style="
                background: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 20px;
                margin: 10px;
                min-width: 200px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            ">
                <h3 style="margin: 0 0 10px 0; color: #333;">{name}</h3>
                <div style="font-size: 24px; font-weight: bold; color: #007bff;">
                    {formatted_value}
                </div>
            </div>
            """
        
        cards_html += '</div>'
        return cards_html
    
    def _create_side_by_side_comparison(self, data_sets: Dict[str, pd.DataFrame],
                                       charts: List[Dict[str, Any]],
                                       metrics: List[str]) -> str:
        """サイドバイサイド比較を作成"""
        # 比較用のサブプロットを作成
        dataset_names = list(data_sets.keys())
        cols = len(dataset_names)
        rows = len(charts)
        
        fig = make_subplots(
            rows=rows, cols=cols,
            subplot_titles=[f"{chart.get('config', {}).get('title', 'Chart')} - {name}" 
                          for chart in charts for name in dataset_names],
            vertical_spacing=0.1,
            horizontal_spacing=0.1
        )
        
        # 各データセットとチャートの組み合わせでグラフを追加
        for row, chart_config in enumerate(charts, 1):
            for col, (name, data) in enumerate(data_sets.items(), 1):
                chart_type = chart_config.get('chart_type', 'line')
                config = chart_config.get('config', {})
                
                traces = self.interactive_chart._create_traces_for_subplot(
                    data, chart_type, config
                )
                
                for trace in traces:
                    trace.name = f"{trace.name} ({name})"
                    fig.add_trace(trace, row=row, col=col)
        
        fig.update_layout(
            title="Comparison Dashboard",
            height=400 * rows,
            showlegend=True
        )
        
        return fig.to_html(
            config=self.interactive_chart.interactive_config,
            include_plotlyjs='cdn'
        )
    
    def _create_overlay_comparison(self, data_sets: Dict[str, pd.DataFrame],
                                  charts: List[Dict[str, Any]],
                                  metrics: List[str]) -> str:
        """オーバーレイ比較を作成"""
        rows = len(charts)
        cols = 1
        
        fig = make_subplots(
            rows=rows, cols=cols,
            subplot_titles=[chart.get('config', {}).get('title', 'Chart') 
                          for chart in charts],
            vertical_spacing=0.1
        )
        
        # 各チャートに全データセットを重ねて表示
        for row, chart_config in enumerate(charts, 1):
            chart_type = chart_config.get('chart_type', 'line')
            config = chart_config.get('config', {})
            
            for name, data in data_sets.items():
                traces = self.interactive_chart._create_traces_for_subplot(
                    data, chart_type, config
                )
                
                for trace in traces:
                    trace.name = f"{trace.name} ({name})"
                    fig.add_trace(trace, row=row, col=1)
        
        fig.update_layout(
            title="Overlay Comparison Dashboard",
            height=400 * rows,
            showlegend=True
        )
        
        return fig.to_html(
            config=self.interactive_chart.interactive_config,
            include_plotlyjs='cdn'
        )
    
    def _prepare_time_series_data(self, data: pd.DataFrame, time_column: str,
                                 aggregation: Dict[str, Any]) -> pd.DataFrame:
        """時系列データを準備"""
        # 時間カラムをdatetimeに変換
        data_copy = data.copy()
        data_copy[time_column] = pd.to_datetime(data_copy[time_column])
        
        # 集約設定がある場合は適用
        if aggregation:
            freq = aggregation.get('frequency', 'D')  # Daily
            agg_func = aggregation.get('function', 'sum')
            
            data_copy = data_copy.set_index(time_column).resample(freq).agg(agg_func).reset_index()
        
        return data_copy.sort_values(time_column)
    
    def _create_time_series_figure(self, data: pd.DataFrame, metrics: List[str],
                                  time_column: str) -> go.Figure:
        """時系列図を作成"""
        fig = go.Figure()
        
        for metric in metrics:
            if metric in data.columns:
                fig.add_trace(go.Scatter(
                    x=data[time_column],
                    y=data[metric],
                    mode='lines+markers',
                    name=metric,
                    line=dict(width=2)
                ))
        
        layout_config = self.default_dashboard_config.copy()
        layout_config.update({
            'title': "Time Series Dashboard",
            'xaxis_title': time_column,
            'yaxis_title': "Value",
            'hovermode': 'x unified'
        })
        
        fig.update_layout(**layout_config)
        
        return fig
    
    def _add_range_selector(self, fig: go.Figure) -> None:
        """期間選択機能を追加"""
        fig.update_layout(
            xaxis=dict(
                rangeselector=dict(
                    buttons=list([
                        dict(count=7, label="7d", step="day", stepmode="backward"),
                        dict(count=30, label="30d", step="day", stepmode="backward"),
                        dict(count=90, label="3m", step="day", stepmode="backward"),
                        dict(count=365, label="1y", step="day", stepmode="backward"),
                        dict(step="all")
                    ])
                ),
                rangeslider=dict(visible=True),
                type="date"
            )
        )
    
    def _generate_dashboard_filter_ui(self, data: pd.DataFrame, 
                                     filter_columns: List[str]) -> str:
        """ダッシュボード用フィルタUIを生成"""
        filter_html = """
        <div id="dashboard-filters" style="
            background: #f8f9fa;
            padding: 15px;
            margin-bottom: 20px;
            border-radius: 5px;
            border: 1px solid #dee2e6;
        ">
            <h4 style="margin-top: 0;">Dashboard Filters</h4>
            <div style="display: flex; flex-wrap: wrap; gap: 15px;">
        """
        
        for column in filter_columns:
            if column in data.columns:
                unique_values = data[column].unique()
                filter_html += f"""
                <div>
                    <label for="dashboard-filter-{column}" style="display: block; margin-bottom: 5px;">
                        {column}:
                    </label>
                    <select id="dashboard-filter-{column}" multiple style="
                        width: 150px;
                        height: 80px;
                        padding: 5px;
                    ">
                """
                
                for value in unique_values:
                    filter_html += f'<option value="{value}" selected>{value}</option>'
                
                filter_html += '</select></div>'
        
        filter_html += """
            </div>
            <div style="margin-top: 15px;">
                <button onclick="applyDashboardFilters()" style="
                    background: #007bff;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    cursor: pointer;
                ">Apply Filters</button>
                <button onclick="resetDashboardFilters()" style="
                    background: #6c757d;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    cursor: pointer;
                    margin-left: 10px;
                ">Reset</button>
            </div>
        </div>
        """
        
        return filter_html
    
    def _generate_dashboard_filter_js(self, data: pd.DataFrame,
                                     filter_columns: List[str]) -> str:
        """ダッシュボード用フィルタJavaScriptを生成"""
        return f"""
        <script>
        var dashboardData = {data.to_json(orient='records')};
        
        function applyDashboardFilters() {{
            console.log('Applying dashboard filters...');
            // 実際の実装では、Plotlyのrestyle/relayoutを使用してグラフを更新
        }}
        
        function resetDashboardFilters() {{
            var filterControls = document.querySelectorAll('[id^="dashboard-filter-"]');
            filterControls.forEach(function(control) {{
                Array.from(control.options).forEach(opt => opt.selected = true);
            }});
            console.log('Dashboard filters reset');
        }}
        </script>
        """