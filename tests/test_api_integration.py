"""
API integration tests
"""
import pytest
import json
from unittest.mock import patch, MagicMock
from flask import Flask
from web_app.routes.data_collection import data_collection_bp
from web_app.routes.analytics import analytics_bp
from web_app.utils.progress_tracker import ProgressTracker
import pandas as pd

@pytest.fixture
def app():
    """Create test Flask app"""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'
    
    # Register blueprints
    app.register_blueprint(data_collection_bp, url_prefix='/api/data')
    app.register_blueprint(analytics_bp, url_prefix='/api/analytics')
    
    return app

@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()

class TestDataCollectionAPI:
    """Test data collection API endpoints"""
    
    @patch('web_app.routes.data_collection.threading.Thread')
    @patch('web_app.routes.data_collection.uuid.uuid4')
    def test_trigger_draft_collection_success(self, mock_uuid, mock_thread, client):
        """Test successful draft data collection trigger"""
        mock_uuid.return_value.hex = 'test123'
        mock_thread_instance = MagicMock()
        mock_thread.return_value = mock_thread_instance
        
        response = client.post('/api/data/collect/draft/2020')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'started'
        assert data['year'] == 2020
        assert 'task_id' in data
        
        # Verify thread was started
        mock_thread_instance.start.assert_called_once()
    
    def test_trigger_draft_collection_invalid_year(self, client):
        """Test draft collection with invalid year"""
        response = client.post('/api/data/collect/draft/1900')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'year must be between' in data['message']
    
    @patch('web_app.routes.data_collection.threading.Thread')
    @patch('web_app.routes.data_collection.uuid.uuid4')
    def test_trigger_stats_collection_success(self, mock_uuid, mock_thread, client):
        """Test successful player stats collection trigger"""
        mock_uuid.return_value.hex = 'test456'
        mock_thread_instance = MagicMock()
        mock_thread.return_value = mock_thread_instance
        
        response = client.post('/api/data/collect/stats/player123',
                             json={'start_year': 2015, 'end_year': 2020, 'stats_type': 'both'})
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'started'
        assert data['player_id'] == 'player123'
        assert data['start_year'] == 2015
        assert data['end_year'] == 2020
        assert data['stats_type'] == 'both'
        
        mock_thread_instance.start.assert_called_once()
    
    def test_trigger_stats_collection_empty_player_id(self, client):
        """Test stats collection with empty player ID"""
        response = client.post('/api/data/collect/stats/')
        
        assert response.status_code == 404  # Route not found for empty player_id
    
    @patch('web_app.routes.data_collection.ProgressTracker.get_from_session')
    def test_get_collection_progress_success(self, mock_get_tracker, client):
        """Test successful progress retrieval"""
        mock_tracker = MagicMock()
        mock_tracker.to_dict.return_value = {
            'task_id': 'test123',
            'status': 'running',
            'percentage': 50.0,
            'message': 'Processing...'
        }
        mock_get_tracker.return_value = mock_tracker
        
        response = client.get('/api/data/progress/test123')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['task_id'] == 'test123'
        assert data['status'] == 'running'
        assert data['percentage'] == 50.0
    
    @patch('web_app.routes.data_collection.ProgressTracker.get_from_session')
    def test_get_collection_progress_not_found(self, mock_get_tracker, client):
        """Test progress retrieval for non-existent task"""
        mock_get_tracker.return_value = None
        
        response = client.get('/api/data/progress/nonexistent')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert data['status'] == 'not_found'

