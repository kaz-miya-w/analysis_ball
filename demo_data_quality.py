#!/usr/bin/env python3
"""
データ品質管理システムのデモンストレーション
Data Quality Management System Demo

This script demonstrates the data quality management functionality
including quality checks, reporting, and alerting.
"""
import sys
import os
import logging
from datetime import datetime
import json

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_collector.data_quality_manager import DataQualityManager
from database import init_db
from config import get_analytics_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """メイン実行関数"""
    print("=" * 60)
    print("Baseball Analytics - データ品質管理システム デモ")
    print("=" * 60)
    
    try:
        # Initialize database
        print("\n1. データベース初期化中...")
        init_db()
        print("✓ データベース初期化完了")
        
        # Initialize quality manager
        print("\n2. 品質管理システム初期化中...")
        quality_manager = DataQualityManager()
        print("✓ 品質管理システム初期化完了")
        
        # Perform comprehensive quality check
        print("\n3. 包括的品質チェック実行中...")
        results = quality_manager.perform_comprehensive_quality_check()
        
        print(f"✓ 品質チェック完了")
        print(f"  - 全体ステータス: {results['overall_status']}")
        print(f"  - チェック対象テーブル: {len(results['tables_checked'])}")
        print(f"  - 検出された問題: {len(results['issues_found'])}")
        print(f"  - 推奨アクション: {len(results['recommendations'])}")
        
        # Display issues if any
        if results['issues_found']:
            print("\n📋 検出された問題:")
            for i, issue in enumerate(results['issues_found'], 1):
                print(f"  {i}. {issue}")
        
        # Display recommendations
        if results['recommendations']:
            print("\n💡 推奨アクション:")
            for i, rec in enumerate(results['recommendations'], 1):
                print(f"  {i}. {rec}")
        
        # Generate quality report
        print("\n4. 品質レポート生成中...")
        report = quality_manager.generate_quality_report(days=7)
        
        print("✓ 品質レポート生成完了")
        print(f"  - レポート期間: {report['report_period']['days']}日間")
        print(f"  - 総チェック数: {report['summary'].get('total_checks', 0)}")
        print(f"  - 成功率: {report['summary'].get('overall_health_score', 0):.2%}")
        print(f"  - 監視テーブル数: {report['summary'].get('tables_monitored', 0)}")
        
        # Display recommendations from report
        if report.get('recommendations'):
            print("\n📊 レポートからの推奨事項:")
            for i, rec in enumerate(report['recommendations'], 1):
                print(f"  {i}. {rec}")
        
        # Test dashboard data
        print("\n5. ダッシュボードデータ取得中...")
        dashboard_data = quality_manager.get_quality_dashboard_data()
        
        print("✓ ダッシュボードデータ取得完了")
        print(f"  - 現在のメトリクス: {len(dashboard_data.get('current_metrics', []))}")
        print(f"  - 最近のアラート: {len(dashboard_data.get('recent_alerts', []))}")
        print(f"  - 品質トレンドデータ: {len(dashboard_data.get('quality_trend', []))}")
        
        # Log a sample cleaning operation
        print("\n6. クリーニング操作ログのテスト...")
        quality_manager.log_cleaning_operation(
            table_name='demo_table',
            operation='remove_duplicates',
            records_before=1000,
            records_after=950,
            details='Demo cleaning operation - removed 50 duplicate records'
        )
        print("✓ クリーニング操作ログ記録完了")
        
        # Save results to file
        print("\n7. 結果をファイルに保存中...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save quality check results
        results_file = f"demo_quality_results_{timestamp}.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        print(f"✓ 品質チェック結果を保存: {results_file}")
        
        # Save quality report
        report_file = f"demo_quality_report_{timestamp}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        print(f"✓ 品質レポートを保存: {report_file}")
        
        print("\n" + "=" * 60)
        print("✅ データ品質管理システム デモ完了")
        print("=" * 60)
        
        # Summary
        print("\n📈 実行サマリー:")
        print(f"  - 品質チェック実行: {'✅ 成功' if results else '❌ 失敗'}")
        print(f"  - レポート生成: {'✅ 成功' if report else '❌ 失敗'}")
        print(f"  - ダッシュボードデータ: {'✅ 成功' if dashboard_data else '❌ 失敗'}")
        
        if results['overall_status'] == 'PASS':
            print("  - 全体品質ステータス: ✅ 良好")
        elif results['overall_status'] == 'FAIL':
            print("  - 全体品質ステータス: ⚠️ 要注意")
        else:
            print("  - 全体品質ステータス: ❌ エラー")
        
        print("\n🌐 Webインターフェース:")
        print("  データ品質ダッシュボードにアクセスするには:")
        print("  1. python app.py でWebアプリを起動")
        print("  2. ブラウザで http://localhost:5000/data-quality/ にアクセス")
        
        return 0
        
    except Exception as e:
        logger.error(f"Demo execution failed: {str(e)}")
        print(f"\n❌ エラーが発生しました: {str(e)}")
        return 1

def show_help():
    """ヘルプメッセージを表示"""
    print("データ品質管理システム デモ")
    print("\n使用方法:")
    print("  python demo_data_quality.py")
    print("\n機能:")
    print("  - 包括的データ品質チェック")
    print("  - 品質レポート生成")
    print("  - ダッシュボードデータ取得")
    print("  - クリーニング操作ログ")
    print("  - 結果のファイル出力")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help']:
        show_help()
        sys.exit(0)
    
    sys.exit(main())