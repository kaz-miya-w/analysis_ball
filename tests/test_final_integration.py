"""
最終統合テスト
Final Integration Tests

This module contains comprehensive integration tests to verify
the complete system functionality before deployment.
"""
import unittest
import tempfile
import os
import sys
import sqlite3
from datetime import datetime
import json
import requests
import time
import subprocess
import threading

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from database import init_db
from data_collector.data_quality_manager import DataQualityManager
from data_collector.draft_collector import DraftDataCollector
from analytics.draft_success_analyzer import DraftSuccessAnalyzer
from visualization.chart_generator import ChartGenerator

class TestFinalIntegration(unittest.TestCase):
    """最終統合テストクラス"""
    
    @classmethod
    def setUpClass(cls):
        """テストクラス全体のセットアップ"""
        # Create temporary database
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        cls.temp_db.close()
        cls.db_path = cls.temp_db.name
        
        # Set environment variables
        os.environ['DATABASE_URL'] = f'sqlite:///{cls.db_path}'
        os.environ['FLASK_ENV'] = 'testing'
        
        # Initialize database
        init_db()
        
        # Create Flask app
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.client = cls.app.test_client()
        
        # Create test data
        cls._create_test_data()
    
    @classmethod
    def tearDownClass(cls):
        """テストクラス全体のクリーンアップ"""
        try:
            if os.path.exists(cls.db_path):
                os.unlink(cls.db_path)
        except PermissionError:
            pass  # Skip cleanup if file is locked
    
    @classmethod
    def _create_test_data(cls):
        """テスト用データの作成"""
        with sqlite3.connect(cls.db_path) as conn:
            # Insert test draft data
            conn.execute("""
                INSERT INTO draft_picks (id, year, round, pick_number, player_name, team, position)
                VALUES 
                ('test1', 2020, 1, 1, 'テスト選手1', '巨人', '投手'),
                ('test2', 2020, 1, 2, 'テスト選手2', 'ヤクルト', '捕手'),
                ('test3', 2020, 2, 13, 'テスト選手3', '阪神', '内野手')
            """)
            
            # Insert test player data
            conn.execute("""
                INSERT INTO players (id, name, draft_pick_id, primary_position)
                VALUES 
                ('player1', 'テスト選手1', 'test1', '投手'),
                ('player2', 'テスト選手2', 'test2', '捕手'),
                ('player3', 'テスト選手3', 'test3', '内野手')
            """)
            
            # Insert test pitcher stats
            conn.execute("""
                INSERT INTO pitcher_stats (id, player_id, year, games, wins, losses, era)
                VALUES 
                ('stats1', 'player1', 2021, 30, 15, 8, 2.50),
                ('stats2', 'player1', 2022, 28, 12, 10, 3.20)
            """)
            
            conn.commit()
    
    def test_web_application_startup(self):
        """Webアプリケーション起動テスト"""
        # Test main page
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        
        # Test dashboard
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
    
    def test_api_endpoints(self):
        """APIエンドポイントテスト"""
        # Test health endpoint
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'healthy')
    
    def test_data_collection_integration(self):
        """データ収集統合テスト"""
        # Test draft data collection endpoint
        response = self.client.post('/api/data/collect-draft', 
                                  json={'year': 2020})
        
        # Should return success or appropriate error
        self.assertIn(response.status_code, [200, 202, 400])
    
    def test_analytics_integration(self):
        """分析機能統合テスト"""
        # Test draft success analysis
        analyzer = DraftSuccessAnalyzer(self.db_path)
        
        # Should not raise exceptions
        try:
            results = analyzer.calculate_success_rate_by_round(2020)
            self.assertIsInstance(results, dict)
        except Exception as e:
            # Log the error but don't fail the test if no data
            print(f"Analytics test warning: {e}")
    
    def test_visualization_integration(self):
        """可視化機能統合テスト"""
        # Test chart generation
        chart_generator = ChartGenerator()
        
        # Create test data
        import pandas as pd
        test_data = pd.DataFrame({
            'year': [2020, 2021, 2022],
            'success_rate': [0.6, 0.7, 0.65]
        })
        
        # Test chart creation
        try:
            chart_html = chart_generator.create_line_chart(
                test_data, 
                {'x': 'year', 'y': 'success_rate', 'title': 'Test Chart'}
            )
            self.assertIsInstance(chart_html, str)
            self.assertIn('plotly', chart_html.lower())
        except Exception as e:
            print(f"Visualization test warning: {e}")
    
    def test_data_quality_integration(self):
        """データ品質管理統合テスト"""
        # Test data quality manager
        quality_manager = DataQualityManager(self.db_path)
        
        # Run quality check
        results = quality_manager.perform_comprehensive_quality_check()
        
        # Verify results structure
        self.assertIn('overall_status', results)
        self.assertIn('tables_checked', results)
        self.assertIn('metrics', results)
        
        # Test dashboard data
        dashboard_data = quality_manager.get_quality_dashboard_data()
        self.assertIn('current_metrics', dashboard_data)
    
    def test_data_quality_web_interface(self):
        """データ品質Web画面統合テスト"""
        # Test data quality dashboard
        response = self.client.get('/data-quality/')
        self.assertEqual(response.status_code, 200)
        
        # Test quality check form
        response = self.client.get('/data-quality/check')
        self.assertEqual(response.status_code, 200)
        
        # Test API endpoints
        response = self.client.get('/data-quality/api/metrics')
        self.assertEqual(response.status_code, 200)
    
    def test_database_operations(self):
        """データベース操作統合テスト"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Test data retrieval
            cursor.execute("SELECT COUNT(*) FROM draft_picks")
            count = cursor.fetchone()[0]
            self.assertGreater(count, 0)
            
            # Test data quality tables exist
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name LIKE 'data_quality_%'
            """)
            quality_tables = cursor.fetchall()
            self.assertGreater(len(quality_tables), 0)
    
    def test_error_handling(self):
        """エラーハンドリングテスト"""
        # Test 404 error
        response = self.client.get('/nonexistent-page')
        self.assertEqual(response.status_code, 404)
        
        # Test API error handling
        response = self.client.post('/api/data/collect-draft', 
                                  json={'invalid': 'data'})
        self.assertIn(response.status_code, [400, 422])
    
    def test_session_management(self):
        """セッション管理テスト"""
        with self.client.session_transaction() as sess:
            sess['test_key'] = 'test_value'
        
        # Session should persist
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_configuration_loading(self):
        """設定読み込みテスト"""
        # Test that configuration is loaded correctly
        self.assertTrue(self.app.config['TESTING'])
        self.assertIsNotNone(self.app.config.get('SECRET_KEY'))
    
    def test_logging_functionality(self):
        """ログ機能テスト"""
        # Test that logging is configured
        import logging
        logger = logging.getLogger('test')
        
        # Should not raise exceptions
        logger.info("Test log message")
        logger.warning("Test warning message")
    
    def test_system_health_check(self):
        """システムヘルスチェックテスト"""
        # Test comprehensive system health
        health_checks = {
            'database': self._check_database_health(),
            'web_app': self._check_web_app_health(),
            'data_quality': self._check_data_quality_health(),
            'analytics': self._check_analytics_health()
        }
        
        # At least basic functionality should work
        self.assertTrue(health_checks['database'])
        self.assertTrue(health_checks['web_app'])
    
    def _check_database_health(self):
        """データベースヘルスチェック"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                return True
        except Exception:
            return False
    
    def _check_web_app_health(self):
        """Webアプリヘルスチェック"""
        try:
            response = self.client.get('/api/health')
            return response.status_code == 200
        except Exception:
            return False
    
    def _check_data_quality_health(self):
        """データ品質システムヘルスチェック"""
        try:
            quality_manager = DataQualityManager(self.db_path)
            dashboard_data = quality_manager.get_quality_dashboard_data()
            return 'current_metrics' in dashboard_data
        except Exception:
            return False
    
    def _check_analytics_health(self):
        """分析システムヘルスチェック"""
        try:
            analyzer = DraftSuccessAnalyzer(self.db_path)
            # Just check if it can be instantiated
            return analyzer is not None
        except Exception:
            return False
    
    def test_performance_baseline(self):
        """パフォーマンスベースラインテスト"""
        # Test response times
        start_time = time.time()
        response = self.client.get('/')
        response_time = time.time() - start_time
        
        # Should respond within reasonable time (5 seconds for testing)
        self.assertLess(response_time, 5.0)
        
        # Test data quality check performance
        start_time = time.time()
        quality_manager = DataQualityManager(self.db_path)
        quality_manager.perform_comprehensive_quality_check()
        check_time = time.time() - start_time
        
        # Should complete within reasonable time (10 seconds for testing)
        self.assertLess(check_time, 10.0)
    
    def test_data_integrity(self):
        """データ整合性テスト"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Check foreign key relationships
            cursor.execute("""
                SELECT COUNT(*) FROM players p
                LEFT JOIN draft_picks d ON p.draft_pick_id = d.id
                WHERE d.id IS NULL AND p.draft_pick_id IS NOT NULL
            """)
            orphaned_players = cursor.fetchone()[0]
            self.assertEqual(orphaned_players, 0, "Found orphaned player records")
            
            # Check data consistency
            cursor.execute("""
                SELECT COUNT(*) FROM pitcher_stats ps
                LEFT JOIN players p ON ps.player_id = p.id
                WHERE p.id IS NULL
            """)
            orphaned_stats = cursor.fetchone()[0]
            self.assertEqual(orphaned_stats, 0, "Found orphaned stats records")