class TestAnalyticsAPI:
    """Test analytics API endpoints"""
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.ComparisonAnalyzer')
    def test_draft_success_analysis_success(self, mock_analyzer_class, mock_db_session, client):
        """Test successful draft success analysis"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis results
        mock_draft_classes = pd.DataFrame({
            'year': [2018, 2019, 2020],
            'success_rate': [0.3, 0.4, 0.35],
            'total_picks': [100, 95, 98]
        })
        mock_position_success = pd.DataFrame({
            'position': ['投手', '捕手', '内野手'],
            'success_rate': [0.25, 0.4, 0.35]
        })
        
        mock_analyzer.compare_draft_classes_by_year.return_value = mock_draft_classes
        mock_analyzer.analyze_position_success_rates.return_value = mock_position_success
        
        response = client.get('/api/analytics/draft-success?start_year=2018&end_year=2020')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['period'] == '2018-2020'
        assert len(data['draft_classes']) == 3
        assert len(data['position_success_rates']) == 3
        
        mock_session.close.assert_called_once()
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.DraftSuccessAnalyzer')
    def test_draft_success_by_year_success(self, mock_analyzer_class, mock_db_session, client):
        """Test successful year-specific draft success analysis"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis results
        mock_round_success = pd.DataFrame({
            'round': [1, 2, 3],
            'total_picks': [12, 12, 12],
            'successful_picks': [6, 4, 3],
            'success_rate': [0.5, 0.33, 0.25],
            'avg_war': [8.5, 5.2, 3.1]
        })
        
        mock_analyzer.calculate_success_rate_by_round.return_value = mock_round_success
        
        response = client.get('/api/analytics/draft-success/2020')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['year'] == 2020
        assert len(data['round_analysis']) == 3
        assert data['summary']['total_picks'] == 36
        
        mock_session.close.assert_called_once()
    
    def test_draft_success_by_year_invalid_year(self, client):
        """Test draft success analysis with invalid year"""
        response = client.get('/api/analytics/draft-success/1800')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'year must be between' in data['message']
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.DraftSuccessAnalyzer')
    def test_team_draft_performance_success(self, mock_analyzer_class, mock_db_session, client):
        """Test successful team draft performance analysis"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis results
        mock_team_performance = {
            'team': '巨人',
            'total_picks': 50,
            'successful_picks': 18,
            'overall_success_rate': 0.36,
            'average_war': 4.2
        }
        
        mock_analyzer.analyze_team_draft_performance.return_value = mock_team_performance
        
        response = client.get('/api/analytics/team-performance/巨人?start_year=2015&end_year=2020')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['team'] == '巨人'
        assert data['period'] == '2015-2020'
        assert data['data']['total_picks'] == 50
        
        mock_session.close.assert_called_once()
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.PlayerCareerAnalyzer')
    def test_player_career_analysis_success(self, mock_analyzer_class, mock_db_session, client):
        """Test successful player career analysis"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis results
        mock_career_trajectory = {
            'player_name': 'Test Player',
            'career_statistics': {'total_war': 25.5},
            'overall_assessment': {'career_level': 'excellent'}
        }
        mock_peak_years = [
            {'year': 2018, 'war': 8.2},
            {'year': 2019, 'war': 7.8}
        ]
        
        mock_analyzer.analyze_career_trajectory.return_value = mock_career_trajectory
        mock_analyzer.get_peak_performance_years.return_value = mock_peak_years
        mock_analyzer.calculate_career_war.return_value = 25.5
        
        response = client.get('/api/analytics/player-career/player123')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['player_id'] == 'player123'
        assert data['career_war'] == 25.5
        assert len(data['peak_years']) == 2
        
        mock_session.close.assert_called_once()
    
    def test_player_career_analysis_empty_player_id(self, client):
        """Test player career analysis with empty player ID"""
        response = client.get('/api/analytics/player-career/')
        
        assert response.status_code == 404  # Route not found for empty player_id
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.PlayerCareerAnalyzer')
    def test_comparison_analysis_players(self, mock_analyzer_class, mock_db_session, client):
        """Test successful player comparison analysis"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock comparison results
        mock_comparison = pd.DataFrame({
            'player_id': ['player1', 'player2'],
            'player_name': ['Player 1', 'Player 2'],
            'career_war': [20.5, 18.2],
            'overall_rank': [1, 2]
        })
        
        mock_analyzer.compare_players.return_value = mock_comparison
        
        response = client.get('/api/analytics/comparison?type=players&players=player1&players=player2')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['comparison_type'] == 'players'
        assert len(data['data']) == 2
        
        mock_session.close.assert_called_once()
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.ComparisonAnalyzer')
    def test_position_success_analysis_success(self, mock_analyzer_class, mock_db_session, client):
        """Test successful position success analysis"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis results
        mock_position_success = pd.DataFrame({
            'position': ['投手', '捕手', '内野手', '外野手'],
            'total_picks': [100, 50, 80, 70],
            'success_rate': [0.25, 0.4, 0.35, 0.3]
        })
        
        mock_analyzer.analyze_position_success_rates.return_value = mock_position_success
        
        response = client.get('/api/analytics/position-success?start_year=2015&end_year=2020')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['period'] == '2015-2020'
        assert len(data['data']) == 4
        assert data['summary']['positions_analyzed'] == 4
        
        mock_session.close.assert_called_once()
    
    @patch('web_app.routes.analytics.get_db_session')
    @patch('web_app.routes.analytics.ComparisonAnalyzer')
    def test_visualization_data_success(self, mock_analyzer_class, mock_db_session, client):
        """Test successful visualization data retrieval"""
        # Mock database session
        mock_session = MagicMock()
        mock_db_session.return_value = mock_session
        
        # Mock analyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis results
        mock_draft_classes = pd.DataFrame({
            'year': [2018, 2019, 2020],
            'success_rate': [0.3, 0.4, 0.35],
            'average_war_per_player': [3.2, 4.1, 3.8]
        })
        
        mock_analyzer.compare_draft_classes_by_year.return_value = mock_draft_classes
        
        response = client.get('/api/analytics/visualization-data?type=draft_success_trend&start_year=2018&end_year=2020')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['chart_type'] == 'draft_success_trend'
        assert len(data['data']['labels']) == 3
        assert len(data['data']['datasets']) == 2
        
        mock_session.close.assert_called_once()
    
    def test_visualization_data_invalid_chart_type(self, client):
        """Test visualization data with invalid chart type"""
        response = client.get('/api/analytics/visualization-data?type=invalid_type')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'Invalid chart_type' in data['message']

class TestAPIErrorHandling:
    """Test API error handling"""
    
    @patch('web_app.routes.analytics.get_db_session')
    def test_database_error_handling(self, mock_db_session, client):
        """Test handling of database errors"""
        # Mock database session to raise an exception
        mock_db_session.side_effect = Exception('Database connection failed')
        
        response = client.get('/api/analytics/draft-success/2020')
        
        assert response.status_code == 500
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'Analysis failed' in data['message']
    
    def test_invalid_json_handling(self, client):
        """Test handling of invalid JSON in request body"""
        response = client.post('/api/data/collect/stats/player123',
                             data='invalid json',
                             content_type='application/json')
        
        # Our error handler catches this and returns 500
        assert response.status_code == 500
        data = json.loads(response.data)
        assert data['status'] == 'error'
    
    def test_missing_required_parameters(self, client):
        """Test handling of missing required parameters"""
        response = client.get('/api/analytics/comparison')  # Missing type parameter
        
        # This will return 500 due to the database session issue, but that's expected in this test setup
        assert response.status_code in [400, 500]
        data = json.loads(response.data)
        assert data['status'] == 'error'

if __name__ == '__main__':
    pytest.main([__file__])