"""
データ品質管理システム
Data Quality Management System

This module provides comprehensive data quality management including:
- Data integrity checks
- Anomaly detection and alerts
- Data cleaning result reports
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple, Any, Union
from datetime import datetime, timedelta
import json
import sqlite3
from pathlib import Path
import warnings

# Email imports - handle gracefully if not available
try:
    import smtplib
    from email.mime.text import MimeText
    from email.mime.multipart import MimeMultipart
    EMAIL_AVAILABLE = True
except ImportError:
    EMAIL_AVAILABLE = False

from .data_validator import DataValidator

logger = logging.getLogger(__name__)

class DataQualityManager:
    """
    データ品質管理を統括するクラス
    Comprehensive data quality management class
    """
    
    def __init__(self, db_path: str = "baseball_analytics.db", config: Optional[Dict] = None):
        """
        Initialize data quality manager
        
        Args:
            db_path: Path to database file
            config: Configuration dictionary for alerts and thresholds
        """
        self.db_path = db_path
        self.validator = DataValidator()
        self.config = config or self._default_config()
        self.quality_log_path = Path("data_quality_logs")
        self.quality_log_path.mkdir(exist_ok=True)
        
        # Initialize quality tracking database
        self._init_quality_db()
    
    def _default_config(self) -> Dict:
        """Default configuration for data quality management"""
        return {
            'thresholds': {
                'min_data_completeness': 0.95,  # 95% completeness required
                'max_duplicate_rate': 0.05,     # Max 5% duplicates
                'max_outlier_rate': 0.10,       # Max 10% outliers
                'min_records_per_year': 50,     # Min records per draft year
                'max_missing_rate': 0.05        # Max 5% missing values
            },
            'alerts': {
                'enabled': True,
                'email_recipients': [],
                'smtp_server': None,
                'smtp_port': 587,
                'smtp_username': None,
                'smtp_password': None
            },
            'monitoring': {
                'check_frequency_hours': 24,
                'retention_days': 90
            }
        }
    
    def _init_quality_db(self):
        """Initialize quality tracking database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create quality metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS data_quality_metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        table_name TEXT NOT NULL,
                        metric_type TEXT NOT NULL,
                        metric_value REAL NOT NULL,
                        threshold_value REAL,
                        status TEXT NOT NULL,
                        details TEXT
                    )
                """)
                
                # Create quality alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS data_quality_alerts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        alert_type TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        message TEXT NOT NULL,
                        table_name TEXT,
                        resolved BOOLEAN DEFAULT FALSE,
                        resolved_timestamp DATETIME
                    )
                """)
                
                # Create data cleaning log table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS data_cleaning_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        table_name TEXT NOT NULL,
                        operation TEXT NOT NULL,
                        records_before INTEGER,
                        records_after INTEGER,
                        records_modified INTEGER,
                        details TEXT
                    )
                """)
                
                conn.commit()
                logger.info("Quality tracking database initialized")
                
        except Exception as e:
            logger.error(f"Failed to initialize quality database: {str(e)}")
            raise
    
    def perform_comprehensive_quality_check(self, table_name: str = None) -> Dict[str, Any]:
        """
        包括的なデータ品質チェックを実行
        Perform comprehensive data quality check
        
        Args:
            table_name: Specific table to check, or None for all tables
            
        Returns:
            Dictionary containing quality check results
        """
        logger.info(f"Starting comprehensive quality check for {table_name or 'all tables'}")
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'PASS',
            'tables_checked': [],
            'issues_found': [],
            'recommendations': [],
            'metrics': {}
        }
        
        try:
            conn = sqlite3.connect(self.db_path)
            try:
                # Get list of tables to check
                if table_name:
                    tables_to_check = [table_name]
                else:
                    cursor = conn.cursor()
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'data_quality_%'")
                    tables_to_check = [row[0] for row in cursor.fetchall()]
                
                for table in tables_to_check:
                    table_results = self._check_table_quality(conn, table)
                    results['tables_checked'].append(table)
                    results['metrics'][table] = table_results
                    
                    # Check if any issues found
                    if table_results['status'] != 'PASS':
                        results['overall_status'] = 'FAIL'
                        results['issues_found'].extend(table_results.get('issues', []))
                        results['recommendations'].extend(table_results.get('recommendations', []))
                
                # Log results
                self._log_quality_check_results(results)
                
                # Send alerts if necessary
                if results['overall_status'] == 'FAIL':
                    self._send_quality_alert(results)
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Quality check failed: {str(e)}")
            results['overall_status'] = 'ERROR'
            results['error'] = str(e)
        
        return results
    
    def _check_table_quality(self, conn: sqlite3.Connection, table_name: str) -> Dict[str, Any]:
        """Check quality metrics for a specific table"""
        logger.info(f"Checking quality for table: {table_name}")
        
        results = {
            'table_name': table_name,
            'status': 'PASS',
            'issues': [],
            'recommendations': [],
            'metrics': {}
        }
        
        try:
            # Load table data
            df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
            
            if df.empty:
                results['status'] = 'WARNING'
                results['issues'].append(f"Table {table_name} is empty")
                return results
            
            # Check data completeness
            completeness_result = self._check_data_completeness(df, table_name)
            results['metrics']['completeness'] = completeness_result
            if completeness_result['status'] != 'PASS':
                results['status'] = 'FAIL'
                results['issues'].extend(completeness_result['issues'])
                results['recommendations'].extend(completeness_result['recommendations'])
            
            # Check for duplicates
            duplicate_result = self._check_duplicates(df, table_name)
            results['metrics']['duplicates'] = duplicate_result
            if duplicate_result['status'] != 'PASS':
                results['status'] = 'FAIL'
                results['issues'].extend(duplicate_result['issues'])
                results['recommendations'].extend(duplicate_result['recommendations'])
            
            # Check for outliers
            outlier_result = self._check_outliers(df, table_name)
            results['metrics']['outliers'] = outlier_result
            if outlier_result['status'] != 'PASS':
                results['status'] = 'FAIL'
                results['issues'].extend(outlier_result['issues'])
                results['recommendations'].extend(outlier_result['recommendations'])
            
            # Check data consistency
            consistency_result = self._check_data_consistency(df, table_name)
            results['metrics']['consistency'] = consistency_result
            if consistency_result['status'] != 'PASS':
                results['status'] = 'FAIL'
                results['issues'].extend(consistency_result['issues'])
                results['recommendations'].extend(consistency_result['recommendations'])
            
            # Store metrics in database
            self._store_quality_metrics(table_name, results['metrics'])
            
        except Exception as e:
            logger.error(f"Failed to check quality for table {table_name}: {str(e)}")
            results['status'] = 'ERROR'
            results['error'] = str(e)
        
        return results
    
    def _check_data_completeness(self, df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
        """Check data completeness metrics"""
        result = {
            'status': 'PASS',
            'issues': [],
            'recommendations': [],
            'missing_rates': {},
            'overall_completeness': 0.0
        }
        
        # Calculate missing rates for each column
        total_records = len(df)
        missing_counts = df.isnull().sum()
        missing_rates = missing_counts / total_records
        
        result['missing_rates'] = missing_rates.to_dict()
        result['overall_completeness'] = 1 - missing_rates.mean()
        
        # Check against thresholds
        threshold = self.config['thresholds']['min_data_completeness']
        max_missing_threshold = self.config['thresholds']['max_missing_rate']
        
        if result['overall_completeness'] < threshold:
            result['status'] = 'FAIL'
            result['issues'].append(
                f"Overall data completeness ({result['overall_completeness']:.2%}) "
                f"below threshold ({threshold:.2%})"
            )
            result['recommendations'].append("Review data collection processes and fix missing data issues")
        
        # Check individual columns
        for column, missing_rate in missing_rates.items():
            if missing_rate > max_missing_threshold:
                result['status'] = 'FAIL'
                result['issues'].append(
                    f"Column '{column}' has high missing rate: {missing_rate:.2%}"
                )
                result['recommendations'].append(f"Investigate and fix missing data in column '{column}'")
        
        return result
    
    def _check_duplicates(self, df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
        """Check for duplicate records"""
        result = {
            'status': 'PASS',
            'issues': [],
            'recommendations': [],
            'duplicate_count': 0,
            'duplicate_rate': 0.0
        }
        
        # Check for exact duplicates
        duplicate_count = df.duplicated().sum()
        duplicate_rate = duplicate_count / len(df) if len(df) > 0 else 0
        
        result['duplicate_count'] = int(duplicate_count)
        result['duplicate_rate'] = duplicate_rate
        
        threshold = self.config['thresholds']['max_duplicate_rate']
        
        if duplicate_rate > threshold:
            result['status'] = 'FAIL'
            result['issues'].append(
                f"Duplicate rate ({duplicate_rate:.2%}) exceeds threshold ({threshold:.2%})"
            )
            result['recommendations'].append("Remove duplicate records and review data collection process")
        
        # Check for potential duplicates based on key fields
        if table_name == 'draft_picks':
            key_fields = ['year', 'round', 'player_name']
        elif table_name in ['pitcher_stats', 'batter_stats']:
            key_fields = ['player_id', 'year']
        else:
            key_fields = []
        
        if key_fields and all(field in df.columns for field in key_fields):
            potential_duplicates = df.duplicated(subset=key_fields).sum()
            if potential_duplicates > 0:
                result['issues'].append(
                    f"Found {potential_duplicates} potential duplicates based on key fields: {key_fields}"
                )
                result['recommendations'].append(f"Review records with duplicate {key_fields}")
        
        return result
    
    def _check_outliers(self, df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
        """Check for statistical outliers in numeric columns"""
        result = {
            'status': 'PASS',
            'issues': [],
            'recommendations': [],
            'outlier_columns': {},
            'overall_outlier_rate': 0.0
        }
        
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_columns) == 0:
            return result
        
        total_outliers = 0
        total_values = 0
        
        for column in numeric_columns:
            if df[column].notna().sum() < 10:  # Skip columns with too few values
                continue
            
            # Use IQR method to detect outliers
            Q1 = df[column].quantile(0.25)
            Q3 = df[column].quantile(0.75)
            IQR = Q3 - Q1
            
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = ((df[column] < lower_bound) | (df[column] > upper_bound)) & df[column].notna()
            outlier_count = outliers.sum()
            outlier_rate = outlier_count / df[column].notna().sum()
            
            result['outlier_columns'][column] = {
                'count': int(outlier_count),
                'rate': outlier_rate,
                'bounds': {'lower': lower_bound, 'upper': upper_bound}
            }
            
            total_outliers += outlier_count
            total_values += df[column].notna().sum()
            
            # Check individual column threshold
            if outlier_rate > 0.15:  # More than 15% outliers in a single column
                result['issues'].append(
                    f"Column '{column}' has high outlier rate: {outlier_rate:.2%}"
                )
                result['recommendations'].append(
                    f"Review outlier values in column '{column}' (bounds: {lower_bound:.2f} - {upper_bound:.2f})"
                )
        
        if total_values > 0:
            result['overall_outlier_rate'] = total_outliers / total_values
            
            threshold = self.config['thresholds']['max_outlier_rate']
            if result['overall_outlier_rate'] > threshold:
                result['status'] = 'FAIL'
                result['issues'].append(
                    f"Overall outlier rate ({result['overall_outlier_rate']:.2%}) "
                    f"exceeds threshold ({threshold:.2%})"
                )
                result['recommendations'].append("Review data collection and validation processes")
        
        return result
    
    def _check_data_consistency(self, df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
        """Check data consistency and business rule violations"""
        result = {
            'status': 'PASS',
            'issues': [],
            'recommendations': [],
            'consistency_checks': {}
        }
        
        # Table-specific consistency checks
        if table_name == 'draft_picks':
            result.update(self._check_draft_picks_consistency(df))
        elif table_name == 'pitcher_stats':
            result.update(self._check_pitcher_stats_consistency(df))
        elif table_name == 'batter_stats':
            result.update(self._check_batter_stats_consistency(df))
        
        return result
    
    def _check_draft_picks_consistency(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Check consistency rules specific to draft picks"""
        issues = []
        recommendations = []
        checks = {}
        
        # Check year consistency
        if 'year' in df.columns:
            current_year = datetime.now().year
            invalid_years = ((df['year'] < 1936) | (df['year'] > current_year)).sum()
            checks['invalid_years'] = int(invalid_years)
            
            if invalid_years > 0:
                issues.append(f"Found {invalid_years} records with invalid years")
                recommendations.append("Review and correct year values")
        
        # Check round consistency
        if 'round' in df.columns:
            invalid_rounds = ((df['round'] < 1) | (df['round'] > 20)).sum()
            checks['invalid_rounds'] = int(invalid_rounds)
            
            if invalid_rounds > 0:
                issues.append(f"Found {invalid_rounds} records with invalid rounds")
                recommendations.append("Review and correct round values")
        
        # Check for reasonable number of picks per year
        if 'year' in df.columns:
            picks_per_year = df.groupby('year').size()
            min_threshold = self.config['thresholds']['min_records_per_year']
            
            low_years = picks_per_year[picks_per_year < min_threshold]
            checks['years_with_low_picks'] = len(low_years)
            
            if len(low_years) > 0:
                issues.append(f"Found {len(low_years)} years with unusually low pick counts")
                recommendations.append("Verify data completeness for years with low pick counts")
        
        status = 'FAIL' if issues else 'PASS'
        
        return {
            'status': status,
            'issues': issues,
            'recommendations': recommendations,
            'consistency_checks': checks
        }
    
    def _check_pitcher_stats_consistency(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Check consistency rules specific to pitcher stats"""
        issues = []
        recommendations = []
        checks = {}
        
        # Check ERA consistency (ERA should match earned_runs/innings_pitched * 9)
        if all(col in df.columns for col in ['era', 'earned_runs', 'innings_pitched']):
            valid_records = (df['innings_pitched'] > 0) & df['era'].notna()
            if valid_records.sum() > 0:
                calculated_era = (df.loc[valid_records, 'earned_runs'] / 
                                df.loc[valid_records, 'innings_pitched'] * 9)
                era_diff = abs(df.loc[valid_records, 'era'] - calculated_era)
                inconsistent_era = (era_diff > 0.1).sum()  # Allow 0.1 difference for rounding
                
                checks['inconsistent_era'] = int(inconsistent_era)
                
                if inconsistent_era > 0:
                    issues.append(f"Found {inconsistent_era} records with inconsistent ERA calculations")
                    recommendations.append("Review ERA calculations and source data")
        
        # Check WHIP consistency
        if all(col in df.columns for col in ['whip', 'walks', 'innings_pitched']):
            # Note: WHIP calculation would need hits data which might not be available
            pass
        
        status = 'FAIL' if issues else 'PASS'
        
        return {
            'status': status,
            'issues': issues,
            'recommendations': recommendations,
            'consistency_checks': checks
        }
    
    def _check_batter_stats_consistency(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Check consistency rules specific to batter stats"""
        issues = []
        recommendations = []
        checks = {}
        
        # Check batting average consistency
        if all(col in df.columns for col in ['batting_average', 'hits', 'at_bats']):
            valid_records = (df['at_bats'] > 0) & df['batting_average'].notna()
            if valid_records.sum() > 0:
                calculated_avg = df.loc[valid_records, 'hits'] / df.loc[valid_records, 'at_bats']
                avg_diff = abs(df.loc[valid_records, 'batting_average'] - calculated_avg)
                inconsistent_avg = (avg_diff > 0.001).sum()  # Allow small rounding differences
                
                checks['inconsistent_batting_avg'] = int(inconsistent_avg)
                
                if inconsistent_avg > 0:
                    issues.append(f"Found {inconsistent_avg} records with inconsistent batting averages")
                    recommendations.append("Review batting average calculations")
        
        # Check OPS consistency
        if all(col in df.columns for col in ['ops', 'on_base_percentage', 'slugging_percentage']):
            valid_records = df['ops'].notna() & df['on_base_percentage'].notna() & df['slugging_percentage'].notna()
            if valid_records.sum() > 0:
                calculated_ops = (df.loc[valid_records, 'on_base_percentage'] + 
                                df.loc[valid_records, 'slugging_percentage'])
                ops_diff = abs(df.loc[valid_records, 'ops'] - calculated_ops)
                inconsistent_ops = (ops_diff > 0.001).sum()
                
                checks['inconsistent_ops'] = int(inconsistent_ops)
                
                if inconsistent_ops > 0:
                    issues.append(f"Found {inconsistent_ops} records with inconsistent OPS calculations")
                    recommendations.append("Review OPS calculations")
        
        status = 'FAIL' if issues else 'PASS'
        
        return {
            'status': status,
            'issues': issues,
            'recommendations': recommendations,
            'consistency_checks': checks
        }
    
    def _store_quality_metrics(self, table_name: str, metrics: Dict[str, Any]):
        """Store quality metrics in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                for metric_type, metric_data in metrics.items():
                    if isinstance(metric_data, dict) and 'status' in metric_data:
                        # Store main metric
                        if metric_type == 'completeness':
                            value = metric_data.get('overall_completeness', 0)
                            threshold = self.config['thresholds']['min_data_completeness']
                        elif metric_type == 'duplicates':
                            value = metric_data.get('duplicate_rate', 0)
                            threshold = self.config['thresholds']['max_duplicate_rate']
                        elif metric_type == 'outliers':
                            value = metric_data.get('overall_outlier_rate', 0)
                            threshold = self.config['thresholds']['max_outlier_rate']
                        else:
                            value = 1.0 if metric_data['status'] == 'PASS' else 0.0
                            threshold = None
                        
                        cursor.execute("""
                            INSERT INTO data_quality_metrics 
                            (table_name, metric_type, metric_value, threshold_value, status, details)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            table_name,
                            metric_type,
                            value,
                            threshold,
                            metric_data['status'],
                            json.dumps(metric_data)
                        ))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to store quality metrics: {str(e)}")
    
    def _log_quality_check_results(self, results: Dict[str, Any]):
        """Log quality check results to file"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = self.quality_log_path / f"quality_check_{timestamp}.json"
            
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
            
            logger.info(f"Quality check results logged to {log_file}")
            
        except Exception as e:
            logger.error(f"Failed to log quality check results: {str(e)}")
    
    def _send_quality_alert(self, results: Dict[str, Any]):
        """Send quality alert via email if configured"""
        if not self.config['alerts']['enabled'] or not self.config['alerts']['email_recipients']:
            return
        
        try:
            # Create alert record
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO data_quality_alerts 
                    (alert_type, severity, message, table_name)
                    VALUES (?, ?, ?, ?)
                """, (
                    'QUALITY_CHECK_FAILED',
                    'HIGH',
                    f"Data quality check failed with {len(results['issues_found'])} issues",
                    ', '.join(results['tables_checked'])
                ))
                conn.commit()
            
            # Send email if SMTP is configured
            if self.config['alerts']['smtp_server']:
                self._send_email_alert(results)
            
        except Exception as e:
            logger.error(f"Failed to send quality alert: {str(e)}")
    
    def _send_email_alert(self, results: Dict[str, Any]):
        """Send email alert"""
        if not EMAIL_AVAILABLE:
            logger.warning("Email functionality not available - skipping email alert")
            return
            
        try:
            smtp_config = self.config['alerts']
            
            msg = MimeMultipart()
            msg['From'] = smtp_config['smtp_username']
            msg['To'] = ', '.join(smtp_config['email_recipients'])
            msg['Subject'] = 'Data Quality Alert - Issues Detected'
            
            body = f"""
            Data Quality Check Alert
            
            Timestamp: {results['timestamp']}
            Overall Status: {results['overall_status']}
            Tables Checked: {', '.join(results['tables_checked'])}
            
            Issues Found:
            {chr(10).join(f"- {issue}" for issue in results['issues_found'])}
            
            Recommendations:
            {chr(10).join(f"- {rec}" for rec in results['recommendations'])}
            
            Please review the data quality issues and take appropriate action.
            """
            
            msg.attach(MimeText(body, 'plain'))
            
            server = smtplib.SMTP(smtp_config['smtp_server'], smtp_config['smtp_port'])
            server.starttls()
            server.login(smtp_config['smtp_username'], smtp_config['smtp_password'])
            server.send_message(msg)
            server.quit()
            
            logger.info("Quality alert email sent successfully")
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {str(e)}")
    
    def generate_quality_report(self, days: int = 7) -> Dict[str, Any]:
        """
        データ品質レポートを生成
        Generate comprehensive data quality report
        
        Args:
            days: Number of days to include in report
            
        Returns:
            Dictionary containing quality report
        """
        logger.info(f"Generating quality report for last {days} days")
        
        report = {
            'report_period': {
                'start_date': (datetime.now() - timedelta(days=days)).isoformat(),
                'end_date': datetime.now().isoformat(),
                'days': days
            },
            'summary': {},
            'metrics_trend': {},
            'alerts_summary': {},
            'cleaning_summary': {},
            'recommendations': []
        }
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get summary metrics
                report['summary'] = self._get_quality_summary(conn, days)
                
                # Get metrics trends
                report['metrics_trend'] = self._get_metrics_trend(conn, days)
                
                # Get alerts summary
                report['alerts_summary'] = self._get_alerts_summary(conn, days)
                
                # Get cleaning summary
                report['cleaning_summary'] = self._get_cleaning_summary(conn, days)
                
                # Generate recommendations
                report['recommendations'] = self._generate_recommendations(report)
                
        except Exception as e:
            logger.error(f"Failed to generate quality report: {str(e)}")
            report['error'] = str(e)
        
        return report
    
    def _get_quality_summary(self, conn: sqlite3.Connection, days: int) -> Dict[str, Any]:
        """Get quality summary metrics"""
        cursor = conn.cursor()
        
        # Get latest metrics for each table
        cursor.execute("""
            SELECT table_name, metric_type, metric_value, status
            FROM data_quality_metrics
            WHERE timestamp >= datetime('now', '-{} days')
            ORDER BY timestamp DESC
        """.format(days))
        
        metrics = cursor.fetchall()
        
        summary = {
            'total_checks': len(metrics),
            'passed_checks': len([m for m in metrics if m[3] == 'PASS']),
            'failed_checks': len([m for m in metrics if m[3] == 'FAIL']),
            'tables_monitored': len(set(m[0] for m in metrics)),
            'overall_health_score': 0.0
        }
        
        if summary['total_checks'] > 0:
            summary['overall_health_score'] = summary['passed_checks'] / summary['total_checks']
        
        return summary
    
    def _get_metrics_trend(self, conn: sqlite3.Connection, days: int) -> Dict[str, Any]:
        """Get metrics trend over time"""
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT DATE(timestamp) as date, 
                   AVG(CASE WHEN status = 'PASS' THEN 1.0 ELSE 0.0 END) as pass_rate,
                   COUNT(*) as total_checks
            FROM data_quality_metrics
            WHERE timestamp >= datetime('now', '-{} days')
            GROUP BY DATE(timestamp)
            ORDER BY date
        """.format(days))
        
        trend_data = cursor.fetchall()
        
        return {
            'daily_pass_rates': [{'date': row[0], 'pass_rate': row[1], 'total_checks': row[2]} 
                               for row in trend_data]
        }
    
    def _get_alerts_summary(self, conn: sqlite3.Connection, days: int) -> Dict[str, Any]:
        """Get alerts summary"""
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT alert_type, severity, COUNT(*) as count
            FROM data_quality_alerts
            WHERE timestamp >= datetime('now', '-{} days')
            GROUP BY alert_type, severity
        """.format(days))
        
        alerts = cursor.fetchall()
        
        return {
            'total_alerts': sum(row[2] for row in alerts),
            'alerts_by_type': [{'type': row[0], 'severity': row[1], 'count': row[2]} 
                             for row in alerts]
        }
    
    def _get_cleaning_summary(self, conn: sqlite3.Connection, days: int) -> Dict[str, Any]:
        """Get data cleaning summary"""
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT table_name, operation, 
                   SUM(records_modified) as total_modified,
                   COUNT(*) as operation_count
            FROM data_cleaning_log
            WHERE timestamp >= datetime('now', '-{} days')
            GROUP BY table_name, operation
        """.format(days))
        
        cleaning_data = cursor.fetchall()
        
        return {
            'total_records_cleaned': sum(row[2] for row in cleaning_data),
            'cleaning_operations': [{'table': row[0], 'operation': row[1], 
                                   'records_modified': row[2], 'count': row[3]} 
                                  for row in cleaning_data]
        }
    
    def _generate_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on report data"""
        recommendations = []
        
        # Check overall health score
        health_score = report['summary'].get('overall_health_score', 0)
        if health_score < 0.8:
            recommendations.append("Overall data quality health is below 80%. Review and address failing quality checks.")
        
        # Check alert frequency
        total_alerts = report['alerts_summary'].get('total_alerts', 0)
        if total_alerts > 10:
            recommendations.append("High number of quality alerts detected. Consider reviewing data collection processes.")
        
        # Check cleaning frequency
        total_cleaned = report['cleaning_summary'].get('total_records_cleaned', 0)
        if total_cleaned > 1000:
            recommendations.append("Large number of records required cleaning. Review data sources for quality issues.")
        
        # Check trend
        daily_rates = report['metrics_trend'].get('daily_pass_rates', [])
        if len(daily_rates) >= 2:
            recent_rate = daily_rates[-1]['pass_rate']
            older_rate = daily_rates[0]['pass_rate']
            if recent_rate < older_rate - 0.1:
                recommendations.append("Data quality appears to be declining. Investigate recent changes to data sources.")
        
        if not recommendations:
            recommendations.append("Data quality appears to be stable. Continue monitoring.")
        
        return recommendations
    
    def log_cleaning_operation(self, table_name: str, operation: str, 
                             records_before: int, records_after: int, 
                             details: str = None):
        """
        データクリーニング操作をログに記録
        Log data cleaning operation
        
        Args:
            table_name: Name of table that was cleaned
            operation: Type of cleaning operation
            records_before: Number of records before cleaning
            records_after: Number of records after cleaning
            details: Additional details about the operation
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO data_cleaning_log 
                    (table_name, operation, records_before, records_after, records_modified, details)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    table_name,
                    operation,
                    records_before,
                    records_after,
                    records_before - records_after,
                    details
                ))
                conn.commit()
                
            logger.info(f"Logged cleaning operation: {operation} on {table_name}")
            
        except Exception as e:
            logger.error(f"Failed to log cleaning operation: {str(e)}")
    
    def get_quality_dashboard_data(self) -> Dict[str, Any]:
        """
        品質ダッシュボード用のデータを取得
        Get data for quality dashboard
        
        Returns:
            Dictionary containing dashboard data
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get latest metrics for each table/metric combination
                cursor.execute("""
                    SELECT table_name, metric_type, metric_value, status, timestamp
                    FROM data_quality_metrics qm1
                    WHERE timestamp = (
                        SELECT MAX(timestamp)
                        FROM data_quality_metrics qm2
                        WHERE qm2.table_name = qm1.table_name 
                        AND qm2.metric_type = qm1.metric_type
                    )
                    ORDER BY table_name, metric_type
                """)
                
                current_metrics = cursor.fetchall()
                
                # Get recent alerts
                cursor.execute("""
                    SELECT alert_type, severity, message, timestamp, resolved
                    FROM data_quality_alerts
                    WHERE timestamp >= datetime('now', '-7 days')
                    ORDER BY timestamp DESC
                    LIMIT 10
                """)
                
                recent_alerts = cursor.fetchall()
                
                # Get quality trend (last 30 days)
                cursor.execute("""
                    SELECT DATE(timestamp) as date,
                           AVG(CASE WHEN status = 'PASS' THEN 1.0 ELSE 0.0 END) as pass_rate
                    FROM data_quality_metrics
                    WHERE timestamp >= datetime('now', '-30 days')
                    GROUP BY DATE(timestamp)
                    ORDER BY date
                """)
                
                quality_trend = cursor.fetchall()
                
                return {
                    'current_metrics': [
                        {
                            'table_name': row[0],
                            'metric_type': row[1],
                            'metric_value': row[2],
                            'status': row[3],
                            'timestamp': row[4]
                        }
                        for row in current_metrics
                    ],
                    'recent_alerts': [
                        {
                            'alert_type': row[0],
                            'severity': row[1],
                            'message': row[2],
                            'timestamp': row[3],
                            'resolved': bool(row[4])
                        }
                        for row in recent_alerts
                    ],
                    'quality_trend': [
                        {
                            'date': row[0],
                            'pass_rate': row[1]
                        }
                        for row in quality_trend
                    ]
                }
                
        except Exception as e:
            logger.error(f"Failed to get dashboard data: {str(e)}")
            return {'error': str(e)}