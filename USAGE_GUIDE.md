# Baseball Analytics - 使用ガイド

このプロジェクトには2つの主要な使用方法があります：
- **Notebook版**: データ分析・可視化に特化した対話的な環境
- **スクリプト版**: データ収集・処理の自動化に特化したコマンドライン環境

## 📊 Notebook版（データ分析・可視化）

### 概要
Jupyter Notebookを使用した対話的なデータ分析環境です。データの探索、可視化、統計分析に最適です。

### セットアップ

#### 1. 必要な依存関係のインストール
```bash
# 基本パッケージ
pip install pandas numpy matplotlib seaborn plotly jupyter

# データベース関連
pip install sqlalchemy

# 機械学習（選手分析用）
pip install scikit-learn

# Web スクレイピング（データ収集も行う場合）
pip install requests beautifulsoup4 selenium

# 注意: sqlite3はPythonの標準ライブラリのため、別途インストール不要
```

#### 2. Jupyter Notebook の起動
```bash
# プロジェクトルートディレクトリで実行
jupyter notebook
```

### 利用可能なノートブック

#### 📋 01_data_overview.ipynb
**目的**: データの基本的な概要確認
- データベース接続確認
- 各テーブルのレコード数
- データ品質チェック
- 基本統計情報

**使用タイミング**: データ収集後の最初の確認

#### ⚾ 02_draft_analysis.ipynb
**目的**: ドラフト戦略の詳細分析
- チーム別指名傾向
- ラウンド別分析
- ポジション別統計
- 年度トレンド分析

**使用タイミング**: ドラフトデータの詳細分析時

#### 📈 03_data_visualization.ipynb
**目的**: 高度なデータ可視化
- インタラクティブなチャート
- ダッシュボード形式の表示
- 比較分析グラフ

**使用タイミング**: プレゼンテーション用の可視化作成時

#### 🏆 04_player_performance.ipynb
**目的**: 選手成績の詳細分析
- 投手・打者成績分析
- キャリア追跡
- パフォーマンス予測

**使用タイミング**: 選手個別の詳細分析時

### Notebook版の使用手順

1. **データ確認**
   ```bash
   # まず01_data_overview.ipynbを開いて実行
   # データの存在と品質を確認
   ```

2. **分析実行**
   ```bash
   # 目的に応じて適切なノートブックを選択
   # セルを順番に実行してデータ分析
   ```

3. **結果の保存**
   ```bash
   # グラフや分析結果をエクスポート
   # ノートブック自体も保存
   ```

---

## 🔧 スクリプト版（データ収集・自動化）

### 概要
コマンドラインから実行するスクリプト群です。データ収集、処理、自動化タスクに最適です。

### セットアップ

#### 1. 必要な依存関係のインストール
```bash
# 基本パッケージ
pip install requests beautifulsoup4 selenium sqlalchemy

# 設定管理
pip install pyyaml

# 進捗表示
pip install tqdm

# テスト（開発時）
pip install pytest

# 注意: sqlite3はPythonの標準ライブラリのため、別途インストール不要
```

#### 2. 設定ファイルの準備
```bash
# 設定ファイルが存在するか確認
ls config/

# 必要に応じて設定を調整
# config/scraping_config.yml
# config/analytics_settings.yml
```

### 利用可能なスクリプト

#### 🚀 quick_collect.py
**目的**: 最小限のデータを素早く収集
```bash
python quick_collect.py
```
- 最新年度のドラフトデータのみ収集
- 初回セットアップや動作確認に最適
- 実行時間: 約1-2分

#### 📊 data_collection_runner.py
**目的**: 詳細なデータ収集（カスタマイズ可能）
```bash
# ドラフトデータのみ収集
python data_collection_runner.py draft --years 2023

# 特定年度の全データ収集
python data_collection_runner.py all --years 2022,2023

# 複数年度のドラフトデータ
python data_collection_runner.py draft --years 2020-2023
```

#### ⚙️ configure_collection.py
**目的**: データ収集設定の管理
```bash
python configure_collection.py
```
- 収集対象の設定
- スクレイピング間隔の調整
- エラーハンドリング設定

#### 🎯 demo_*.py ファイル群
**目的**: 各機能のデモンストレーション
```bash
# データベース動作確認
python demo_database.py

# ドラフト収集デモ
python demo_draft_collection.py

# 可視化デモ
python demo_visualization.py
```

### スクリプト版の使用手順

