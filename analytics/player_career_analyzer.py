"""
選手キャリア評価分析エンジン

このモジュールは、選手の個別キャリアを詳細に分析し、
WAR値による評価やキャリア軌道の分析機能を提供します。
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from models import DraftPick, Player, PitcherStats, BatterStats
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)

class PlayerCareerAnalyzer:
    """選手キャリア分析クラス
    
    個別選手のキャリアを詳細に分析し、WAR値による評価、
    キャリア軌道分析、ピーク期間の特定などを行います。
    """
    
    def __init__(self, db_session: Session):
        """
        Args:
            db_session: データベースセッション
        """
        self.db_session = db_session
        self.war_thresholds = {
            'mvp_level': 8.0,      # MVP級の年間WAR
            'all_star': 5.0,       # オールスター級
            'above_average': 3.0,   # 平均以上
            'average': 2.0,        # 平均的
            'replacement': 0.0     # 代替可能レベル
        }
        self.career_phases = {
            'rookie': (1, 2),      # ルーキー期
            'development': (3, 5),  # 成長期
            'prime': (6, 10),      # 全盛期
            'veteran': (11, 15),   # ベテラン期
            'decline': (16, 20)    # 衰退期
        }
    
    def calculate_career_war(self, player_id: str) -> float:
        """選手のキャリアWARを計算
        
        Args:
            player_id: 選手ID
            
        Returns:
            キャリア通算WAR
        """
        try:
            # 投手成績からWARを取得
            pitcher_war = self.db_session.query(
                func.sum(PitcherStats.war)
            ).filter(
                PitcherStats.player_id == player_id
            ).scalar() or 0.0
            
            # 打者成績からWARを取得
            batter_war = self.db_session.query(
                func.sum(BatterStats.war)
            ).filter(
                BatterStats.player_id == player_id
            ).scalar() or 0.0
            
            total_war = float(pitcher_war) + float(batter_war)
            
            logger.debug(f"Calculated career WAR for player {player_id}: {total_war}")
            return round(total_war, 1)
            
        except Exception as e:
            logger.error(f"Error calculating career WAR for player {player_id}: {e}")
            return 0.0
    
    def get_peak_performance_years(self, player_id: str) -> List[Dict]:
        """選手のピーク期間を特定
        
        Args:
            player_id: 選手ID
            
        Returns:
            ピーク年度のリスト（WAR上位年度）
        """
        try:
            # 投手・打者成績を統合して年別WARを取得
            yearly_wars = []
            
            # 投手成績
            pitcher_stats = self.db_session.query(PitcherStats).filter(
                PitcherStats.player_id == player_id
            ).all()
            
            for stat in pitcher_stats:
                yearly_wars.append({
                    'year': stat.year,
                    'war': float(stat.war or 0),
                    'type': 'pitcher',
                    'games': stat.games or 0,
                    'team': stat.team
                })
            
            # 打者成績
            batter_stats = self.db_session.query(BatterStats).filter(
                BatterStats.player_id == player_id
            ).all()
            
            for stat in batter_stats:
                yearly_wars.append({
                    'year': stat.year,
                    'war': float(stat.war or 0),
                    'type': 'batter',
                    'games': stat.games or 0,
                    'team': stat.team
                })
            
            if not yearly_wars:
                return []
            
            # 年度別にWARを集計（投手・打者両方やる選手の場合）
            df = pd.DataFrame(yearly_wars)
            yearly_summary = df.groupby('year').agg({
                'war': 'sum',
                'games': 'sum',
                'team': 'first'
            }).reset_index()
            
            # WAR上位年度を特定（上位5年または3.0以上の年度）
            peak_years = yearly_summary[
                (yearly_summary['war'] >= self.war_thresholds['above_average']) |
                (yearly_summary['war'].rank(ascending=False) <= 5)
            ].sort_values('war', ascending=False)
            
            peak_list = []
            for _, row in peak_years.iterrows():
                peak_list.append({
                    'year': int(row['year']),
                    'war': round(row['war'], 1),
                    'games': int(row['games']),
                    'team': row['team'],
                    'performance_level': self._classify_war_performance(row['war'])
                })
            
            logger.info(f"Identified {len(peak_list)} peak years for player {player_id}")
            return peak_list
            
        except Exception as e:
            logger.error(f"Error getting peak performance years for player {player_id}: {e}")
            return []
    
    def analyze_career_trajectory(self, player_id: str) -> Dict:
        """選手のキャリア軌道を分析
        
        Args:
            player_id: 選手ID
            
        Returns:
            キャリア軌道分析結果
        """
        try:
            # 選手基本情報を取得
            player = self.db_session.query(Player).filter(
                Player.id == player_id
            ).first()
            
            if not player:
                logger.warning(f"Player not found: {player_id}")
                return {}
            
            # 年別成績データを取得
            yearly_data = self._get_yearly_performance_data(player_id)
            
            if not yearly_data:
                return {
                    'player_name': player.name,
                    'career_status': 'no_data',
                    'total_war': 0.0,
                    'career_length': 0,
                    'trajectory_analysis': {}
                }
            
            df = pd.DataFrame(yearly_data)
            df = df.sort_values('year')
            
            # キャリア基本統計
            career_stats = self._calculate_career_statistics(df)
            
            # キャリア段階別分析
            phase_analysis = self._analyze_career_phases(df, player.debut_date)
            
            # トレンド分析
            trend_analysis = self._analyze_performance_trends(df)
            
            # キャリアハイライト
            highlights = self._identify_career_highlights(df)
            
            result = {
                'player_name': player.name,
                'player_id': player_id,
                'draft_info': self._get_draft_info(player_id),
                'career_span': {
                    'debut_year': df['year'].min(),
                    'final_year': df['year'].max(),
                    'total_seasons': len(df)
                },
                'career_statistics': career_stats,
                'phase_analysis': phase_analysis,
                'trend_analysis': trend_analysis,
                'career_highlights': highlights,
                'overall_assessment': self._assess_overall_career(career_stats, phase_analysis)
            }
            
            logger.info(f"Analyzed career trajectory for {player.name}")
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing career trajectory for player {player_id}: {e}")
            raise
    
    def compare_players(self, player_ids: List[str]) -> pd.DataFrame:
        """複数選手のキャリアを比較
        
        Args:
            player_ids: 比較対象選手IDのリスト
            
        Returns:
            選手比較データフレーム
        """
        try:
            comparison_data = []
            
            for player_id in player_ids:
                player = self.db_session.query(Player).filter(
                    Player.id == player_id
                ).first()
                
                if not player:
                    continue
                
                # キャリア統計を取得
                career_war = self.calculate_career_war(player_id)
                peak_years = self.get_peak_performance_years(player_id)
                yearly_data = self._get_yearly_performance_data(player_id)
                
                # ドラフト情報を取得
                draft_info = self._get_draft_info(player_id)
                
                comparison_data.append({
                    'player_id': player_id,
                    'player_name': player.name,
                    'draft_year': draft_info.get('year'),
                    'draft_round': draft_info.get('round'),
                    'draft_team': draft_info.get('team'),
                    'position': player.primary_position,
                    'career_war': career_war,
                    'career_length': len(yearly_data) if yearly_data else 0,
                    'peak_war': max([p['war'] for p in peak_years]) if peak_years else 0,
                    'peak_years_count': len([p for p in peak_years if p['war'] >= self.war_thresholds['above_average']]),
                    'avg_annual_war': round(career_war / len(yearly_data), 2) if yearly_data else 0,
                    'war_per_season_rank': 0  # 後で計算
                })
            
            df = pd.DataFrame(comparison_data)
            
            if not df.empty:
                # ランキングを追加
                df['career_war_rank'] = df['career_war'].rank(ascending=False)
                df['peak_war_rank'] = df['peak_war'].rank(ascending=False)
                df['avg_war_rank'] = df['avg_annual_war'].rank(ascending=False)
                
                # 総合評価スコア（複数指標の加重平均）
                df['overall_score'] = (
                    df['career_war'] * 0.4 +
                    df['peak_war'] * 0.3 +
                    df['avg_annual_war'] * 0.2 +
                    df['peak_years_count'] * 0.1
                )
                df['overall_rank'] = df['overall_score'].rank(ascending=False)
            
            logger.info(f"Compared {len(player_ids)} players")
            return df
            
        except Exception as e:
            logger.error(f"Error comparing players: {e}")
            raise
    
    def _get_yearly_performance_data(self, player_id: str) -> List[Dict]:
        """選手の年別成績データを取得"""
        yearly_data = []
        
        # 投手成績
        pitcher_stats = self.db_session.query(PitcherStats).filter(
            PitcherStats.player_id == player_id
        ).order_by(PitcherStats.year).all()
        
        for stat in pitcher_stats:
            yearly_data.append({
                'year': stat.year,
                'war': float(stat.war or 0),
                'games': stat.games or 0,
                'team': stat.team,
                'type': 'pitcher',
                'era': float(stat.era or 0),
                'innings': float(stat.innings_pitched or 0),
                'wins': stat.wins or 0,
                'strikeouts': stat.strikeouts or 0
            })
        
        # 打者成績
        batter_stats = self.db_session.query(BatterStats).filter(
            BatterStats.player_id == player_id
        ).order_by(BatterStats.year).all()
        
        for stat in batter_stats:
            yearly_data.append({
                'year': stat.year,
                'war': float(stat.war or 0),
                'games': stat.games or 0,
                'team': stat.team,
                'type': 'batter',
                'avg': float(stat.batting_average or 0),
                'ops': float(stat.ops or 0),
                'home_runs': stat.home_runs or 0,
                'rbis': stat.rbis or 0
            })
        
        # 年度別に統合（投手・打者両方の場合）
        if yearly_data:
            df = pd.DataFrame(yearly_data)
            yearly_summary = df.groupby('year').agg({
                'war': 'sum',
                'games': 'sum',
                'team': 'first',
                'type': lambda x: '/'.join(x.unique())
            }).reset_index()
            
            return yearly_summary.to_dict('records')
        
        return []
    
    def _get_draft_info(self, player_id: str) -> Dict:
        """選手のドラフト情報を取得"""
        try:
            player = self.db_session.query(Player).filter(
                Player.id == player_id
            ).first()
            
            if player and player.draft_pick:
                return {
                    'year': player.draft_pick.year,
                    'round': player.draft_pick.round,
                    'pick_number': player.draft_pick.pick_number,
                    'team': player.draft_pick.team,
                    'position': player.draft_pick.position
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"Error getting draft info for player {player_id}: {e}")
            return {}
    
    def _calculate_career_statistics(self, df: pd.DataFrame) -> Dict:
        """キャリア統計を計算"""
        return {
            'total_war': round(df['war'].sum(), 1),
            'average_war': round(df['war'].mean(), 2),
            'peak_war': round(df['war'].max(), 1),
            'career_length': len(df),
            'total_games': int(df['games'].sum()),
            'average_games': round(df['games'].mean(), 1),
            'war_above_replacement': round((df['war'] > 0).sum() / len(df), 2),
            'consistency_score': round(1 - (df['war'].std() / df['war'].mean()), 2) if df['war'].mean() > 0 else 0
        }
    
    def _analyze_career_phases(self, df: pd.DataFrame, debut_date: Optional[date]) -> Dict:
        """キャリア段階別分析"""
        if debut_date is None:
            debut_year = df['year'].min()
        else:
            debut_year = debut_date.year
        
        df['career_year'] = df['year'] - debut_year + 1
        
        phase_stats = {}
        
        for phase_name, (start_year, end_year) in self.career_phases.items():
            phase_data = df[
                (df['career_year'] >= start_year) & 
                (df['career_year'] <= end_year)
            ]
            
            if not phase_data.empty:
                phase_stats[phase_name] = {
                    'seasons': len(phase_data),
                    'total_war': round(phase_data['war'].sum(), 1),
                    'average_war': round(phase_data['war'].mean(), 2),
                    'best_war': round(phase_data['war'].max(), 1),
                    'games_played': int(phase_data['games'].sum())
                }
            else:
                phase_stats[phase_name] = {
                    'seasons': 0,
                    'total_war': 0.0,
                    'average_war': 0.0,
                    'best_war': 0.0,
                    'games_played': 0
                }
        
        return phase_stats
    
    def _analyze_performance_trends(self, df: pd.DataFrame) -> Dict:
        """パフォーマンストレンド分析"""
        if len(df) < 3:
            return {'trend': 'insufficient_data'}
        
        # 線形回帰でトレンドを分析
        years = df['year'].values
        wars = df['war'].values
        
        # 正規化した年数を使用
        x = np.arange(len(years))
        
        # 線形回帰係数を計算
        slope = np.polyfit(x, wars, 1)[0]
        
        # トレンドの判定
        if slope > 0.2:
            trend = 'improving'
        elif slope < -0.2:
            trend = 'declining'
        else:
            trend = 'stable'
        
        return {
            'trend': trend,
            'slope': round(slope, 3),
            'early_career_avg': round(df.head(3)['war'].mean(), 2),
            'late_career_avg': round(df.tail(3)['war'].mean(), 2),
            'peak_to_current_ratio': round(df.tail(1)['war'].iloc[0] / df['war'].max(), 2) if df['war'].max() > 0 else 0
        }
    
    def _identify_career_highlights(self, df: pd.DataFrame) -> Dict:
        """キャリアハイライトを特定"""
        return {
            'best_season': {
                'year': int(df.loc[df['war'].idxmax(), 'year']),
                'war': round(df['war'].max(), 1)
            },
            'mvp_level_seasons': len(df[df['war'] >= self.war_thresholds['mvp_level']]),
            'all_star_seasons': len(df[df['war'] >= self.war_thresholds['all_star']]),
            'above_average_seasons': len(df[df['war'] >= self.war_thresholds['above_average']]),
            'replacement_level_seasons': len(df[df['war'] <= self.war_thresholds['replacement']])
        }
    
    def _assess_overall_career(self, career_stats: Dict, phase_analysis: Dict) -> Dict:
        """総合的なキャリア評価"""
        total_war = career_stats['total_war']
        career_length = career_stats['career_length']
        
        # キャリア評価レベル
        if total_war >= 50:
            career_level = 'hall_of_fame'
        elif total_war >= 30:
            career_level = 'excellent'
        elif total_war >= 20:
            career_level = 'very_good'
        elif total_war >= 10:
            career_level = 'good'
        elif total_war >= 5:
            career_level = 'average'
        else:
            career_level = 'below_average'
        
        # 全盛期の評価
        prime_war = phase_analysis.get('prime', {}).get('total_war', 0)
        prime_dominance = 'high' if prime_war >= 20 else 'medium' if prime_war >= 10 else 'low'
        
        return {
            'career_level': career_level,
            'longevity': 'long' if career_length >= 15 else 'medium' if career_length >= 10 else 'short',
            'prime_dominance': prime_dominance,
            'overall_rating': round(total_war / max(career_length, 1), 2)
        }
    
    def _classify_war_performance(self, war: float) -> str:
        """WAR値によるパフォーマンス分類"""
        if war >= self.war_thresholds['mvp_level']:
            return 'mvp_level'
        elif war >= self.war_thresholds['all_star']:
            return 'all_star'
        elif war >= self.war_thresholds['above_average']:
            return 'above_average'
        elif war >= self.war_thresholds['average']:
            return 'average'
        elif war >= self.war_thresholds['replacement']:
            return 'replacement'
        else:
            return 'below_replacement'