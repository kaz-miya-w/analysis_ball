#!/usr/bin/env python3
"""
改善機能のデモンストレーション
Demonstration of Improvement Features

This script demonstrates the implemented improvements including:
- Real web scraping functionality
- Configuration management
- Refactored analytics code
- Better error handling
"""
import sys
import os
import logging
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """メイン実行関数"""
    print("=" * 60)
    print("Baseball Analytics - 改善機能デモンストレーション")
    print("=" * 60)
    
    try:
        # 1. Configuration Management Demo
        print("\n1. 設定管理システムのデモ")
        demo_configuration_management()
        
        # 2. Enhanced Data Collection Demo
        print("\n2. 強化されたデータ収集機能のデモ")
        demo_enhanced_data_collection()
        
        # 3. Refactored Analytics Demo
        print("\n3. リファクタリングされた分析機能のデモ")
        demo_refactored_analytics()
        
        # 4. Better Error Handling Demo
        print("\n4. 改善されたエラーハンドリングのデモ")
        demo_error_handling()
        
        print("\n" + "=" * 60)
        print("✅ 改善機能デモ完了")
        print("=" * 60)
        
        return 0
        
    except Exception as e:
        logger.error(f"Demo execution failed: {str(e)}")
        print(f"\n❌ エラーが発生しました: {str(e)}")
        return 1

def demo_configuration_management():
    """設定管理システムのデモ"""
    try:
        print("📋 設定管理システムをテスト中...")
        
        # Scraping configuration
        from config.scraping_config_manager import get_config
        scraping_config = get_config()
        
        print(f"✓ スクレイピング設定読み込み完了")
        print(f"  - 設定ファイル: {scraping_config.config_path}")
        print(f"  - ベースURL: {scraping_config.get('urls.npb_base', 'N/A')}")
        print(f"  - リクエスト間隔: {scraping_config.get('request_settings.min_delay', 'N/A')}秒")
        
        # Analytics configuration
        from config.analytics_config_manager import get_analytics_config
        analytics_config = get_analytics_config()
        
        print(f"✓ 分析設定読み込み完了")
        print(f"  - 設定ファイル: {analytics_config.config_path}")
        
        # Test threshold retrieval
        pitcher_thresholds = analytics_config.get_success_threshold('draft_success', 'pitcher')
        print(f"  - 投手成功閾値 ERA: {pitcher_thresholds.get('min_era', 'N/A')}")
        
        # Test weights retrieval
        draft_weights = analytics_config.get_analysis_weights('draft_success')
        print(f"  - ドラフト成功重み: {len(draft_weights)}項目")
        
    except Exception as e:
        print(f"❌ 設定管理システムエラー: {str(e)}")

def demo_enhanced_data_collection():
    """強化されたデータ収集機能のデモ"""
    try:
        print("🔍 強化されたデータ収集機能をテスト中...")
        
        # Test base web scraper
        from data_collector.base_web_scraper import BaseWebScraper
        
        class TestScraper(BaseWebScraper):
            def scrape_data(self, **kwargs):
                return [{'test': 'data'}]
        
        with TestScraper() as scraper:
            print(f"✓ ベーススクレイパー初期化完了")
            print(f"  - キャッシュディレクトリ: {scraper.cache_dir}")
            print(f"  - キャッシュ有効: {scraper.cache_enabled}")
            print(f"  - レート制限: {scraper.min_delay}-{scraper.max_delay}秒")
            
            # Test cache info
            cache_info = scraper.get_cache_info()
            print(f"  - キャッシュファイル数: {cache_info.get('files', 0)}")
        
        # Test enhanced draft collector
        from data_collector.draft_collector import DraftDataCollector
        
        collector = DraftDataCollector()
        print(f"✓ ドラフトコレクター初期化完了")
        
        # Test with recent year (will use sample data)
        test_year = 2023
        draft_data = collector.collect_draft_data(test_year)
        print(f"  - {test_year}年ドラフトデータ: {len(draft_data)}件")
        
        if not draft_data.empty:
            print(f"  - サンプルチーム: {draft_data['team'].iloc[0] if 'team' in draft_data.columns else 'N/A'}")
            print(f"  - サンプル選手: {draft_data['player_name'].iloc[0] if 'player_name' in draft_data.columns else 'N/A'}")
        
    except Exception as e:
        print(f"❌ データ収集機能エラー: {str(e)}")

