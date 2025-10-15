#!/usr/bin/env python3
"""
データ収集専用実行スクリプト
Data Collection Runner

This script provides a standalone way to run data collection operations
with step-by-step execution and detailed progress reporting.
"""
import sys
import os
import logging
from datetime import datetime, timedelta
import argparse
from typing import List, Optional
import time

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('data_collection.log')
    ]
)
logger = logging.getLogger(__name__)

class DataCollectionRunner:
    """データ収集実行管理クラス"""
    
    def __init__(self):
        """Initialize data collection runner"""
        self.setup_database()
        self.collectors = {}
        self.results = {}
    
    def setup_database(self):
        """データベースセットアップ"""
        try:
            from database import init_db
            init_db()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {str(e)}")
            raise
    
    def initialize_collectors(self):
        """データコレクターを初期化"""
        try:
            from data_collector.draft_collector import DraftDataCollector
            from data_collector.pitcher_stats_collector import PitcherStatsCollector
            from data_collector.batter_stats_collector import BatterStatsCollector
            
            self.collectors = {
                'draft': DraftDataCollector(),
                'pitcher': PitcherStatsCollector(),
                'batter': BatterStatsCollector()
            }
            
            logger.info("All data collectors initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize collectors: {str(e)}")
            raise
    
    def collect_draft_data(self, years: List[int], interactive: bool = False) -> dict:
        """
        ドラフトデータ収集
        
        Args:
            years: 収集対象年度のリスト
            interactive: インタラクティブモード
            
        Returns:
            収集結果辞書
        """
        print("\n" + "="*60)
        print("📋 ドラフトデータ収集開始")
        print("="*60)
        
        if 'draft' not in self.collectors:
            self.initialize_collectors()
        
        draft_collector = self.collectors['draft']
        results = {
            'total_years': len(years),
            'successful_years': 0,
            'failed_years': 0,
            'total_records': 0,
            'year_results': {}
        }
        
        for i, year in enumerate(years, 1):
            print(f"\n📅 年度 {year} を処理中 ({i}/{len(years)})")
            
            if interactive:
                response = input(f"年度 {year} のデータを収集しますか？ (y/n/q): ").lower()
                if response == 'q':
                    print("ユーザーによって中断されました")
                    break
                elif response == 'n':
                    print(f"年度 {year} をスキップしました")
                    continue
            
            try:
                print(f"  🔍 {year}年のドラフトデータを取得中...")
                start_time = time.time()
                
                year_data = draft_collector.collect_draft_data(year)
                
                elapsed_time = time.time() - start_time
                record_count = len(year_data) if not year_data.empty else 0
                
                results['year_results'][year] = {
                    'success': True,
                    'records': record_count,
                    'elapsed_time': elapsed_time
                }
                results['successful_years'] += 1
                results['total_records'] += record_count
                
                print(f"  ✅ 完了: {record_count}件のレコードを取得 ({elapsed_time:.2f}秒)")
                
                # データベースに保存
                if not year_data.empty:
                    self._save_draft_data_to_db(year_data, year)
                    print(f"  💾 データベースに保存完了")
                
                # レート制限のための待機
                if i < len(years):
                    print(f"  ⏳ レート制限のため2秒待機...")
                    time.sleep(2)
                
            except Exception as e:
                logger.error(f"Failed to collect draft data for year {year}: {str(e)}")
                results['year_results'][year] = {
                    'success': False,
                    'error': str(e),
                    'elapsed_time': 0
                }
                results['failed_years'] += 1
                print(f"  ❌ エラー: {str(e)}")
        
        self._print_draft_summary(results)
        return results
    
    def collect_player_stats(self, player_ids: List[str], years: List[int], 
                           stat_type: str = 'both', interactive: bool = False) -> dict:
        """
        選手成績データ収集
        
        Args:
            player_ids: 選手IDのリスト
            years: 収集対象年度のリスト
            stat_type: 成績タイプ ('pitcher', 'batter', 'both')
            interactive: インタラクティブモード
            
        Returns:
            収集結果辞書
        """
        print("\n" + "="*60)
        print(f"📊 選手成績データ収集開始 (タイプ: {stat_type})")
        print("="*60)
        
        if not self.collectors:
            self.initialize_collectors()
        
        results = {
            'total_players': len(player_ids),
            'total_years': len(years),
            'successful_collections': 0,
            'failed_collections': 0,
            'player_results': {}
        }
        
        collectors_to_use = []
        if stat_type in ['pitcher', 'both']:
            collectors_to_use.append(('pitcher', self.collectors['pitcher']))
        if stat_type in ['batter', 'both']:
            collectors_to_use.append(('batter', self.collectors['batter']))
        
        total_operations = len(player_ids) * len(years) * len(collectors_to_use)
        current_operation = 0
        
        for player_id in player_ids:
            print(f"\n👤 選手 {player_id} の成績を収集中...")
            
            if interactive:
                response = input(f"選手 {player_id} のデータを収集しますか？ (y/n/q): ").lower()
                if response == 'q':
                    print("ユーザーによって中断されました")
                    break
                elif response == 'n':
                    print(f"選手 {player_id} をスキップしました")
                    continue
            
            results['player_results'][player_id] = {}
            
            for year in years:
                results['player_results'][player_id][year] = {}
                
                for collector_type, collector in collectors_to_use:
                    current_operation += 1
                    progress = (current_operation / total_operations) * 100
                    
                    print(f"  📈 {collector_type}成績 {year}年 を取得中... ({progress:.1f}%)")
                    
                    try:
                        start_time = time.time()
                        
                        if collector_type == 'pitcher':
                            stats_data = collector.collect_pitcher_stats(player_id, year)
                        else:
                            stats_data = collector.collect_batter_stats(player_id, year)
                        
                        elapsed_time = time.time() - start_time
                        record_count = len(stats_data) if not stats_data.empty else 0
                        
                        results['player_results'][player_id][year][collector_type] = {
                            'success': True,
                            'records': record_count,
                            'elapsed_time': elapsed_time
                        }
                        results['successful_collections'] += 1
                        
                        print(f"    ✅ {collector_type}: {record_count}件 ({elapsed_time:.2f}秒)")
                        
                        # データベースに保存
                        if not stats_data.empty:
                            self._save_stats_data_to_db(stats_data, collector_type, player_id, year)
                        
                        # レート制限
                        time.sleep(1)
                        
                    except Exception as e:
                        logger.error(f"Failed to collect {collector_type} stats for {player_id} in {year}: {str(e)}")
                        results['player_results'][player_id][year][collector_type] = {
                            'success': False,
                            'error': str(e),
                            'elapsed_time': 0
                        }
                        results['failed_collections'] += 1
                        print(f"    ❌ {collector_type}: {str(e)}")
        
        self._print_stats_summary(results)
        return results
    
    def collect_team_data(self, teams: List[str], years: List[int], interactive: bool = False) -> dict:
        """
        チーム別データ収集
        
        Args:
            teams: チーム名のリスト
            years: 収集対象年度のリスト
            interactive: インタラクティブモード
            
        Returns:
            収集結果辞書
        """
        print("\n" + "="*60)
        print("🏟️ チーム別データ収集開始")
        print("="*60)
        
        if not self.collectors:
            self.initialize_collectors()
        
        results = {
            'total_teams': len(teams),
            'total_years': len(years),
            'successful_collections': 0,
            'failed_collections': 0,
            'team_results': {}
        }
        
        for team in teams:
            print(f"\n🏟️ チーム {team} のデータを収集中...")
            
            if interactive:
                response = input(f"チーム {team} のデータを収集しますか？ (y/n/q): ").lower()
                if response == 'q':
                    print("ユーザーによって中断されました")
                    break
                elif response == 'n':
                    print(f"チーム {team} をスキップしました")
                    continue
            
            results['team_results'][team] = {}
            
            for year in years:
                print(f"  📅 {year}年のデータを取得中...")
                
                try:
                    start_time = time.time()
                    
                    # チーム別投手成績
                    pitcher_data = self.collectors['pitcher'].collect_team_pitcher_stats(team, year)
                    
                    # チーム別打者成績  
                    batter_data = self.collectors['batter'].collect_team_batter_stats(team, year)
                    
                    elapsed_time = time.time() - start_time
                    pitcher_count = len(pitcher_data) if not pitcher_data.empty else 0
                    batter_count = len(batter_data) if not batter_data.empty else 0
                    
                    results['team_results'][team][year] = {
                        'success': True,
                        'pitcher_records': pitcher_count,
                        'batter_records': batter_count,
                        'elapsed_time': elapsed_time
                    }
                    results['successful_collections'] += 1
                    
                    print(f"    ✅ 投手: {pitcher_count}件, 打者: {batter_count}件 ({elapsed_time:.2f}秒)")
                    
                    # データベースに保存
                    if not pitcher_data.empty:
                        self._save_stats_data_to_db(pitcher_data, 'pitcher', None, year)
                    if not batter_data.empty:
                        self._save_stats_data_to_db(batter_data, 'batter', None, year)
                    
                    time.sleep(2)  # レート制限
                    
                except Exception as e:
                    logger.error(f"Failed to collect team data for {team} in {year}: {str(e)}")
                    results['team_results'][team][year] = {
                        'success': False,
                        'error': str(e),
                        'elapsed_time': 0
                    }
                    results['failed_collections'] += 1
                    print(f"    ❌ エラー: {str(e)}")
        
        self._print_team_summary(results)
        return results
    
    def _save_draft_data_to_db(self, data, year):
        """ドラフトデータをデータベースに保存"""
        try:
            from database import get_db_session
            from models import DraftPick
            
            with get_db_session() as session:
                for _, row in data.iterrows():
                    draft_pick = DraftPick(
                        id=f"{year}_{row.get('round', 0)}_{row.get('pick_number', 0)}",
                        year=year,
                        round=row.get('round'),
                        pick_number=row.get('pick_number'),
                        player_name=row.get('player_name'),
                        team=row.get('team'),
                        position=row.get('position'),
                        high_school=row.get('high_school'),
                        university=row.get('university')
                    )
                    session.merge(draft_pick)
                session.commit()
                
        except Exception as e:
            logger.error(f"Failed to save draft data to database: {str(e)}")
    
    def _save_stats_data_to_db(self, data, stat_type, player_id, year):
        """成績データをデータベースに保存"""
        try:
            from database import get_db_session
            from models import PitcherStats, BatterStats
            
            with get_db_session() as session:
                for _, row in data.iterrows():
                    if stat_type == 'pitcher':
                        stats = PitcherStats(
                            id=f"{row.get('player_id', player_id)}_{year}",
                            player_id=row.get('player_id', player_id),
                            year=year,
                            team=row.get('team'),
                            games=row.get('games'),
                            wins=row.get('wins'),
                            losses=row.get('losses'),
                            era=row.get('era'),
                            innings_pitched=row.get('innings_pitched'),
                            strikeouts=row.get('strikeouts')
                        )
                    else:
                        stats = BatterStats(
                            id=f"{row.get('player_id', player_id)}_{year}",
                            player_id=row.get('player_id', player_id),
                            year=year,
                            team=row.get('team'),
                            games=row.get('games'),
                            at_bats=row.get('at_bats'),
                            hits=row.get('hits'),
                            batting_average=row.get('batting_average'),
                            home_runs=row.get('home_runs'),
                            rbis=row.get('rbis')
                        )
                    
                    session.merge(stats)
                session.commit()
                
        except Exception as e:
            logger.error(f"Failed to save {stat_type} stats to database: {str(e)}")
    
    def _print_draft_summary(self, results):
        """ドラフト収集結果サマリー表示"""
        print("\n" + "="*60)
        print("📋 ドラフトデータ収集結果サマリー")
        print("="*60)
        print(f"対象年度数: {results['total_years']}")
        print(f"成功: {results['successful_years']}")
        print(f"失敗: {results['failed_years']}")
        print(f"総レコード数: {results['total_records']}")
        print(f"成功率: {(results['successful_years']/results['total_years']*100):.1f}%")
    
    def _print_stats_summary(self, results):
        """成績収集結果サマリー表示"""
        print("\n" + "="*60)
        print("📊 選手成績データ収集結果サマリー")
        print("="*60)
        print(f"対象選手数: {results['total_players']}")
        print(f"対象年度数: {results['total_years']}")
        print(f"成功: {results['successful_collections']}")
        print(f"失敗: {results['failed_collections']}")
        total = results['successful_collections'] + results['failed_collections']
        if total > 0:
            print(f"成功率: {(results['successful_collections']/total*100):.1f}%")
    
    def _print_team_summary(self, results):
        """チーム収集結果サマリー表示"""
        print("\n" + "="*60)
        print("🏟️ チーム別データ収集結果サマリー")
        print("="*60)
        print(f"対象チーム数: {results['total_teams']}")
        print(f"対象年度数: {results['total_years']}")
        print(f"成功: {results['successful_collections']}")
        print(f"失敗: {results['failed_collections']}")
        total = results['successful_collections'] + results['failed_collections']
        if total > 0:
            print(f"成功率: {(results['successful_collections']/total*100):.1f}%")

