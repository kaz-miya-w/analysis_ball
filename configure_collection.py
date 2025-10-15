#!/usr/bin/env python3
"""
データ収集設定スクリプト
Data Collection Configuration Script

This script allows users to easily configure data collection settings
without manually editing YAML files.
"""
import sys
import os
import yaml
from pathlib import Path

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class CollectionConfigurator:
    """データ収集設定管理クラス"""
    
    def __init__(self):
        self.scraping_config_path = Path("config/scraping_config.yml")
        self.analytics_config_path = Path("config/analytics_settings.yml")
    
    def show_current_settings(self):
        """現在の設定を表示"""
        print("📋 現在のデータ収集設定")
        print("=" * 50)
        
        try:
            # スクレイピング設定
            with open(self.scraping_config_path, 'r', encoding='utf-8') as f:
                scraping_config = yaml.safe_load(f)
            
            print("\n🕷️ スクレイピング設定:")
            print(f"  リクエスト間隔: {scraping_config['request_settings']['min_delay']}-{scraping_config['request_settings']['max_delay']}秒")
            print(f"  最大リトライ回数: {scraping_config['request_settings']['max_retries']}")
            print(f"  分間リクエスト数: {scraping_config['request_settings']['requests_per_minute']}")
            print(f"  キャッシュ有効: {scraping_config['cache']['enabled']}")
            print(f"  キャッシュ保持時間: {scraping_config['cache']['ttl_hours']}時間")
            
            # 分析設定
            with open(self.analytics_config_path, 'r', encoding='utf-8') as f:
                analytics_config = yaml.safe_load(f)
            
            print("\n📊 分析設定:")
            pitcher_thresholds = analytics_config['success_thresholds']['draft_success']['pitcher_thresholds']
            print(f"  投手成功ERA閾値: {pitcher_thresholds['min_era']}")
            print(f"  投手最小イニング: {pitcher_thresholds['min_innings']}")
            
            batter_thresholds = analytics_config['success_thresholds']['draft_success']['batter_thresholds']
            print(f"  打者成功打率閾値: {batter_thresholds['min_batting_avg']}")
            print(f"  打者最小打席数: {batter_thresholds['min_at_bats']}")
            
        except Exception as e:
            print(f"❌ 設定読み込みエラー: {str(e)}")
    
    def configure_scraping_speed(self):
        """スクレイピング速度設定"""
        print("\n⚡ スクレイピング速度設定")
        print("=" * 30)
        print("1. 高速 (1-2秒間隔, 30req/min) - 注意: サーバー負荷大")
        print("2. 標準 (2-3秒間隔, 20req/min) - 推奨")
        print("3. 低速 (3-5秒間隔, 15req/min) - 安全")
        print("4. カスタム")
        
        choice = input("選択 (1-4): ").strip()
        
        try:
            with open(self.scraping_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            if choice == "1":
                config['request_settings']['min_delay'] = 1.0
                config['request_settings']['max_delay'] = 2.0
                config['request_settings']['requests_per_minute'] = 30
                print("✅ 高速設定を適用しました")
                
            elif choice == "2":
                config['request_settings']['min_delay'] = 2.0
                config['request_settings']['max_delay'] = 3.0
                config['request_settings']['requests_per_minute'] = 20
                print("✅ 標準設定を適用しました")
                
            elif choice == "3":
                config['request_settings']['min_delay'] = 3.0
                config['request_settings']['max_delay'] = 5.0
                config['request_settings']['requests_per_minute'] = 15
                print("✅ 低速設定を適用しました")
                
            elif choice == "4":
                min_delay = float(input("最小間隔 (秒): "))
                max_delay = float(input("最大間隔 (秒): "))
                req_per_min = int(input("分間リクエスト数: "))
                
                config['request_settings']['min_delay'] = min_delay
                config['request_settings']['max_delay'] = max_delay
                config['request_settings']['requests_per_minute'] = req_per_min
                print("✅ カスタム設定を適用しました")
            
            else:
                print("❌ 無効な選択です")
                return
            
            # 設定を保存
            with open(self.scraping_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
            
        except Exception as e:
            print(f"❌ 設定更新エラー: {str(e)}")
    
    def configure_cache_settings(self):
        """キャッシュ設定"""
        print("\n💾 キャッシュ設定")
        print("=" * 20)
        
        try:
            with open(self.scraping_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            current_enabled = config['cache']['enabled']
            current_ttl = config['cache']['ttl_hours']
            
            print(f"現在の設定: 有効={current_enabled}, 保持時間={current_ttl}時間")
            
            # キャッシュ有効/無効
            enable_cache = input("キャッシュを有効にしますか？ (y/n): ").lower() == 'y'
            config['cache']['enabled'] = enable_cache
            
            if enable_cache:
                ttl_hours = int(input("キャッシュ保持時間 (時間): "))
                config['cache']['ttl_hours'] = ttl_hours
                
                max_size = int(input("最大キャッシュサイズ (MB): "))
                config['cache']['max_size_mb'] = max_size
            
            # 設定を保存
            with open(self.scraping_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
            
            print("✅ キャッシュ設定を更新しました")
            
        except Exception as e:
            print(f"❌ 設定更新エラー: {str(e)}")
    
    def configure_success_thresholds(self):
        """成功判定閾値設定"""
        print("\n🎯 成功判定閾値設定")
        print("=" * 25)
        
        try:
            with open(self.analytics_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 投手閾値
            print("\n⚾ 投手成功閾値:")
            pitcher_thresholds = config['success_thresholds']['draft_success']['pitcher_thresholds']
            
            current_era = pitcher_thresholds['min_era']
            new_era = input(f"最大ERA (現在: {current_era}): ").strip()
            if new_era:
                pitcher_thresholds['min_era'] = float(new_era)
            
            current_innings = pitcher_thresholds['min_innings']
            new_innings = input(f"最小イニング (現在: {current_innings}): ").strip()
            if new_innings:
                pitcher_thresholds['min_innings'] = float(new_innings)
            
            # 打者閾値
            print("\n🏏 打者成功閾値:")
            batter_thresholds = config['success_thresholds']['draft_success']['batter_thresholds']
            
            current_avg = batter_thresholds['min_batting_avg']
            new_avg = input(f"最小打率 (現在: {current_avg}): ").strip()
            if new_avg:
                batter_thresholds['min_batting_avg'] = float(new_avg)
            
            current_ab = batter_thresholds['min_at_bats']
            new_ab = input(f"最小打席数 (現在: {current_ab}): ").strip()
            if new_ab:
                batter_thresholds['min_at_bats'] = int(new_ab)
            
            # 設定を保存
            with open(self.analytics_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
            
            print("✅ 成功判定閾値を更新しました")
            
        except Exception as e:
            print(f"❌ 設定更新エラー: {str(e)}")
    
    def reset_to_defaults(self):
        """デフォルト設定にリセット"""
        print("\n🔄 デフォルト設定リセット")
        print("=" * 30)
        
        confirm = input("⚠️ 全ての設定をデフォルトに戻しますか？ (y/n): ").lower()
        if confirm != 'y':
            print("キャンセルしました")
            return
        
        try:
            # デフォルト設定を再作成
            os.system("python demo_improvements.py")
            print("✅ デフォルト設定にリセットしました")
            
        except Exception as e:
            print(f"❌ リセットエラー: {str(e)}")

def main():
    """メイン実行関数"""
    configurator = CollectionConfigurator()
    
    while True:
        print("\n🔧 Baseball Analytics - データ収集設定")
        print("=" * 50)
        print("1. 現在の設定を表示")
        print("2. スクレイピング速度設定")
        print("3. キャッシュ設定")
        print("4. 成功判定閾値設定")
        print("5. デフォルト設定にリセット")
        print("0. 終了")
        
        try:
            choice = input("\n選択 (0-5): ").strip()
            
            if choice == "0":
                print("設定を終了します")
                break
            elif choice == "1":
                configurator.show_current_settings()
            elif choice == "2":
                configurator.configure_scraping_speed()
            elif choice == "3":
                configurator.configure_cache_settings()
            elif choice == "4":
                configurator.configure_success_thresholds()
            elif choice == "5":
                configurator.reset_to_defaults()
            else:
                print("❌ 無効な選択です")
            
            input("\nEnterキーを押して続行...")
            
        except KeyboardInterrupt:
            print("\n⚠️ 設定を終了します")
            break
        except Exception as e:
            print(f"\n❌ エラーが発生しました: {str(e)}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())