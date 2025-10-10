"""
インタラクティブ可視化機能の実装

InteractiveChartクラス: インタラクティブなグラフ機能を提供
- ズーム、フィルタ、ドリルダウン機能
- リアルタイムグラフ更新機能
- 動的データフィルタリング
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Union, Any, Callable
import json
from .chart_generator import ChartGenerator


class InteractiveChart:
    """インタラクティブグラフクラス
    
    ズーム、フィルタ、ドリルダウン機能を持つインタラクティブなグラフを生成
    """
    
    def __init__(self):
        """InteractiveChartの初期化"""
        self.chart_generator = ChartGenerator()
        self.interactive_config = {
            'displayModeBar': True,
            'displaylogo': False,
            'modeBarButtonsToAdd': ['drawline', 'drawopenpath', 'drawclosedpath', 
                                   'drawcircle', 'drawrect', 'eraseshape'],
            'modeBarButtonsToRemove': [],
            'scrollZoom': True,
            'doubleClick': 'reset+autosize',
            'showTips': True,
            'responsive': True
        }
        
        self.filter_callbacks = {}
        self.drill_down_data = {}
    
    def create_zoomable_chart(self, data: pd.DataFrame, chart_type: str, 
                             config: Dict[str, Any]) -> str:
        """ズーム機能付きグラフを生成
        
        Args:
            data: グラフ用データ
            chart_type: グラフタイプ ('bar', 'line', 'scatter')
            config: グラフ設定
        
        Returns:
            HTML形式のインタラクティブグラフ
        """
        # 基本グラフを生成
        if chart_type == 'bar':
            html_chart = self.chart_generator.create_bar_chart(data, config)
        elif chart_type == 'line':
            html_chart = self.chart_generator.create_line_chart(data, config)
        elif chart_type == 'scatter':
            html_chart = self.chart_generator.create_scatter_plot(data, config)
        else:
            raise ValueError(f"サポートされていないグラフタイプ: {chart_type}")
        
        # インタラクティブ設定を追加
        enhanced_config = self.interactive_config.copy()
        enhanced_config.update(config.get('interactive_config', {}))
        
        # HTMLにインタラクティブ機能を追加
        interactive_html = self._add_interactive_features(html_chart, enhanced_config)
        
        return interactive_html
    
    def create_filterable_chart(self, data: pd.DataFrame, chart_type: str,
                               config: Dict[str, Any], filter_columns: List[str]) -> str:
        """フィルタ機能付きグラフを生成
        
        Args:
            data: グラフ用データ
            chart_type: グラフタイプ
            config: グラフ設定
            filter_columns: フィルタ対象カラムのリスト
        
        Returns:
            HTML形式のフィルタ機能付きグラフ
        """
        # フィルタUIを含むHTMLを生成
        filter_html = self._generate_filter_ui(data, filter_columns)
        
        # 基本グラフを生成
        chart_html = self.create_zoomable_chart(data, chart_type, config)
        
        # フィルタ機能付きHTMLを結合
        combined_html = self._combine_filter_and_chart(filter_html, chart_html, 
                                                      data, chart_type, config)
        
        return combined_html
    
    def create_drill_down_chart(self, data: pd.DataFrame, chart_type: str,
                               config: Dict[str, Any], drill_down_config: Dict[str, Any]) -> str:
        """ドリルダウン機能付きグラフを生成
        
        Args:
            data: グラフ用データ
            chart_type: グラフタイプ
            config: グラフ設定
            drill_down_config: ドリルダウン設定
                - drill_column: ドリルダウン対象カラム
                - detail_columns: 詳細表示カラムのリスト
                - aggregation_func: 集約関数 ('sum', 'mean', 'count')
        
        Returns:
            HTML形式のドリルダウン機能付きグラフ
        """
        drill_column = drill_down_config.get('drill_column')
        detail_columns = drill_down_config.get('detail_columns', [])
        agg_func = drill_down_config.get('aggregation_func', 'sum')
        
        if drill_column not in data.columns:
            raise ValueError(f"ドリルダウンカラムがデータに存在しません: {drill_column}")
        
        # ドリルダウン用データを準備
        self.drill_down_data = self._prepare_drill_down_data(
            data, drill_column, detail_columns, agg_func
        )
        
        # 基本グラフを生成
        chart_html = self.create_zoomable_chart(data, chart_type, config)
        
        # ドリルダウン機能を追加
        drill_down_html = self._add_drill_down_functionality(
            chart_html, drill_down_config
        )
        
        return drill_down_html
    
    def create_real_time_chart(self, initial_data: pd.DataFrame, chart_type: str,
                              config: Dict[str, Any], update_config: Dict[str, Any]) -> str:
        """リアルタイム更新グラフを生成
        
        Args:
            initial_data: 初期データ
            chart_type: グラフタイプ
            config: グラフ設定
            update_config: 更新設定
                - update_interval: 更新間隔（ミリ秒）
                - data_source_func: データ取得関数名
                - max_points: 最大表示ポイント数
        
        Returns:
            HTML形式のリアルタイム更新グラフ
        """
        update_interval = update_config.get('update_interval', 5000)  # 5秒
        data_source = update_config.get('data_source_func', 'get_latest_data')
        max_points = update_config.get('max_points', 100)
        
        # 基本グラフを生成
        chart_html = self.create_zoomable_chart(initial_data, chart_type, config)
        
        # リアルタイム更新機能を追加
        real_time_html = self._add_real_time_functionality(
            chart_html, update_config
        )
        
        return real_time_html
    
    def create_multi_view_chart(self, data: pd.DataFrame, 
                               chart_configs: List[Dict[str, Any]]) -> str:
        """複数ビュー表示グラフを生成
        
        Args:
            data: グラフ用データ
            chart_configs: 複数のグラフ設定のリスト
                各設定には chart_type, config, position が含まれる
        
        Returns:
            HTML形式の複数ビューグラフ
        """
        if not chart_configs:
            raise ValueError("グラフ設定が空です")
        
        # サブプロットを作成
        rows = max(cfg.get('position', {}).get('row', 1) for cfg in chart_configs)
        cols = max(cfg.get('position', {}).get('col', 1) for cfg in chart_configs)
        
        fig = make_subplots(
            rows=rows, cols=cols,
            subplot_titles=[cfg.get('config', {}).get('title', '') for cfg in chart_configs],
            specs=[[{"secondary_y": False} for _ in range(cols)] for _ in range(rows)]
        )
        
        # 各グラフを追加
        for chart_config in chart_configs:
            chart_type = chart_config.get('chart_type', 'line')
            config = chart_config.get('config', {})
            position = chart_config.get('position', {'row': 1, 'col': 1})
            
            # グラフデータを生成
            traces = self._create_traces_for_subplot(data, chart_type, config)
            
            for trace in traces:
                fig.add_trace(
                    trace,
                    row=position.get('row', 1),
                    col=position.get('col', 1)
                )
        
        # レイアウト更新
        fig.update_layout(
            **self.chart_generator.default_layout,
            showlegend=True,
            height=400 * rows
        )
        
        return fig.to_html(config=self.interactive_config, include_plotlyjs='cdn')
    
    def _add_interactive_features(self, html_chart: str, config: Dict[str, Any]) -> str:
        """HTMLチャートにインタラクティブ機能を追加"""
        # JavaScript機能を追加
        interactive_js = """
        <script>
        // ズーム機能の拡張
        function enhanceZoom(plotId) {
            var plot = document.getElementById(plotId);
            if (plot) {
                plot.on('plotly_relayout', function(eventdata) {
                    console.log('Zoom/Pan event:', eventdata);
                    // カスタムズーム処理をここに追加
                });
            }
        }
        
        // 選択機能の拡張
        function enhanceSelection(plotId) {
            var plot = document.getElementById(plotId);
            if (plot) {
                plot.on('plotly_selected', function(eventdata) {
                    console.log('Selection event:', eventdata);
                    // カスタム選択処理をここに追加
                });
            }
        }
        
        // ページ読み込み後に機能を有効化
        document.addEventListener('DOMContentLoaded', function() {
            var plots = document.querySelectorAll('.plotly-graph-div');
            plots.forEach(function(plot) {
                enhanceZoom(plot.id);
                enhanceSelection(plot.id);
            });
        });
        </script>
        """
        
        # HTMLに機能を追加
        enhanced_html = html_chart.replace('</body>', interactive_js + '</body>')
        
        return enhanced_html
    
    def _generate_filter_ui(self, data: pd.DataFrame, filter_columns: List[str]) -> str:
        """フィルタUI用HTMLを生成"""
        filter_html = """
        <div id="filter-controls" style="margin-bottom: 20px; padding: 10px; border: 1px solid #ddd;">
            <h4>フィルタ</h4>
        """
        
        for column in filter_columns:
            if column in data.columns:
                unique_values = data[column].unique()
                filter_html += f"""
                <div style="margin-bottom: 10px;">
                    <label for="filter-{column}">{column}:</label>
                    <select id="filter-{column}" multiple style="width: 200px;">
                """
                
                for value in unique_values:
                    filter_html += f'<option value="{value}" selected>{value}</option>'
                
                filter_html += """
                    </select>
                </div>
                """
        
        filter_html += """
            <button onclick="applyFilters()" style="margin-top: 10px;">フィルタ適用</button>
            <button onclick="resetFilters()" style="margin-left: 10px;">リセット</button>
        </div>
        """
        
        return filter_html
    
    def _combine_filter_and_chart(self, filter_html: str, chart_html: str,
                                 data: pd.DataFrame, chart_type: str, 
                                 config: Dict[str, Any]) -> str:
        """フィルタUIとグラフを結合"""
        # フィルタ機能用JavaScript
        filter_js = f"""
        <script>
        var originalData = {data.to_json(orient='records')};
        var chartType = '{chart_type}';
        var chartConfig = {json.dumps(config, ensure_ascii=False)};
        
        function applyFilters() {{
            var filteredData = originalData.slice();
            
            // 各フィルタを適用
            var filterControls = document.querySelectorAll('[id^="filter-"]');
            filterControls.forEach(function(control) {{
                var column = control.id.replace('filter-', '');
                var selectedValues = Array.from(control.selectedOptions).map(opt => opt.value);
                
                if (selectedValues.length > 0) {{
                    filteredData = filteredData.filter(function(row) {{
                        return selectedValues.includes(String(row[column]));
                    }});
                }}
            }});
            
            // グラフを更新
            updateChart(filteredData);
        }}
        
        function resetFilters() {{
            var filterControls = document.querySelectorAll('[id^="filter-"]');
            filterControls.forEach(function(control) {{
                Array.from(control.options).forEach(opt => opt.selected = true);
            }});
            updateChart(originalData);
        }}
        
        function updateChart(data) {{
            // 簡易的なグラフ更新（実際の実装では、Plotlyのrestyle/relayoutを使用）
            console.log('Updating chart with filtered data:', data);
        }}
        </script>
        """
        
        # HTMLを結合
        combined_html = f"""
        <html>
        <head><meta charset="utf-8" /></head>
        <body>
            {filter_html}
            {chart_html.split('<body>')[1].split('</body>')[0]}
            {filter_js}
        </body>
        </html>
        """
        
        return combined_html
    
    def _prepare_drill_down_data(self, data: pd.DataFrame, drill_column: str,
                                detail_columns: List[str], agg_func: str) -> Dict[str, pd.DataFrame]:
        """ドリルダウン用データを準備"""
        drill_data = {}
        
        for value in data[drill_column].unique():
            filtered_data = data[data[drill_column] == value]
            
            if detail_columns:
                # 詳細データを集約
                if agg_func == 'sum':
                    aggregated = filtered_data[detail_columns].sum()
                elif agg_func == 'mean':
                    aggregated = filtered_data[detail_columns].mean()
                elif agg_func == 'count':
                    aggregated = filtered_data[detail_columns].count()
                else:
                    aggregated = filtered_data[detail_columns]
                
                drill_data[str(value)] = pd.DataFrame([aggregated])
            else:
                drill_data[str(value)] = filtered_data
        
        return drill_data
    
    def _add_drill_down_functionality(self, chart_html: str, 
                                     drill_down_config: Dict[str, Any]) -> str:
        """ドリルダウン機能を追加"""
        drill_down_js = f"""
        <script>
        var drillDownData = {json.dumps({k: v.to_dict('records') for k, v in self.drill_down_data.items()}, ensure_ascii=False)};
        
        function addDrillDownListeners() {{
            var plots = document.querySelectorAll('.plotly-graph-div');
            plots.forEach(function(plot) {{
                plot.on('plotly_click', function(data) {{
                    var point = data.points[0];
                    var drillValue = point.x || point.y;
                    
                    if (drillDownData[drillValue]) {{
                        showDrillDownData(drillValue, drillDownData[drillValue]);
                    }}
                }});
            }});
        }}
        
        function showDrillDownData(value, data) {{
            var detailDiv = document.getElementById('drill-down-detail');
            if (!detailDiv) {{
                detailDiv = document.createElement('div');
                detailDiv.id = 'drill-down-detail';
                detailDiv.style.cssText = 'margin-top: 20px; padding: 10px; border: 1px solid #ccc; background: #f9f9f9;';
                document.body.appendChild(detailDiv);
            }}
            
            detailDiv.innerHTML = '<h4>詳細データ: ' + value + '</h4><pre>' + JSON.stringify(data, null, 2) + '</pre>';
        }}
        
        document.addEventListener('DOMContentLoaded', addDrillDownListeners);
        </script>
        """
        
        return chart_html.replace('</body>', drill_down_js + '</body>')
    
    def _add_real_time_functionality(self, chart_html: str, 
                                    update_config: Dict[str, Any]) -> str:
        """リアルタイム更新機能を追加"""
        update_interval = update_config.get('update_interval', 5000)
        
        real_time_js = f"""
        <script>
        var updateInterval = {update_interval};
        var updateTimer;
        
        function startRealTimeUpdates() {{
            updateTimer = setInterval(function() {{
                // 実際の実装では、サーバーからデータを取得
                console.log('Updating chart data...');
                // updateChartData();
            }}, updateInterval);
        }}
        
        function stopRealTimeUpdates() {{
            if (updateTimer) {{
                clearInterval(updateTimer);
                updateTimer = null;
            }}
        }}
        
        function updateChartData() {{
            // 新しいデータでグラフを更新
            // Plotly.restyle() または Plotly.relayout() を使用
        }}
        
        // コントロールボタンを追加
        var controlDiv = document.createElement('div');
        controlDiv.innerHTML = `
            <button onclick="startRealTimeUpdates()">リアルタイム更新開始</button>
            <button onclick="stopRealTimeUpdates()">更新停止</button>
        `;
        controlDiv.style.cssText = 'margin-bottom: 10px;';
        
        document.addEventListener('DOMContentLoaded', function() {{
            document.body.insertBefore(controlDiv, document.body.firstChild);
        }});
        </script>
        """
        
        return chart_html.replace('</body>', real_time_js + '</body>')
    
    def _create_traces_for_subplot(self, data: pd.DataFrame, chart_type: str, 
                                  config: Dict[str, Any]) -> List[go.Scatter]:
        """サブプロット用のトレースを作成"""
        traces = []
        
        x_col = config.get('x_column')
        y_col = config.get('y_column')
        
        if not x_col or not y_col:
            return traces
        
        if chart_type == 'line':
            if isinstance(y_col, list):
                for col in y_col:
                    if col in data.columns:
                        traces.append(go.Scatter(
                            x=data[x_col],
                            y=data[col],
                            mode='lines+markers',
                            name=col
                        ))
            else:
                traces.append(go.Scatter(
                    x=data[x_col],
                    y=data[y_col],
                    mode='lines+markers',
                    name=y_col
                ))
        elif chart_type == 'bar':
            traces.append(go.Bar(
                x=data[x_col],
                y=data[y_col],
                name=y_col
            ))
        elif chart_type == 'scatter':
            traces.append(go.Scatter(
                x=data[x_col],
                y=data[y_col],
                mode='markers',
                name=f"{x_col} vs {y_col}"
            ))
        
        return traces