def main():
    """メイン実行関数"""
    parser = argparse.ArgumentParser(description='Baseball Analytics Data Collection Runner')
    
    # サブコマンド
    subparsers = parser.add_subparsers(dest='command', help='収集コマンド')
    
    # ドラフトデータ収集
    draft_parser = subparsers.add_parser('draft', help='ドラフトデータ収集')
    draft_parser.add_argument('--years', nargs='+', type=int, 
                             help='収集対象年度 (例: --years 2020 2021 2022)')
    draft_parser.add_argument('--start-year', type=int, help='開始年度')
    draft_parser.add_argument('--end-year', type=int, help='終了年度')
    draft_parser.add_argument('--interactive', '-i', action='store_true', 
                             help='インタラクティブモード')
    
    # 選手成績収集
    stats_parser = subparsers.add_parser('stats', help='選手成績データ収集')
    stats_parser.add_argument('--players', nargs='+', required=True,
                             help='選手ID (例: --players player001 player002)')
    stats_parser.add_argument('--years', nargs='+', type=int, required=True,
                             help='収集対象年度')
    stats_parser.add_argument('--type', choices=['pitcher', 'batter', 'both'], 
                             default='both', help='成績タイプ')
    stats_parser.add_argument('--interactive', '-i', action='store_true',
                             help='インタラクティブモード')
    
    # チーム別データ収集
    team_parser = subparsers.add_parser('team', help='チーム別データ収集')
    team_parser.add_argument('--teams', nargs='+', required=True,
                            help='チーム名 (例: --teams 巨人 ヤクルト)')
    team_parser.add_argument('--years', nargs='+', type=int, required=True,
                            help='収集対象年度')
    team_parser.add_argument('--interactive', '-i', action='store_true',
                            help='インタラクティブモード')
    
    # 全データ収集
    all_parser = subparsers.add_parser('all', help='全データ収集')
    all_parser.add_argument('--years', nargs='+', type=int, required=True,
                           help='収集対象年度')
    all_parser.add_argument('--interactive', '-i', action='store_true',
                           help='インタラクティブモード')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        runner = DataCollectionRunner()
        
        if args.command == 'draft':
            # 年度リスト決定
            if args.years:
                years = args.years
            elif args.start_year and args.end_year:
                years = list(range(args.start_year, args.end_year + 1))
            else:
                # デフォルト: 最近5年
                current_year = datetime.now().year
                years = list(range(current_year - 4, current_year + 1))
            
            runner.collect_draft_data(years, args.interactive)
            
        elif args.command == 'stats':
            runner.collect_player_stats(args.players, args.years, args.type, args.interactive)
            
        elif args.command == 'team':
            runner.collect_team_data(args.teams, args.years, args.interactive)
            
        elif args.command == 'all':
            # 全データ収集
            print("🚀 全データ収集を開始します...")
            
            # ドラフトデータ
            runner.collect_draft_data(args.years, args.interactive)
            
            # 主要チームのデータ
            major_teams = ['巨人', 'ヤクルト', '阪神', '中日', '広島', 'DeNA',
                          'ソフトバンク', '日本ハム', 'ロッテ', '西武', 'オリックス', '楽天']
            runner.collect_team_data(major_teams, args.years, args.interactive)
        
        print("\n🎉 データ収集が完了しました！")
        return 0
        
    except KeyboardInterrupt:
        print("\n⚠️ ユーザーによって中断されました")
        return 1
    except Exception as e:
        logger.error(f"Data collection failed: {str(e)}")
        print(f"\n❌ エラーが発生しました: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())