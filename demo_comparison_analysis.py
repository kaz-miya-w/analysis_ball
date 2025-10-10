#!/usr/bin/env python3
"""
比較分析機能のデモンストレーション

ComparisonAnalyzerクラスの各機能を実際のデータで実行するデモスクリプトです。
"""

import sys
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from analytics.comparison_analyzer import ComparisonAnalyzer
from database import get_db_session
import pandas as pd

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def demo_draft_class_comparison():
    """年度別ドラフトクラス比較のデモ"""
    print("\n" + "="*60)
    print("年度別ドラフトクラス比較分析デモ")
    print("="*60)
    
    try:
        with get_db_session() as session:
            analyzer = ComparisonAnalyzer(session)
            
            # 2018-2020年のドラフトクラスを比較
            years = [2018, 2019, 2020]
            result = analyzer.compare_draft_classes_by_year(years)
            
            if not result.empty:
                print(f"\n{len(years)}年間のドラフトクラス比較結果:")
                print("-" * 50)
                
                # 主要な統計を表示
                display_columns = [
                    'year', 'total_picks', 'success_rate', 
                    'total_war_produced', 'star_players_count', 'overall_rank'
                ]
                
                for _, row in result.iterrows():
                    print(f"年度: {int(row['year'])}")
                    print(f"  指名数: {int(row['total_picks'])}")
                    print(f"  成功率: {row['success_rate']:.1%}")
                    print(f"  総WAR: {row['total_war_produced']:.1f}")
                    print(f"  スター選手数: {int(row['star_players_count'])}")
                    print(f"  総合順位: {int(row['overall_rank'])}")
                    print()
                
                # 最も成功したドラフトクラス
                best_class = result.loc[result['overall_score'].idxmax()]
                print(f"最も成功したドラフトクラス: {int(best_class['year'])}年")
                print(f"  総合スコア: {best_class['overall_score']:.3f}")
                
            else:
                print("比較対象のデータが見つかりませんでした。")
                
    except Exception as e:
        logger.error(f"ドラフトクラス比較でエラーが発生: {e}")


def demo_position_analysis():
    """ポジション別成功率分析のデモ"""
    print("\n" + "="*60)
    print("ポジション別成功率分析デモ")
    print("="*60)
    
    try:
        with get_db_session() as session:
            analyzer = ComparisonAnalyzer(session)
            
            # 2018-2020年のポジション別分析
            years = [2018, 2019, 2020]
            result = analyzer.analyze_position_success_rates(years)
            
            if not result.empty:
                print(f"\n{len(years)}年間のポジション別成功率:")
                print("-" * 50)
                
                for _, row in result.iterrows():
                    sample_note = "✓" if row['sufficient_sample'] else "⚠"
                    print(f"{row['position']} {sample_note}")
                    print(f"  指名数: {int(row['total_picks'])}")
                    print(f"  成功率: {row['success_rate']:.1%}")
                    print(f"  平均WAR: {row['avg_war']:.2f}")
                    print(f"  スター選手数: {int(row['star_players'])}")
                    print(f"  順位: {int(row['success_rate_rank'])}")
                    print()
                
                print("注: ✓=十分なサンプル数, ⚠=サンプル数不足")
                
                # 最も成功率の高いポジション
                if len(result) > 0:
                    best_position = result.iloc[0]  # 成功率でソート済み
                    print(f"\n最も成功率の高いポジション: {best_position['position']}")
                    print(f"  成功率: {best_position['success_rate']:.1%}")
                
            else:
                print("分析対象のデータが見つかりませんでした。")
                
    except Exception as e:
        logger.error(f"ポジション分析でエラーが発生: {e}")


def demo_team_comparison():
    """球団間ドラフト成績比較のデモ"""
    print("\n" + "="*60)
    print("球団間ドラフト成績比較デモ")
    print("="*60)
    
    try:
        with get_db_session() as session:
            analyzer = ComparisonAnalyzer(session)
            
            # 主要球団の比較（実際のデータに合わせて調整）
            teams = ["巨人", "阪神", "中日", "広島", "ヤクルト", "DeNA"]
            years = [2018, 2019, 2020]
            
            result = analyzer.compare_teams_draft_performance(teams, years)
            
            if not result.empty:
                print(f"\n{len(teams)}球団の{len(years)}年間ドラフト成績比較:")
                print("-" * 50)
                
                for _, row in result.iterrows():
                    print(f"{row['team']} (グレード: {row['overall_grade']})")
                    print(f"  総合成功率: {row['overall_success_rate']:.1%}")
                    print(f"  ドラフト効率: {row['draft_efficiency']:.2f}")
                    print(f"  1巡目成功率: {row.get('first_round_success_rate', 0):.1%}")
                    print(f"  後半順位成功率: {row.get('late_round_success_rate', 0):.1%}")
                    print(f"  総合順位: {int(row['overall_rank'])}")
                    print()
                
                # 最も優秀な球団
                best_team = result.iloc[0]  # 成功率でソート済み
                print(f"最も優秀な球団: {best_team['team']}")
                print(f"  グレード: {best_team['overall_grade']}")
                
            else:
                print("比較対象のデータが見つかりませんでした。")
                
    except Exception as e:
        logger.error(f"球団比較でエラーが発生: {e}")


def demo_round_efficiency():
    """ドラフト順位別効率性分析のデモ"""
    print("\n" + "="*60)
    print("ドラフト順位別効率性分析デモ")
    print("="*60)
    
    try:
        with get_db_session() as session:
            analyzer = ComparisonAnalyzer(session)
            
            # 2018-2020年の順位別効率性分析
            years = [2018, 2019, 2020]
            result = analyzer.analyze_draft_round_efficiency(years)
            
            if not result.empty:
                print(f"\n{len(years)}年間の順位別効率性分析:")
                print("-" * 50)
                
                for _, row in result.iterrows():
                    efficiency_status = "◎" if row['efficiency_score'] > 1.0 else "○" if row['efficiency_score'] > 0.8 else "△"
                    print(f"{int(row['round'])}巡目 {efficiency_status}")
                    print(f"  指名数: {int(row['total_picks'])}")
                    print(f"  実際成功率: {row['success_rate']:.1%}")
                    print(f"  期待成功率: {row['expected_success_rate']:.1%}")
                    print(f"  効率性スコア: {row['efficiency_score']:.2f}")
                    print(f"  平均WAR: {row['avg_war']:.2f}")
                    print()
                
                print("注: ◎=期待以上, ○=期待通り, △=期待以下")
                
                # 最も効率的な順位
                if len(result) > 0:
                    best_round = result.loc[result['efficiency_score'].idxmax()]
                    print(f"\n最も効率的な順位: {int(best_round['round'])}巡目")
                    print(f"  効率性スコア: {best_round['efficiency_score']:.2f}")
                
            else:
                print("分析対象のデータが見つかりませんでした。")
                
    except Exception as e:
        logger.error(f"順位別効率性分析でエラーが発生: {e}")


def main():
    """メイン実行関数"""
    print("比較分析機能デモンストレーション")
    print("=" * 60)
    
    try:
        # 各分析機能のデモを実行
        demo_draft_class_comparison()
        demo_position_analysis()
        demo_team_comparison()
        demo_round_efficiency()
        
        print("\n" + "="*60)
        print("比較分析デモが完了しました。")
        print("="*60)
        
    except Exception as e:
        logger.error(f"デモ実行中にエラーが発生: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()