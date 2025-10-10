"""
データ検証とクリーニング機能
Data validation and cleaning utilities
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import re

logger = logging.getLogger(__name__)

class DataValidator:
    """
    データ検証とクリーニングを行うクラス
    Data validation and cleaning utility class
    """
    
    def __init__(self):
        """Initialize data validator"""
        self.validation_rules = self._setup_validation_rules()
        self.cleaning_rules = self._setup_cleaning_rules()
    
    def validate_draft_data(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        ドラフトデータの包括的な検証
        Comprehensive validation of draft data
        
        Args:
            data: Draft data DataFrame to validate
            
        Returns:
            Tuple of (validated_data, validation_report)
        """
        if data.empty:
            return data, {'status': 'empty', 'errors': [], 'warnings': []}
        
        logger.info("Starting comprehensive draft data validation")
        
        validation_report = {
            'original_count': len(data),
            'errors': [],
            'warnings': [],
            'cleaned_count': 0,
            'status': 'success'
        }
        
        validated_data = data.copy()
        
        # First apply cleaning rules
        validated_data = self.clean_draft_data(validated_data)
        
        # Then apply validation rules
        for rule_name, rule_func in self.validation_rules.items():
            try:
                validated_data, rule_report = rule_func(validated_data)
                if rule_report.get('errors'):
                    validation_report['errors'].extend(rule_report['errors'])
                if rule_report.get('warnings'):
                    validation_report['warnings'].extend(rule_report['warnings'])
                    
            except Exception as e:
                error_msg = f"Validation rule '{rule_name}' failed: {str(e)}"
                logger.error(error_msg)
                validation_report['errors'].append(error_msg)
        
        validation_report['cleaned_count'] = len(validated_data)
        validation_report['removed_count'] = validation_report['original_count'] - validation_report['cleaned_count']
        
        if validation_report['errors']:
            validation_report['status'] = 'error'
        elif validation_report['warnings']:
            validation_report['status'] = 'warning'
        
        logger.info(f"Validation complete: {validation_report['cleaned_count']}/{validation_report['original_count']} records valid")
        
        return validated_data, validation_report
    
    def clean_draft_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        ドラフトデータのクリーニング
        Clean draft data
        
        Args:
            data: Draft data to clean
            
        Returns:
            Cleaned DataFrame
        """
        if data.empty:
            return data
        
        logger.info("Starting draft data cleaning")
        
        cleaned_data = data.copy()
        
        # Apply cleaning rules
        for rule_name, rule_func in self.cleaning_rules.items():
            try:
                cleaned_data = rule_func(cleaned_data)
            except Exception as e:
                logger.error(f"Cleaning rule '{rule_name}' failed: {str(e)}")
                continue
        
        logger.info(f"Data cleaning complete: {len(cleaned_data)} records")
        
        return cleaned_data
    
    def _setup_validation_rules(self) -> Dict:
        """Set up validation rules"""
        return {
            'required_fields': self._validate_required_fields,
            'year_validation': self._validate_year_field,
            'round_validation': self._validate_round_field,
            'player_name_validation': self._validate_player_name,
            'team_validation': self._validate_team_field,
            'position_validation': self._validate_position_field,
            'duplicate_validation': self._validate_duplicates
        }
    
    def _setup_cleaning_rules(self) -> Dict:
        """Set up cleaning rules"""
        return {
            'trim_strings': self._clean_string_fields,
            'standardize_positions': self._standardize_positions,
            'standardize_teams': self._standardize_teams,
            'clean_numeric_fields': self._clean_numeric_fields,
            'remove_invalid_characters': self._remove_invalid_characters
        }
    
    def _validate_required_fields(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate required fields are present and not null"""
        required_fields = ['year', 'round', 'player_name', 'team']
        report = {'errors': [], 'warnings': []}
        
        # Check if required columns exist
        missing_columns = [col for col in required_fields if col not in data.columns]
        if missing_columns:
            report['errors'].append(f"Missing required columns: {missing_columns}")
            return data, report
        
        # Remove rows with null values in required fields
        original_count = len(data)
        cleaned_data = data.dropna(subset=required_fields)
        removed_count = original_count - len(cleaned_data)
        
        if removed_count > 0:
            report['warnings'].append(f"Removed {removed_count} rows with missing required fields")
        
        return cleaned_data, report
    
    def _validate_year_field(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate year field"""
        report = {'errors': [], 'warnings': []}
        
        if 'year' not in data.columns:
            return data, report
        
        # Convert to numeric
        data['year'] = pd.to_numeric(data['year'], errors='coerce')
        
        # Remove rows with invalid years
        current_year = datetime.now().year
        valid_years = (data['year'] >= 1936) & (data['year'] <= current_year)
        
        invalid_count = (~valid_years).sum()
        if invalid_count > 0:
            report['warnings'].append(f"Removed {invalid_count} rows with invalid years")
        
        cleaned_data = data[valid_years].copy()
        cleaned_data['year'] = cleaned_data['year'].astype(int)
        
        return cleaned_data, report
    
    def _validate_round_field(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate round field"""
        report = {'errors': [], 'warnings': []}
        
        if 'round' not in data.columns:
            return data, report
        
        # Convert to numeric
        data['round'] = pd.to_numeric(data['round'], errors='coerce')
        
        # Remove rows with invalid rounds
        valid_rounds = (data['round'] >= 1) & (data['round'] <= 20)
        
        invalid_count = (~valid_rounds).sum()
        if invalid_count > 0:
            report['warnings'].append(f"Removed {invalid_count} rows with invalid rounds")
        
        cleaned_data = data[valid_rounds].copy()
        cleaned_data['round'] = cleaned_data['round'].astype(int)
        
        return cleaned_data, report
    
    def _validate_player_name(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate player name field"""
        report = {'errors': [], 'warnings': []}
        
        if 'player_name' not in data.columns:
            return data, report
        
        # Remove rows with empty or whitespace-only names
        original_count = len(data)
        data['player_name'] = data['player_name'].astype(str).str.strip()
        cleaned_data = data[data['player_name'] != ''].copy()
        
        removed_count = original_count - len(cleaned_data)
        if removed_count > 0:
            report['warnings'].append(f"Removed {removed_count} rows with invalid player names")
        
        return cleaned_data, report
    
    def _validate_team_field(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate team field"""
        report = {'errors': [], 'warnings': []}
        
        if 'team' not in data.columns:
            return data, report
        
        # List of valid NPB teams (including historical names)
        valid_teams = {
            '巨人', '読売', '読売ジャイアンツ',
            'ヤクルト', 'ヤクルトスワローズ', '東京ヤクルトスワローズ',
            '阪神', '阪神タイガース',
            '中日', '中日ドラゴンズ',
            '広島', '広島カープ', '広島東洋カープ',
            'DeNA', '横浜DeNA', '横浜',
            'ソフトバンク', 'ソフトバンクホークス', '福岡ソフトバンクホークス', 'ダイエー',
            '日本ハム', '日本ハムファイターズ', '北海道日本ハムファイターズ',
            'ロッテ', '千葉ロッテマリーンズ',
            '西武', '西武ライオンズ', '埼玉西武ライオンズ',
            'オリックス', 'オリックスバファローズ', '近鉄',
            '楽天', '東北楽天ゴールデンイーグルス'
        }
        
        # Clean team names
        data['team'] = data['team'].astype(str).str.strip()
        
        # Check for invalid teams
        invalid_teams = ~data['team'].isin(valid_teams)
        invalid_count = invalid_teams.sum()
        
        if invalid_count > 0:
            unique_invalid = data[invalid_teams]['team'].unique()
            report['warnings'].append(f"Found {invalid_count} rows with unrecognized teams: {list(unique_invalid)}")
        
        return data, report
    
    def _validate_position_field(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate position field"""
        report = {'errors': [], 'warnings': []}
        
        if 'position' not in data.columns:
            return data, report
        
        valid_positions = {'投手', '捕手', '内野手', '外野手', 'P', 'C', 'IF', 'OF'}
        
        # Check for invalid positions
        data['position'] = data['position'].astype(str).str.strip()
        invalid_positions = ~data['position'].isin(valid_positions) & (data['position'] != '')
        invalid_count = invalid_positions.sum()
        
        if invalid_count > 0:
            unique_invalid = data[invalid_positions]['position'].unique()
            report['warnings'].append(f"Found {invalid_count} rows with unrecognized positions: {list(unique_invalid)}")
        
        return data, report
    
    def _validate_duplicates(self, data: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Check for and remove duplicate records"""
        report = {'errors': [], 'warnings': []}
        
        # Check for duplicates based on year, round, and player_name
        if all(col in data.columns for col in ['year', 'round', 'player_name']):
            original_count = len(data)
            cleaned_data = data.drop_duplicates(subset=['year', 'round', 'player_name'], keep='first')
            duplicate_count = original_count - len(cleaned_data)
            
            if duplicate_count > 0:
                report['warnings'].append(f"Removed {duplicate_count} duplicate records")
            
            return cleaned_data, report
        
        return data, report
    
    def _clean_string_fields(self, data: pd.DataFrame) -> pd.DataFrame:
        """Clean string fields by trimming whitespace"""
        string_columns = data.select_dtypes(include=['object']).columns
        
        for col in string_columns:
            data[col] = data[col].astype(str).str.strip()
            data[col] = data[col].replace('nan', '')
        
        return data
    
    def _standardize_positions(self, data: pd.DataFrame) -> pd.DataFrame:
        """Standardize position names"""
        if 'position' not in data.columns:
            return data
        
        position_mapping = {
            'P': '投手', 'ピッチャー': '投手', 'pitcher': '投手',
            'C': '捕手', 'キャッチャー': '捕手', 'catcher': '捕手',
            'IF': '内野手', 'infielder': '内野手',
            '一塁手': '内野手', '1B': '内野手', 'first': '内野手',
            '二塁手': '内野手', '2B': '内野手', 'second': '内野手',
            '三塁手': '内野手', '3B': '内野手', 'third': '内野手',
            '遊撃手': '内野手', 'SS': '内野手', 'short': '内野手',
            'OF': '外野手', 'outfielder': '外野手',
            '左翼手': '外野手', 'LF': '外野手', 'left': '外野手',
            '中堅手': '外野手', 'CF': '外野手', 'center': '外野手',
            '右翼手': '外野手', 'RF': '外野手', 'right': '外野手'
        }
        
        data['position'] = data['position'].map(position_mapping).fillna(data['position'])
        
        return data
    
    def _standardize_teams(self, data: pd.DataFrame) -> pd.DataFrame:
        """Standardize team names"""
        if 'team' not in data.columns:
            return data
        
        team_mapping = {
            '読売': '巨人', '読売ジャイアンツ': '巨人',
            'ヤクルトスワローズ': 'ヤクルト', '東京ヤクルトスワローズ': 'ヤクルト',
            '阪神タイガース': '阪神',
            '中日ドラゴンズ': '中日',
            '広島カープ': '広島', '広島東洋カープ': '広島',
            '横浜DeNA': 'DeNA', '横浜': 'DeNA',
            'ソフトバンクホークス': 'ソフトバンク', '福岡ソフトバンクホークス': 'ソフトバンク', 'ダイエー': 'ソフトバンク',
            '日本ハムファイターズ': '日本ハム', '北海道日本ハムファイターズ': '日本ハム',
            '千葉ロッテマリーンズ': 'ロッテ',
            '西武ライオンズ': '西武', '埼玉西武ライオンズ': '西武',
            'オリックスバファローズ': 'オリックス', '近鉄': 'オリックス',
            '東北楽天ゴールデンイーグルス': '楽天'
        }
        
        data['team'] = data['team'].map(team_mapping).fillna(data['team'])
        
        return data
    
    def _clean_numeric_fields(self, data: pd.DataFrame) -> pd.DataFrame:
        """Clean numeric fields"""
        numeric_fields = ['year', 'round', 'pick_number']
        
        for field in numeric_fields:
            if field in data.columns:
                data[field] = pd.to_numeric(data[field], errors='coerce')
        
        return data
    
    def _remove_invalid_characters(self, data: pd.DataFrame) -> pd.DataFrame:
        """Remove invalid characters from string fields"""
        string_columns = data.select_dtypes(include=['object']).columns
        
        for col in string_columns:
            # Remove control characters and normalize whitespace
            data[col] = data[col].astype(str).str.replace(r'[\x00-\x1f\x7f-\x9f]', '', regex=True)
            data[col] = data[col].str.replace(r'\s+', ' ', regex=True)
        
        return data