def demo_refactored_analytics():
    """リファクタリングされた分析機能のデモ"""
    try:
        print("📊 リファクタリングされた分析機能をテスト中...")
        
        # Initialize database
        from database import init_db, get_db_session
        init_db()
        
        with get_db_session() as db_session:
            from analytics.comparison_analyzer import ComparisonAnalyzer
            
            analyzer = ComparisonAnalyzer(db_session)
            print(f"✓ 比較分析器初期化完了")
            
            # Test configuration loading
            thresholds = analyzer.comparison_thresholds
            print(f"  - WAR優秀閾値: {thresholds.get('war_excellent', 'N/A')}")
            print(f"  - WAR良好閾値: {thresholds.get('war_good', 'N/A')}")
            print(f"  - 最小キャリア年数: {thresholds.get('min_career_years', 'N/A')}")
            
            # Test refactored methods
            print("  - リファクタリングされたメソッドをテスト:")
            
            # Test _get_picks_by_round_range (should handle empty results gracefully)
            test_picks = analyzer._get_picks_by_round_range("テストチーム", [2020], [1])
            print(f"    ✓ ラウンド別指名取得: {len(test_picks)}件")
            
            # Test _calculate_success_rate_for_picks
            success_rate = analyzer._calculate_success_rate_for_picks(test_picks)
            print(f"    ✓ 成功率計算: {success_rate:.2%}")
            
            # Test _get_default_team_analysis
            default_analysis = analyzer._get_default_team_analysis("テストチーム")
            print(f"    ✓ デフォルト分析: {len(default_analysis)}項目")
        
    except Exception as e:
        print(f"❌ 分析機能エラー: {str(e)}")

def demo_error_handling():
    """改善されたエラーハンドリングのデモ"""
    try:
        print("🛡️ 改善されたエラーハンドリングをテスト中...")
        
        # Test custom exceptions
        from exceptions import (
            DataCollectionException, 
            ScrapingException, 
            AnalyticsException,
            format_error_for_logging,
            format_error_for_api,
            ExceptionContext
        )
        
        print("✓ カスタム例外クラス読み込み完了")
        
        # Test exception formatting
        try:
            raise DataCollectionException(
                "テストエラー", 
                error_code="TEST_ERROR",
                details={'test_param': 'test_value'}
            )
        except DataCollectionException as e:
            log_format = format_error_for_logging(e)
            api_format = format_error_for_api(e)
            
            print(f"  - ログ形式: {log_format['error_type']}")
            print(f"  - API形式: {api_format['error']}")
            print(f"  - エラーコード: {api_format['code']}")
        
        # Test exception context
        print("  - 例外コンテキストをテスト:")
        try:
            with ExceptionContext("テスト操作", user_id="test_user"):
                raise ValueError("テスト値エラー")
        except ValueError as e:
            print(f"    ✓ コンテキスト付き例外処理完了")
        
        # Test decorator error handling
        from exceptions import handle_validation_error
        
        @handle_validation_error
        def test_validation():
            raise ValueError("バリデーションテストエラー")
        
        try:
            test_validation()
        except Exception as e:
            print(f"    ✓ デコレータエラーハンドリング: {type(e).__name__}")
        
    except Exception as e:
        print(f"❌ エラーハンドリングテストエラー: {str(e)}")

def show_help():
    """ヘルプメッセージを表示"""
    print("改善機能デモンストレーション")
    print("\n使用方法:")
    print("  python demo_improvements.py")
    print("\n機能:")
    print("  - 設定管理システムのテスト")
    print("  - 強化されたデータ収集機能のテスト")
    print("  - リファクタリングされた分析機能のテスト")
    print("  - 改善されたエラーハンドリングのテスト")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help']:
        show_help()
        sys.exit(0)
    
    sys.exit(main())