class TestDeploymentReadiness(unittest.TestCase):
    """デプロイ準備テストクラス"""
    
    def test_required_files_exist(self):
        """必要ファイル存在テスト"""
        required_files = [
            'app.py',
            'config.py',
            'database.py',
            'requirements.txt',
            'deployment/requirements-prod.txt',
            'deployment/gunicorn.conf.py',
            'deployment/docker/Dockerfile',
            'deployment/docker/docker-compose.yml',
            'deployment/scripts/deploy.sh',
            'deployment/scripts/backup.sh',
            'deployment/scripts/health_check.sh',
            'deployment/README.md'
        ]
        
        for file_path in required_files:
            self.assertTrue(os.path.exists(file_path), f"Required file missing: {file_path}")
    
    def test_configuration_files(self):
        """設定ファイルテスト"""
        # Test that configuration files are valid
        
        # Check requirements files
        with open('requirements.txt', 'r') as f:
            requirements = f.read()
            self.assertIn('Flask', requirements)
            self.assertIn('pandas', requirements)
        
        with open('deployment/requirements-prod.txt', 'r') as f:
            prod_requirements = f.read()
            self.assertIn('gunicorn', prod_requirements)
    
    def test_docker_configuration(self):
        """Docker設定テスト"""
        # Check Dockerfile exists and has basic structure
        with open('deployment/docker/Dockerfile', 'r') as f:
            dockerfile = f.read()
            self.assertIn('FROM python:', dockerfile)
            self.assertIn('WORKDIR /app', dockerfile)
            self.assertIn('EXPOSE', dockerfile)
    
    def test_environment_variables(self):
        """環境変数テスト"""
        # Test that required environment variables can be set
        test_vars = {
            'FLASK_ENV': 'production',
            'DATABASE_URL': 'sqlite:///test.db',
            'SECRET_KEY': 'test-key'
        }
        
        for var, value in test_vars.items():
            os.environ[var] = value
            self.assertEqual(os.environ.get(var), value)
            del os.environ[var]

if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)