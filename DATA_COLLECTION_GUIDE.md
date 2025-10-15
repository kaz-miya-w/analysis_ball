# Baseball Analytics - データ収集ガイド

## 概要

このガイドでは、Baseball Analyticsシステムでデータ収集のみを実行する方法を説明します。Webアプリケーション全体を起動することなく、必要なデータだけを効率的に収集できます。

## 🚀 クイックスタート

### 1. 環境準備

```bash
# 仮想環境をアクティベート（既にアクティブな場合はスキップ）
# Windows
venv\Scripts\activate

# 必要な依存関係をインストール
pip install -r requirements.txt
```

### 2. 基本的なデータ収集

```bash
# 最近5年のドラフトデータを収集
python data_collection_runner.py draft

# 特定年度のドラフトデータを収集
python data_collection_runner.py draft --years 2020 2021 2022

# 年度範囲でドラフトデータを収集
python data_collection_runner.py draft --start-year 2018 --end-year 2023
```

## 📋 詳細な使用方法

### コマンド一覧

| コマンド | 説明 | 例 |
|----------|------|-----|
| `draft` | ドラフトデータ収集 | `python data_collection_runner.py draft --years 2023` |
| `stats` | 選手成績データ収集 | `python data_collection_runner.py stats --players player001 --years 2023` |
| `team` | チーム別データ収集 | `python data_collection_runner.py team --teams 巨人 --years 2023` |
| `all` | 全データ収集 | `python data_collection_runner.py all --years 2023` |

### オプション

| オプション | 説明 | 使用例 |
|------------|------|--------|
| `--interactive` / `-i` | インタラクティブモード | `python data_collection_runner.py draft -i` |
| `--years` | 対象年度指定 | `--years 2020 2021 2022` |
| `--start-year` | 開始年度 | `--start-year 2020` |
| `--end-year` | 終了年度 | `--end-year 2023` |

## 🎯 ステップバイステップ実行

### ステップ1: ドラフトデータ収集

最も基本的なデータから始めます。

```bash
# インタラクティブモードで2023年のドラフトデータを収集
python data_collection_runner.py draft --years 2023 --interactive
```

**実行例:**
```
============================================================
📋 ドラフトデータ収集開始
============================================================

📅 年度 2023 を処理中 (1/1)
年度 2023 のデータを収集しますか？ (y/n/q): y
  🔍 2023年のドラフトデータを取得中...
  ✅ 完了: 120件のレコードを取得 (3.45秒)
  💾 データベースに保存完了

============================================================
📋 ドラフトデータ収集結果サマリー
============================================================
対象年度数: 1
成功: 1
失敗: 0
総レコード数: 120
成功率: 100.0%
```

### ステップ2: 複数年度のドラフトデータ収集

```bash
# 2020-2023年のドラフトデータを一括収集
python data_collection_runner.py draft --start-year 2020 --end-year 2023
```

### ステップ3: 選手成績データ収集

特定の選手の成績データを収集します。

```bash
# 特定選手の投手成績を収集
python data_collection_runner.py stats --players player001 player002 --years 2022 2023 --type pitcher --interactive
```

**実行例:**
```
============================================================
📊 選手成績データ収集開始 (タイプ: pitcher)
============================================================

👤 選手 player001 の成績を収集中...
選手 player001 のデータを収集しますか？ (y/n/q): y
  📈 pitcher成績 2022年 を取得中... (25.0%)
    ✅ pitcher: 1件 (1.23秒)
  📈 pitcher成績 2023年 を取得中... (50.0%)
    ✅ pitcher: 1件 (1.15秒)
```

### ステップ4: チーム別データ収集

```bash
# 特定チームの全選手データを収集
python data_collection_runner.py team --teams 巨人 ヤクルト --years 2023 --interactive
```

### ステップ5: 全データ一括収集

```bash
# 2023年の全データを一括収集
python data_collection_runner.py all --years 2023
```

## 🔧 高度な使用方法

### カスタム選手リストでの収集

```bash
# ファイルから選手IDを読み込んで収集
# players.txt に選手IDを1行ずつ記載
python data_collection_runner.py stats --players $(cat players.txt) --years 2023 --type both
```

### 段階的データ収集

```bash
# 1. まずドラフトデータを収集
python data_collection_runner.py draft --years 2023

# 2. 主要チームのデータを収集
python data_collection_runner.py team --teams 巨人 ヤクルト 阪神 --years 2023

# 3. 特定選手の詳細データを収集
python data_collection_runner.py stats --players star_player_001 --years 2020 2021 2022 2023 --type both
```

### バッチ処理での自動収集

