"""
データ品質管理システムのテスト
Tests for Data Quality Management System
"""
import unittest
import pandas as pd
import sqlite3
import tempfile
import os
from datetime import datetime, timedelta
import json

from data_collector.data_quality_manager import DataQualityManager

class TestDataQualityManager(unittest.TestCase):
    """データ品質管理システムのテストクラス"""
    
    def setUp(self):
        """テスト用のセットアップ"""
        # Create temporary database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db_path = self.temp_db.name
        
        # Initialize quality manager
        self.quality_manager = DataQualityManager(db_path=self.db_path)
        
        # Create test data
        self._create_test_data()
    
    def tearDown(self):
        """テスト後のクリーンアップ"""
        # Close any open connections
        if hasattr(self, 'quality_manager'):
            del self.quality_manager
        
        # Wait a bit for connections to close
        import time
        time.sleep(0.1)
        
        # Remove temporary database file
        try:
            if os.path.exists(self.db_path):
                os.unlink(self.db_path)
        except PermissionError:
            # On Windows, sometimes the file is still locked
            import time
            time.sleep(0.5)
            try:
                os.unlink(self.db_path)
            except PermissionError:
                pass  # Skip cleanup if file is still locked
    
    def _create_test_data(self):
        """テスト用データの作成"""
        with sqlite3.connect(self.db_path) as conn:
            # Create draft_picks table with test data
            conn.execute("""
                CREATE TABLE draft_picks (
                    id TEXT PRIMARY KEY,
                    year INTEGER,
                    round INTEGER,
                    pick_number INTEGER,
                    player_name TEXT,
                    team TEXT,
                    position TEXT
                )
            """)
            
            # Insert test data with various quality issues
            test_draft_data = [
                ('1', 2020, 1, 1, '田中太郎', '巨人', '投手'),
                ('2', 2020, 1, 2, '佐藤次郎', 'ヤクルト', '捕手'),
                ('3', 2020, 2, 13, '鈴木三郎', '阪神', '内野手'),
                ('4', 2020, 2, 14, '', '中日', '外野手'),  # Missing player name
                ('5', 2020, 3, 25, '高橋四郎', '広島', '投手'),
                ('6', 2020, 3, 25, '高橋四郎', '広島', '投手'),  # Duplicate
                ('7', 1800, 1, 1, '古い選手', 'DeNA', '投手'),  # Invalid year
                ('8', 2020, 0, 0, '山田五郎', 'ソフトバンク', '投手'),  # Invalid round
                ('9', 2020, 4, 37, '田村六郎', '日本ハム', '不明ポジション'),  # Invalid position
                ('10', 2020, 5, 49, '中村七郎', 'ロッテ', '外野手'),
            ]
            
            conn.executemany("""
                INSERT INTO draft_picks (id, year, round, pick_number, player_name, team, position)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, test_draft_data)
            
            # Create pitcher_stats table with test data
            conn.execute("""
                CREATE TABLE pitcher_stats (
                    id TEXT PRIMARY KEY,
                    player_id TEXT,
                    year INTEGER,
                    games INTEGER,
                    wins INTEGER,
                    losses INTEGER,
                    innings_pitched REAL,
                    earned_runs INTEGER,
                    era REAL
                )
            """)
            
            # Insert test pitcher stats with consistency issues
            test_pitcher_data = [
                ('p1', '1', 2020, 30, 15, 8, 200.0, 60, 2.70),  # Consistent ERA
                ('p2', '5', 2020, 25, 10, 12, 150.0, 75, 5.00),  # Inconsistent ERA (should be 4.50)
                ('p3', '8', 2020, 40, 5, 3, 80.0, 20, 2.25),   # Consistent ERA
            ]
            
            conn.executemany("""
                INSERT INTO pitcher_stats (id, player_id, year, games, wins, losses, innings_pitched, earned_runs, era)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, test_pitcher_data)
            
            conn.commit()
    
    def test_comprehensive_quality_check(self):
        """包括的品質チェックのテスト"""
        results = self.quality_manager.perform_comprehensive_quality_check()
        
        # Check that results structure is correct
        self.assertIn('timestamp', results)
        self.assertIn('overall_status', results)
        self.assertIn('tables_checked', results)
        self.assertIn('issues_found', results)
        self.assertIn('recommendations', results)
        self.assertIn('metrics', results)
        
        # Should find issues in test data
        self.assertEqual(results['overall_status'], 'FAIL')
        self.assertGreater(len(results['issues_found']), 0)
        self.assertGreater(len(results['recommendations']), 0)
        
        # Should check both tables
        self.assertIn('draft_picks', results['tables_checked'])
        self.assertIn('pitcher_stats', results['tables_checked'])
    
    def test_draft_picks_quality_check(self):
        """ドラフト指名データの品質チェックテスト"""
        results = self.quality_manager.perform_comprehensive_quality_check('draft_picks')
        
        # Should find multiple issues
        self.assertEqual(results['overall_status'], 'FAIL')
        
        # Check specific issues are detected
        issues_text = ' '.join(results['issues_found'])
        self.assertIn('missing', issues_text.lower())  # Missing player name
        self.assertIn('duplicate', issues_text.lower())  # Duplicate records
        self.assertIn('invalid', issues_text.lower())  # Invalid years/rounds
    
    def test_pitcher_stats_consistency(self):
        """投手成績の整合性チェックテスト"""
        results = self.quality_manager.perform_comprehensive_quality_check('pitcher_stats')
        
        # Should detect ERA inconsistency
        pitcher_metrics = results['metrics']['pitcher_stats']
        consistency_checks = pitcher_metrics['metrics']['consistency']['consistency_checks']
        
        self.assertGreater(consistency_checks.get('inconsistent_era', 0), 0)
    
    def test_quality_metrics_storage(self):
        """品質メトリクスの保存テスト"""
        # Run quality check to generate metrics
        self.quality_manager.perform_comprehensive_quality_check()
        
        # Check that metrics were stored in database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM data_quality_metrics")
            metric_count = cursor.fetchone()[0]
            
            self.assertGreater(metric_count, 0)
            
            # Check metric structure
            cursor.execute("""
                SELECT table_name, metric_type, metric_value, status
                FROM data_quality_metrics
                LIMIT 1
            """)
            
            metric = cursor.fetchone()
            self.assertIsNotNone(metric)
            self.assertIn(metric[0], ['draft_picks', 'pitcher_stats'])  # Valid table name
            self.assertIn(metric[1], ['completeness', 'duplicates', 'outliers', 'consistency'])  # Valid metric type
            self.assertIsInstance(metric[2], (int, float))  # Numeric value
            self.assertIn(metric[3], ['PASS', 'FAIL', 'WARNING'])  # Valid status
    
    def test_quality_report_generation(self):
        """品質レポート生成のテスト"""
        # First run quality check to generate data
        self.quality_manager.perform_comprehensive_quality_check()
        
        # Generate report
        report = self.quality_manager.generate_quality_report(days=7)
        
        # Check report structure
        self.assertIn('report_period', report)
        self.assertIn('summary', report)
        self.assertIn('metrics_trend', report)
        self.assertIn('alerts_summary', report)
        self.assertIn('cleaning_summary', report)
        self.assertIn('recommendations', report)
        
        # Check summary data
        summary = report['summary']
        self.assertGreater(summary['total_checks'], 0)
        self.assertGreaterEqual(summary['passed_checks'], 0)
        self.assertGreaterEqual(summary['failed_checks'], 0)
        self.assertGreater(summary['tables_monitored'], 0)
        self.assertGreaterEqual(summary['overall_health_score'], 0.0)
        self.assertLessEqual(summary['overall_health_score'], 1.0)
    
    def test_cleaning_operation_logging(self):
        """クリーニング操作ログのテスト"""
        # Log a cleaning operation
        self.quality_manager.log_cleaning_operation(
            table_name='draft_picks',
            operation='remove_duplicates',
            records_before=100,
            records_after=95,
            details='Removed 5 duplicate records'
        )
        
        # Check that operation was logged
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT table_name, operation, records_before, records_after, records_modified, details
                FROM data_cleaning_log
                WHERE table_name = 'draft_picks' AND operation = 'remove_duplicates'
            """)
            
            log_entry = cursor.fetchone()
            self.assertIsNotNone(log_entry)
            self.assertEqual(log_entry[0], 'draft_picks')
            self.assertEqual(log_entry[1], 'remove_duplicates')
            self.assertEqual(log_entry[2], 100)
            self.assertEqual(log_entry[3], 95)
            self.assertEqual(log_entry[4], 5)  # records_modified
            self.assertEqual(log_entry[5], 'Removed 5 duplicate records')
    
    def test_dashboard_data_generation(self):
        """ダッシュボードデータ生成のテスト"""
        # First run quality check to generate data
        self.quality_manager.perform_comprehensive_quality_check()
        
        # Get dashboard data
        dashboard_data = self.quality_manager.get_quality_dashboard_data()
        
        # Check data structure
        self.assertIn('current_metrics', dashboard_data)
        self.assertIn('recent_alerts', dashboard_data)
        self.assertIn('quality_trend', dashboard_data)
        
        # Check that we have metrics
        self.assertGreater(len(dashboard_data['current_metrics']), 0)
        
        # Check metric structure
        metric = dashboard_data['current_metrics'][0]
        self.assertIn('table_name', metric)
        self.assertIn('metric_type', metric)
        self.assertIn('metric_value', metric)
        self.assertIn('status', metric)
        self.assertIn('timestamp', metric)
    
    def test_data_completeness_check(self):
        """データ完全性チェックのテスト"""
        # Create test DataFrame with missing values
        test_data = pd.DataFrame({
            'year': [2020, 2020, 2020, None, 2020],
            'player_name': ['A', 'B', '', 'D', 'E'],
            'team': ['巨人', 'ヤクルト', '阪神', '中日', None]
        })
        
        result = self.quality_manager._check_data_completeness(test_data, 'test_table')
        
        # Should detect missing values
        self.assertIn('missing_rates', result)
        self.assertGreater(result['missing_rates']['year'], 0)
        self.assertGreater(result['missing_rates']['team'], 0)
        
        # Overall completeness should be less than 1.0
        self.assertLess(result['overall_completeness'], 1.0)
    
    def test_duplicate_detection(self):
        """重複検出のテスト"""
        # Create test DataFrame with duplicates
        test_data = pd.DataFrame({
            'year': [2020, 2020, 2020, 2020],
            'round': [1, 1, 2, 1],
            'player_name': ['A', 'A', 'B', 'A'],
            'team': ['巨人', '巨人', 'ヤクルト', '巨人']
        })
        
        result = self.quality_manager._check_duplicates(test_data, 'draft_picks')
        
        # Should detect duplicates
        self.assertGreater(result['duplicate_count'], 0)
        self.assertGreater(result['duplicate_rate'], 0)
    
    def test_outlier_detection(self):
        """外れ値検出のテスト"""
        # Create test DataFrame with outliers
        test_data = pd.DataFrame({
            'era': [2.50, 3.00, 2.80, 3.20, 15.00, 2.90, 3.10],  # 15.00 is an outlier
            'wins': [10, 12, 8, 15, 11, 9, 200],  # 200 is an outlier
            'games': [30, 32, 28, 35, 31, 29, 33]
        })
        
        result = self.quality_manager._check_outliers(test_data, 'pitcher_stats')
        
        # Should detect outliers
        self.assertIn('outlier_columns', result)
        self.assertGreater(result['overall_outlier_rate'], 0)
        
        # Should detect outliers in era and wins columns
        self.assertIn('era', result['outlier_columns'])
        self.assertIn('wins', result['outlier_columns'])
        self.assertGreater(result['outlier_columns']['era']['count'], 0)
        self.assertGreater(result['outlier_columns']['wins']['count'], 0)
    
    def test_configuration_management(self):
        """設定管理のテスト"""
        # Test default configuration
        config = self.quality_manager.config
        
        self.assertIn('thresholds', config)
        self.assertIn('alerts', config)
        self.assertIn('monitoring', config)
        
        # Test threshold values
        thresholds = config['thresholds']
        self.assertIn('min_data_completeness', thresholds)
        self.assertIn('max_duplicate_rate', thresholds)
        self.assertIn('max_outlier_rate', thresholds)
        
        # Values should be reasonable
        self.assertGreater(thresholds['min_data_completeness'], 0.5)
        self.assertLess(thresholds['max_duplicate_rate'], 0.5)
        self.assertLess(thresholds['max_outlier_rate'], 0.5)

if __name__ == '__main__':
    unittest.main()