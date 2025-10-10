"""
ドラフト成功率分析エンジン

このモジュールは、ドラフト指名データと選手成績データを分析し、
指名順位別成功率や球団別ドラフト成績を計算する機能を提供します。
"""

import pandas as pd
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from models import DraftPick, Player, PitcherStats, BatterStats
import logging

logger = logging.getLogger(__name__)

class DraftSuccessAnalyzer:
    """ドラフト成功率分析クラス
    
    ドラフト指名データと選手成績データを基に、様々な観点から
    ドラフトの成功率を分析する機能を提供します。
    """
    
    def __init__(self, db_session: Session):
        """
        Args:
            db_session: データベースセッション
        """
        self.db_session = db_session
        self.success_thresholds = {
            'war_excellent': 20.0,  # 優秀な選手のWAR閾値
            'war_good': 10.0,       # 良い選手のWAR閾値
            'war_average': 5.0,     # 平均的な選手のWAR閾値
            'min_seasons': 3,       # 最低プレイ年数
            'min_games': 50         # 年間最低試合数
        }
    
    def calculate_success_rate_by_round(self, year: int) -> pd.DataFrame:
        """指名順位別成功率を計算
        
        Args:
            year: 分析対象のドラフト年
            
        Returns:
            指名順位別の成功率データフレーム
        """
        try:
            # ドラフト指名データを取得
            draft_picks = self.db_session.query(DraftPick).filter(
                DraftPick.year == year
            ).all()
            
            if not draft_picks:
                logger.warning(f"No draft picks found for year {year}")
                return pd.DataFrame()
            
            results = []
            
            for pick in draft_picks:
                player_success = self._evaluate_player_success(pick.id)
                
                results.append({
                    'year': year,
                    'round': pick.round,
                    'pick_number': pick.pick_number,
                    'player_name': pick.player_name,
                    'team': pick.team,
                    'position': pick.position,
                    'career_war': player_success['career_war'],
                    'total_seasons': player_success['total_seasons'],
                    'success_level': player_success['success_level'],
                    'is_successful': player_success['is_successful']
                })
            
            df = pd.DataFrame(results)
            
            # 指名順位別の成功率を集計
            round_summary = df.groupby('round').agg({
                'is_successful': ['count', 'sum', 'mean'],
                'career_war': ['mean', 'median', 'max'],
                'total_seasons': 'mean'
            }).round(3)
            
            # カラム名を平坦化
            round_summary.columns = [
                'total_picks', 'successful_picks', 'success_rate',
                'avg_war', 'median_war', 'max_war', 'avg_seasons'
            ]
            
            round_summary = round_summary.reset_index()
            
            logger.info(f"Calculated success rates for {len(draft_picks)} picks in {year}")
            return round_summary
            
        except Exception as e:
            logger.error(f"Error calculating success rate by round for year {year}: {e}")
            raise
    
    def analyze_team_draft_performance(self, team: str, years: List[int]) -> Dict:
        """球団別ドラフト成績を分析
        
        Args:
            team: 分析対象の球団名
            years: 分析対象年度のリスト
            
        Returns:
            球団のドラフト成績分析結果
        """
        try:
            # 指定期間の球団ドラフト指名を取得
            draft_picks = self.db_session.query(DraftPick).filter(
                and_(
                    DraftPick.team == team,
                    DraftPick.year.in_(years)
                )
            ).all()
            
            if not draft_picks:
                logger.warning(f"No draft picks found for team {team} in years {years}")
                return {}
            
            # 各選手の成功度を評価
            player_evaluations = []
            for pick in draft_picks:
                evaluation = self._evaluate_player_success(pick.id)
                evaluation.update({
                    'year': pick.year,
                    'round': pick.round,
                    'pick_number': pick.pick_number,
                    'player_name': pick.player_name,
                    'position': pick.position
                })
                player_evaluations.append(evaluation)
            
            df = pd.DataFrame(player_evaluations)
            
            # 球団成績サマリーを計算
            total_picks = len(df)
            successful_picks = df['is_successful'].sum()
            success_rate = successful_picks / total_picks if total_picks > 0 else 0
            
            # 指名順位別成功率
            round_performance = df.groupby('round').agg({
                'is_successful': ['count', 'sum', 'mean'],
                'career_war': 'mean'
            }).round(3)
            
            # 年度別成功率
            yearly_performance = df.groupby('year').agg({
                'is_successful': ['count', 'sum', 'mean'],
                'career_war': 'mean'
            }).round(3)
            
            # トップ選手（WAR上位5名）
            top_players = df.nlargest(5, 'career_war')[
                ['player_name', 'year', 'round', 'career_war', 'success_level']
            ].to_dict('records')
            
            result = {
                'team': team,
                'analysis_period': f"{min(years)}-{max(years)}",
                'total_picks': total_picks,
                'successful_picks': successful_picks,
                'overall_success_rate': round(success_rate, 3),
                'average_war': round(df['career_war'].mean(), 2),
                'median_war': round(df['career_war'].median(), 2),
                'total_war_produced': round(df['career_war'].sum(), 1),
                'round_performance': round_performance.to_dict(),
                'yearly_performance': yearly_performance.to_dict(),
                'top_players': top_players,
                'success_distribution': df['success_level'].value_counts().to_dict()
            }
            
            logger.info(f"Analyzed draft performance for {team}: {total_picks} picks, {success_rate:.1%} success rate")
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing team draft performance for {team}: {e}")
            raise
    
    def compare_draft_classes(self, years: List[int]) -> pd.DataFrame:
        """年度別ドラフトクラスを比較
        
        Args:
            years: 比較対象年度のリスト
            
        Returns:
            年度別ドラフトクラス比較データフレーム
        """
        try:
            results = []
            
            for year in years:
                # 年度別の成功率を計算
                year_picks = self.db_session.query(DraftPick).filter(
                    DraftPick.year == year
                ).all()
                
                if not year_picks:
                    continue
                
                # 各選手の成功度を評価
                evaluations = []
                for pick in year_picks:
                    evaluation = self._evaluate_player_success(pick.id)
                    evaluations.append(evaluation)
                
                df_year = pd.DataFrame(evaluations)
                
                # 年度サマリーを計算
                total_picks = len(df_year)
                successful_picks = df_year['is_successful'].sum()
                success_rate = successful_picks / total_picks if total_picks > 0 else 0
                
                results.append({
                    'year': year,
                    'total_picks': total_picks,
                    'successful_picks': successful_picks,
                    'success_rate': round(success_rate, 3),
                    'average_war': round(df_year['career_war'].mean(), 2),
                    'median_war': round(df_year['career_war'].median(), 2),
                    'max_war': round(df_year['career_war'].max(), 2),
                    'total_war_produced': round(df_year['career_war'].sum(), 1),
                    'excellent_players': (df_year['career_war'] >= self.success_thresholds['war_excellent']).sum(),
                    'good_players': (df_year['career_war'] >= self.success_thresholds['war_good']).sum(),
                    'average_career_length': round(df_year['total_seasons'].mean(), 1)
                })
            
            comparison_df = pd.DataFrame(results)
            
            if not comparison_df.empty:
                # ランキングを追加
                comparison_df['success_rate_rank'] = comparison_df['success_rate'].rank(ascending=False)
                comparison_df['total_war_rank'] = comparison_df['total_war_produced'].rank(ascending=False)
                comparison_df['avg_war_rank'] = comparison_df['average_war'].rank(ascending=False)
            
            logger.info(f"Compared draft classes for {len(years)} years")
            return comparison_df
            
        except Exception as e:
            logger.error(f"Error comparing draft classes: {e}")
            raise
    
    def _evaluate_player_success(self, draft_pick_id: str) -> Dict:
        """選手の成功度を評価
        
        Args:
            draft_pick_id: ドラフト指名ID
            
        Returns:
            選手の成功度評価結果
        """
        try:
            # ドラフト指名から選手を取得
            draft_pick = self.db_session.query(DraftPick).filter(
                DraftPick.id == draft_pick_id
            ).first()
            
            if not draft_pick or not draft_pick.player:
                return {
                    'career_war': 0.0,
                    'total_seasons': 0,
                    'success_level': 'no_career',
                    'is_successful': False
                }
            
            player = draft_pick.player
            
            # 投手・打者成績を取得
            pitcher_stats = self.db_session.query(PitcherStats).filter(
                PitcherStats.player_id == player.id
            ).all()
            
            batter_stats = self.db_session.query(BatterStats).filter(
                BatterStats.player_id == player.id
            ).all()
            
            # キャリアWARを計算
            career_war = 0.0
            total_seasons = 0
            
            # 投手成績からWARを集計
            if pitcher_stats:
                career_war += sum(float(stat.war or 0) for stat in pitcher_stats)
                # 有効なシーズン数をカウント（最低試合数以上）
                valid_seasons = [stat for stat in pitcher_stats 
                               if (stat.games or 0) >= self.success_thresholds['min_games']]
                total_seasons = len(valid_seasons)
            
            # 打者成績からWARを集計
            if batter_stats:
                career_war += sum(float(stat.war or 0) for stat in batter_stats)
                # 有効なシーズン数をカウント
                valid_seasons = [stat for stat in batter_stats 
                               if (stat.games or 0) >= self.success_thresholds['min_games']]
                total_seasons = max(total_seasons, len(valid_seasons))
            
            # 成功レベルを判定
            success_level = self._determine_success_level(career_war, total_seasons)
            is_successful = success_level in ['excellent', 'good', 'average']
            
            return {
                'career_war': round(career_war, 1),
                'total_seasons': total_seasons,
                'success_level': success_level,
                'is_successful': is_successful
            }
            
        except Exception as e:
            logger.error(f"Error evaluating player success for draft pick {draft_pick_id}: {e}")
            return {
                'career_war': 0.0,
                'total_seasons': 0,
                'success_level': 'error',
                'is_successful': False
            }
    
    def _determine_success_level(self, career_war: float, total_seasons: int) -> str:
        """選手の成功レベルを判定
        
        Args:
            career_war: キャリアWAR
            total_seasons: プレイ年数
            
        Returns:
            成功レベル ('excellent', 'good', 'average', 'below_average', 'bust')
        """
        # 最低プレイ年数に満たない場合
        if total_seasons < self.success_thresholds['min_seasons']:
            return 'bust'
        
        # WAR値による判定
        if career_war >= self.success_thresholds['war_excellent']:
            return 'excellent'
        elif career_war >= self.success_thresholds['war_good']:
            return 'good'
        elif career_war >= self.success_thresholds['war_average']:
            return 'average'
        elif career_war > 0:
            return 'below_average'
        else:
            return 'bust'
    
    def get_success_rate_by_position(self, years: List[int]) -> pd.DataFrame:
        """ポジション別成功率を取得
        
        Args:
            years: 分析対象年度のリスト
            
        Returns:
            ポジション別成功率データフレーム
        """
        try:
            # 指定年度のドラフト指名を取得
            draft_picks = self.db_session.query(DraftPick).filter(
                DraftPick.year.in_(years)
            ).all()
            
            if not draft_picks:
                return pd.DataFrame()
            
            results = []
            
            for pick in draft_picks:
                if not pick.position:
                    continue
                    
                evaluation = self._evaluate_player_success(pick.id)
                results.append({
                    'position': pick.position,
                    'career_war': evaluation['career_war'],
                    'is_successful': evaluation['is_successful'],
                    'success_level': evaluation['success_level']
                })
            
            df = pd.DataFrame(results)
            
            if df.empty:
                return df
            
            # ポジション別集計
            position_summary = df.groupby('position').agg({
                'is_successful': ['count', 'sum', 'mean'],
                'career_war': ['mean', 'median', 'max']
            }).round(3)
            
            position_summary.columns = [
                'total_picks', 'successful_picks', 'success_rate',
                'avg_war', 'median_war', 'max_war'
            ]
            
            position_summary = position_summary.reset_index()
            position_summary = position_summary.sort_values('success_rate', ascending=False)
            
            logger.info(f"Calculated position success rates for {len(years)} years")
            return position_summary
            
        except Exception as e:
            logger.error(f"Error calculating position success rates: {e}")
            raise