```bash
# バックグラウンドで実行（ログファイルに出力）
nohup python data_collection_runner.py all --years 2023 > collection.log 2>&1 &

# 進行状況確認
tail -f collection.log
```

## 📊 収集データの確認

### データベース確認

```python
# Python スクリプトでデータ確認
from database import get_db_session
from models import DraftPick, PitcherStats, BatterStats

with get_db_session() as session:
    # ドラフトデータ確認
    draft_count = session.query(DraftPick).count()
    print(f"ドラフトレコード数: {draft_count}")
    
    # 投手成績確認
    pitcher_count = session.query(PitcherStats).count()
    print(f"投手成績レコード数: {pitcher_count}")
    
    # 打者成績確認
    batter_count = session.query(BatterStats).count()
    print(f"打者成績レコード数: {batter_count}")
```

### ログファイル確認

```bash
# 収集ログを確認
tail -f data_collection.log

# エラーのみ確認
grep ERROR data_collection.log
```

## ⚠️ 注意事項とベストプラクティス

### レート制限

- **自動制限**: スクリプトは自動的にリクエスト間隔を制御します
- **推奨間隔**: 1-3秒間隔でリクエストを送信
- **大量収集時**: `--interactive` モードで段階的に実行することを推奨

### エラーハンドリング

```bash
# エラーが発生した場合の再実行
python data_collection_runner.py draft --years 2023 --interactive

# 特定年度でエラーが発生した場合
# インタラクティブモードで該当年度をスキップ可能
```

### データ品質確保

```bash
# 収集後にデータ品質チェックを実行
python demo_data_quality.py
```

## 🔍 トラブルシューティング

### よくある問題と解決方法

#### 1. ネットワークエラー

```
❌ エラー: Failed to connect to data source
```

**解決方法:**
- インターネット接続を確認
- ファイアウォール設定を確認
- `--interactive` モードで再試行

#### 2. データベースエラー

```
❌ エラー: Database connection failed
```

**解決方法:**
```bash
# データベースを再初期化
python -c "from database import init_db; init_db()"
```

#### 3. 設定ファイルエラー

```
❌ エラー: Configuration file not found
```

**解決方法:**
```bash
# 設定ファイルの存在確認
ls config/scraping_config.yml
ls config/analytics_settings.yml

# 不足している場合は再作成
python demo_improvements.py
```

#### 4. メモリ不足

```
❌ エラー: Memory error during data processing
```

**解決方法:**
- 年度を分割して実行
- `--interactive` モードで段階的実行

### デバッグモード

```bash
# 詳細ログ出力
export PYTHONPATH=.
python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
exec(open('data_collection_runner.py').read())
" draft --years 2023
```

## 📈 パフォーマンス最適化

### 効率的な収集順序

1. **ドラフトデータ** → 基本情報の確立
2. **チーム別データ** → 組織単位での収集
3. **個別選手データ** → 詳細情報の補完

### 並列処理（上級者向け）

```python
# 複数年度を並列で処理するカスタムスクリプト
import concurrent.futures
from data_collection_runner import DataCollectionRunner

def collect_year(year):
    runner = DataCollectionRunner()
    return runner.collect_draft_data([year])

years = [2020, 2021, 2022, 2023]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
    results = list(executor.map(collect_year, years))
```

## 📝 収集計画テンプレート

### 新規プロジェクト用

```bash
# Phase 1: 基本データ収集
python data_collection_runner.py draft --start-year 2020 --end-year 2023

# Phase 2: 主要チームデータ収集
python data_collection_runner.py team --teams 巨人 ヤクルト 阪神 中日 広島 DeNA --years 2023

# Phase 3: パ・リーグデータ収集
python data_collection_runner.py team --teams ソフトバンク 日本ハム ロッテ 西武 オリックス 楽天 --years 2023

# Phase 4: データ品質確認
python demo_data_quality.py
```

### 定期更新用

```bash
# 毎月実行: 最新年度データ更新
python data_collection_runner.py all --years $(date +%Y)

# 四半期実行: 過去3年データ更新
python data_collection_runner.py draft --start-year $(($(date +%Y) - 2)) --end-year $(date +%Y)
```

## 🎯 まとめ

このガイドに従って、段階的にデータ収集を実行することで：

1. **効率的**: 必要なデータのみを選択的に収集
2. **安全**: レート制限とエラーハンドリングで安定実行
3. **柔軟**: インタラクティブモードで細かい制御
4. **追跡可能**: 詳細なログとプログレス表示

データ収集が完了したら、`demo_data_quality.py` でデータ品質を確認し、その後分析や可視化機能を利用してください。