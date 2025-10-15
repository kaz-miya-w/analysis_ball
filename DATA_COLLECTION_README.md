# 📊 Baseball Analytics - データ収集機能

## 🚀 クイックスタート

### 最も簡単な方法

```bash
# 1. クイック収集スクリプトを実行
python quick_collect.py

# 2. オプション1を選択（最新年度のドラフトデータ）
# 3. 完了！
```

### コマンドライン使用

```bash
# 基本的なドラフトデータ収集
python data_collection_runner.py draft --years 2023

# インタラクティブモード（推奨）
python data_collection_runner.py draft --years 2023 --interactive
```

## 📋 利用可能なスクリプト

| スクリプト | 用途 | 難易度 |
|------------|------|--------|
| `quick_collect.py` | 簡単なGUI形式での収集 | ⭐ 初心者 |
| `data_collection_runner.py` | 詳細なコマンドライン収集 | ⭐⭐ 中級者 |
| `configure_collection.py` | 設定変更 | ⭐⭐⭐ 上級者 |

## 🎯 収集できるデータ

### 1. ドラフトデータ
- **内容**: 年度別ドラフト指名情報
- **項目**: 選手名、チーム、ポジション、ラウンド、指名順位
- **推奨**: まず最初に収集

```bash
# 例: 2020-2023年のドラフトデータ
python data_collection_runner.py draft --start-year 2020 --end-year 2023
```

### 2. 選手成績データ
- **内容**: 個別選手の年度別成績
- **項目**: 投手成績（ERA、勝敗等）、打者成績（打率、本塁打等）

```bash
# 例: 特定選手の投手成績
python data_collection_runner.py stats --players player001 --years 2023 --type pitcher
```

### 3. チーム別データ
- **内容**: チーム所属選手の一括成績
- **項目**: チーム別の全選手成績

```bash
# 例: 巨人の2023年成績
python data_collection_runner.py team --teams 巨人 --years 2023
```

## ⚙️ 設定カスタマイズ

### 収集速度の調整

```bash
# 設定変更スクリプトを実行
python configure_collection.py

# オプション2を選択してスクレイピング速度を調整
# - 高速: 1-2秒間隔（注意: サーバー負荷大）
# - 標準: 2-3秒間隔（推奨）
# - 低速: 3-5秒間隔（安全）
```

### キャッシュ設定

- **有効化**: 一度取得したデータを再利用
- **保持時間**: 24時間（デフォルト）
- **効果**: 同じデータの再取得を避けて高速化

## 📊 実行例とログ

### 成功例
```
============================================================
📋 ドラフトデータ収集開始
============================================================

📅 年度 2023 を処理中 (1/1)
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

### エラー時の対処

```bash
# ネットワークエラーの場合
❌ エラー: Failed to connect to data source

# 対処法: インタラクティブモードで再試行
python data_collection_runner.py draft --years 2023 --interactive
```

## 🔍 データ確認方法

### 収集後の確認

```python
# データベース内容確認
from database import get_db_session
from models import DraftPick

with get_db_session() as session:
    count = session.query(DraftPick).count()
    print(f"ドラフトレコード数: {count}")
```

### データ品質チェック

```bash
# 品質チェック実行
python demo_data_quality.py
```

## 📈 推奨収集順序

### 新規プロジェクト
1. **ドラフトデータ** (基本情報)
2. **主要チームデータ** (組織別情報)
3. **個別選手データ** (詳細情報)

### 定期更新
1. **最新年度ドラフト** (年1回)
2. **現在シーズン成績** (月1回)
3. **過去データ補完** (四半期1回)

## ⚠️ 注意事項

### レート制限
- 自動的に適切な間隔でリクエスト送信
- 大量データ収集時は時間がかかる場合があります
- インタラクティブモードで段階的実行を推奨

### データソース
- 実際のNPBサイトからの取得を試行
- 取得失敗時は自動的にサンプルデータを生成
- サンプルデータでも分析・可視化機能は正常動作

### ストレージ
- SQLiteデータベースに自動保存
- ログファイル: `data_collection.log`
- キャッシュ: `cache/scraping/` ディレクトリ

## 🆘 トラブルシューティング

### よくある問題

| 問題 | 原因 | 解決方法 |
|------|------|----------|
| `ModuleNotFoundError` | 依存関係不足 | `pip install -r requirements.txt` |
| `Database connection failed` | DB初期化エラー | `python -c "from database import init_db; init_db()"` |
| `Configuration file not found` | 設定ファイル不足 | `python demo_improvements.py` |
| `Network timeout` | ネットワーク問題 | インタラクティブモードで再試行 |

### ログ確認

```bash
# 収集ログ確認
tail -f data_collection.log

# エラーのみ確認
grep ERROR data_collection.log
```

## 🎉 次のステップ

データ収集完了後:

1. **データ品質確認**
   ```bash
   python demo_data_quality.py
   ```

2. **分析実行**
   ```bash
   python demo_comparison_analysis.py
   ```

3. **可視化**
   ```bash
   python demo_visualization.py
   ```

4. **Webアプリ起動**
   ```bash
   python app.py
   ```

## 📚 詳細ドキュメント

- **詳細ガイド**: `DATA_COLLECTION_GUIDE.md`
- **設定リファレンス**: `config/scraping_config.yml`
- **分析設定**: `config/analytics_settings.yml`

---

**💡 ヒント**: 初回は `python quick_collect.py` でオプション1を選択するのが最も簡単です！