#### 初回セットアップ
```bash
# 1. 依存関係インストール
pip install -r requirements.txt

# 2. WebDriverのセットアップ（Seleniumを使用する場合）
# Chrome: https://chromedriver.chromium.org/ からダウンロード
# または自動管理ツールを使用: pip install webdriver-manager

# 3. データベース初期化（自動実行されます）
# 4. 最小限のデータ収集で動作確認
python quick_collect.py

# 5. データ確認
python demo_database.py
```

#### 日常的な使用
```bash
# 定期的なデータ更新
python data_collection_runner.py draft --years 2024

# データ品質チェック
python demo_data_quality.py

# 分析結果の生成
python demo_comparison_analysis.py
```

#### 高度な使用
```bash
# 設定カスタマイズ
python configure_collection.py

# 特定期間のデータ収集
python data_collection_runner.py all --years 2020-2024

# バッチ処理
python data_collection_runner.py draft --years 2023 --batch-size 50
```

---

## 🔄 使い分けガイド

### Notebook版を使う場面
- ✅ データの探索的分析
- ✅ グラフや可視化の作成
- ✅ 仮説検証
- ✅ プレゼンテーション資料作成
- ✅ 対話的な分析作業

### スクリプト版を使う場面
- ✅ 定期的なデータ収集
- ✅ バッチ処理
- ✅ 自動化タスク
- ✅ 大量データの処理
- ✅ CI/CDパイプライン

### 組み合わせ使用の例
```bash
# 1. スクリプトでデータ収集
python quick_collect.py

# 2. Notebookで分析
jupyter notebook notebooks/01_data_overview.ipynb

# 3. 追加データが必要な場合、スクリプトで収集
python data_collection_runner.py draft --years 2022,2023

# 4. Notebookで詳細分析
jupyter notebook notebooks/02_draft_analysis.ipynb
```

---

## 🚨 トラブルシューティング

### よくある問題と解決方法

#### データが見つからない
```bash
# 解決方法1: データ収集の実行
python quick_collect.py

# 解決方法2: データベース確認
python demo_database.py
```

#### 依存関係エラー
```bash
# 解決方法1: requirements.txtから一括インストール
pip install -r requirements.txt

# 解決方法2: 個別パッケージの再インストール
pip install --upgrade pandas numpy matplotlib seaborn

# 解決方法3: sqlite3エラーの場合
# sqlite3はPython標準ライブラリなので、Pythonの再インストールを検討
```

#### Jupyter Notebookが起動しない
```bash
# 解決方法1: Jupyterの再インストール
pip install --upgrade jupyter

# 解決方法2: 別ポートで起動
jupyter notebook --port 8889
```

#### ノートブック実行時のライブラリエラー
```bash
# 解決方法1: 必要なライブラリの追加インストール
pip install scikit-learn plotly

# 解決方法2: 日本語フォントエラーの場合
# japanize_matplotlibは使用していないため、エラーが出た場合は無視してください
# 英語フォント（DejaVu Sans）を使用しています
```

#### スクレイピングエラー
```bash
# 解決方法1: 設定確認
python configure_collection.py

# 解決方法2: 少量データでテスト
python data_collection_runner.py draft --years 2024 --limit 10
```

---

## 📁 ファイル構成

```
baseball-analytics/
├── notebooks/              # Notebook版ファイル
│   ├── 01_data_overview.ipynb
│   ├── 02_draft_analysis.ipynb
│   ├── 03_data_visualization.ipynb
│   └── 04_player_performance.ipynb
├── quick_collect.py         # 簡単データ収集
├── data_collection_runner.py # 詳細データ収集
├── configure_collection.py  # 設定管理
├── demo_*.py               # デモスクリプト群
├── config/                 # 設定ファイル
├── data_collector/         # データ収集モジュール
├── analytics/              # 分析モジュール
├── visualization/          # 可視化モジュール
└── web_app/               # Webアプリケーション
```

---

## 🎯 推奨ワークフロー

### 初心者向け
1. `python quick_collect.py` でデータ収集
2. `jupyter notebook` でNotebook環境起動
3. `01_data_overview.ipynb` でデータ確認
4. 目的に応じて他のNotebookを実行

### 上級者向け
1. `configure_collection.py` で設定カスタマイズ
2. `data_collection_runner.py` で大量データ収集
3. スクリプトとNotebookを組み合わせた分析
4. 自動化スクリプトの作成

この使い分けにより、効率的にデータ分析作業を進めることができます。