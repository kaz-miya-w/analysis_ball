#!/usr/bin/env python3
"""
クイックデータ収集スクリプト
Quick Data Collection Script

This script provides a simple way to quickly collect basic data
without complex command-line arguments.
"""
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    """メイン実行関数"""
    print("🏟️ Baseball Analytics - クイックデータ収集")
    print("=" * 50)
    
    # 現在年度を取得
    current_year = datetime.now().year
    
    print(f"現在年度: {current_year}")
    print("\n収集オプションを選択してください:")
    print("1. 最新年度のドラフトデータのみ (推奨・高速)")
    print("2. 過去3年のドラフトデータ")
    print("3. 過去5年のドラフトデータ")
    print("4. 最新年度の全データ (時間がかかります)")
    print("5. カスタム設定")
    print("0. 終了")
    
    try:
        choice = input("\n選択 (0-5): ").strip()
        
        if choice == "0":
            print("終了します。")
            return 0
        
        elif choice == "1":
            # 最新年度のドラフトデータのみ
            print(f"\n📋 {current_year}年のドラフトデータを収集します...")
            os.system(f"python data_collection_runner.py draft --years {current_year}")
        
        elif choice == "2":
            # 過去3年
            years = list(range(current_year - 2, current_year + 1))
            print(f"\n📋 {years[0]}-{years[-1]}年のドラフトデータを収集します...")
            year_str = " ".join(map(str, years))
            os.system(f"python data_collection_runner.py draft --years {year_str}")
        
        elif choice == "3":
            # 過去5年
            years = list(range(current_year - 4, current_year + 1))
            print(f"\n📋 {years[0]}-{years[-1]}年のドラフトデータを収集します...")
            year_str = " ".join(map(str, years))
            os.system(f"python data_collection_runner.py draft --years {year_str}")
        
        elif choice == "4":
            # 最新年度の全データ
            print(f"\n🚀 {current_year}年の全データを収集します...")
            print("⚠️ この処理には時間がかかる場合があります。")
            confirm = input("続行しますか？ (y/n): ").lower()
            if confirm == 'y':
                os.system(f"python data_collection_runner.py all --years {current_year}")
            else:
                print("キャンセルしました。")
        
        elif choice == "5":
            # カスタム設定
            print("\n⚙️ カスタム設定")
            print("詳細な設定については以下のコマンドを使用してください:")
            print("\n# ドラフトデータ収集")
            print("python data_collection_runner.py draft --years 2020 2021 2022")
            print("\n# インタラクティブモード")
            print("python data_collection_runner.py draft --years 2023 --interactive")
            print("\n# 全データ収集")
            print("python data_collection_runner.py all --years 2023")
            print("\n詳細は DATA_COLLECTION_GUIDE.md を参照してください。")
        
        else:
            print("❌ 無効な選択です。")
            return 1
        
        if choice in ["1", "2", "3", "4"]:
            print("\n✅ データ収集が完了しました！")
            print("\n次のステップ:")
            print("1. データ品質確認: python demo_data_quality.py")
            print("2. 分析実行: python demo_comparison_analysis.py")
            print("3. 可視化: python demo_visualization.py")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n⚠️ ユーザーによって中断されました。")
        return 1
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())