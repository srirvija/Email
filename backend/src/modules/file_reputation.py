import os
import hashlib
import logging
import requests
import json
from typing import Dict, Any, List, Optional
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import time

# SQLAlchemy Base for ORM
Base = declarative_base()

class FileReputationRecord(Base):
    """
    Database model for storing file reputation check results
    """
    __tablename__ = 'file_reputation_records'

    id = Column(Integer, primary_key=True)
    file_hash = Column(String, unique=True, index=True)
    filename = Column(String)
    file_size = Column(Integer)
    results = Column(JSON)
    checked_at = Column(DateTime, default=datetime.utcnow)
    overall_verdict = Column(String)  # 'clean', 'suspicious', 'malicious'

class FileReputationChecker:
    """
    Comprehensive file reputation checking service
    """
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize FileReputationChecker
        
        :param config: Configuration dictionary
        """
        # Logging setup
        self.logger = logging.getLogger('file_reputation')
        self.logger.setLevel(logging.INFO)
        log_dir = '/var/log/smtp-checker'
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(os.path.join(log_dir, 'file_reputation.log'))
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        self.logger.addHandler(file_handler)

        # Database setup
        db_path = config.get('REPUTATION_DB_PATH', '/var/smtp-checker/file_reputation.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)

        # API Configuration
        self.virustotal_api_key = config.get('VIRUSTOTAL_API_KEY')
        self.cisco_talos_api_key = config.get('CISCO_TALOS_API_KEY')
        self.metadefender_api_key = config.get('METADEFENDER_API_KEY')
        self.kaspersky_tip_api_key = config.get('KASPERSKY_TIP_API_KEY')

        # Caching configuration
        self.cache_duration = config.get('REPUTATION_CACHE_DAYS', 7)

    def _calculate_file_hashes(self, filepath: str) -> Dict[str, str]:
        """
        Calculate file hashes (MD5, SHA-1, SHA-256)
        
        :param filepath: Path to the file
        :return: Dictionary of file hashes
        """
        hashes = {'md5': hashlib.md5(), 'sha1': hashlib.sha1(), 'sha256': hashlib.sha256()}
        
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                for hash_obj in hashes.values():
                    hash_obj.update(chunk)
        
        return {name: hash_obj.hexdigest() for name, hash_obj in hashes.items()}

    def _check_cache(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """
        Check if file reputation is cached and not expired
        
        :param file_hash: File hash to check
        :return: Cached results or None
        """
        session = self.SessionLocal()
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=self.cache_duration)
            cached_record = session.query(FileReputationRecord).filter(
                FileReputationRecord.file_hash == file_hash,
                FileReputationRecord.checked_at > cutoff_date
            ).first()
            
            return cached_record.results if cached_record else None
        except Exception as e:
            self.logger.error(f"Cache check error: {str(e)}")
            return None
        finally:
            session.close()

    def _save_reputation_result(self, filepath: str, hashes: Dict[str, str], results: Dict[str, Any]) -> None:
        """
        Save reputation check results to database
        
        :param filepath: Path to the file
        :param hashes: File hashes
        :param results: Reputation check results
        """
        session = self.SessionLocal()
        try:
            # Determine overall verdict
            verdicts = [result.get('verdict', 'unknown') for result in results.values()]
            if 'malicious' in verdicts:
                overall_verdict = 'malicious'
            elif 'suspicious' in verdicts:
                overall_verdict = 'suspicious'
            else:
                overall_verdict = 'clean'

            # Create reputation record
            record = FileReputationRecord(
                file_hash=hashes['sha256'],
                filename=os.path.basename(filepath),
                file_size=os.path.getsize(filepath),
                results=results,
                overall_verdict=overall_verdict
            )

            session.add(record)
            session.commit()
            self.logger.info(f"Saved reputation for {filepath}: {overall_verdict}")
        except Exception as e:
            session.rollback()
            self.logger.error(f"Failed to save reputation: {str(e)}")
        finally:
            session.close()

    def _virustotal_check(self, file_hash: str) -> Dict[str, Any]:
        """
        Check file reputation using VirusTotal
        
        :param file_hash: File hash to check
        :return: VirusTotal reputation results
        """
        if not self.virustotal_api_key:
            return {'verdict': 'unknown', 'details': 'No API key'}

        try:
            url = f'https://www.virustotal.com/api/v3/files/{file_hash}'
            headers = {
                'x-apikey': self.virustotal_api_key,
                'Accept': 'application/json'
            }
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                stats = data.get('data', {}).get('attributes', {}).get('last_analysis_stats', {})
                
                # Determine verdict based on malicious/suspicious detections
                if stats.get('malicious', 0) > 0:
                    verdict = 'malicious'
                elif stats.get('suspicious', 0) > 0:
                    verdict = 'suspicious'
                else:
                    verdict = 'clean'
                
                return {
                    'verdict': verdict,
                    'details': stats,
                    'permalink': data.get('data', {}).get('links', {}).get('self')
                }
            else:
                return {'verdict': 'unknown', 'details': f'API error: {response.status_code}'}
        except Exception as e:
            self.logger.error(f"VirusTotal API error: {str(e)}")
            return {'verdict': 'unknown', 'details': str(e)}

    def _cisco_talos_check(self, file_hash: str) -> Dict[str, Any]:
        """
        Check file reputation using Cisco Talos
        
        :param file_hash: File hash to check
        :return: Cisco Talos reputation results
        """
        if not self.cisco_talos_api_key:
            return {'verdict': 'unknown', 'details': 'No API key'}

        try:
            url = f'https://api.talosintelligence.com/v3/file_reputation'
            headers = {
                'Authorization': f'Bearer {self.cisco_talos_api_key}',
                'Content-Type': 'application/json'
            }
            payload = {'hash': file_hash}
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                reputation = data.get('reputation', 'unknown')
                
                # Map Talos reputation to our verdicts
                if reputation in ['malicious', 'high_risk']:
                    verdict = 'malicious'
                elif reputation in ['suspicious', 'moderate_risk']:
                    verdict = 'suspicious'
                else:
                    verdict = 'clean'
                
                return {
                    'verdict': verdict,
                    'details': data,
                    'reputation': reputation
                }
            else:
                return {'verdict': 'unknown', 'details': f'API error: {response.status_code}'}
        except Exception as e:
            self.logger.error(f"Cisco Talos API error: {str(e)}")
            return {'verdict': 'unknown', 'details': str(e)}

    def _metadefender_check(self, file_hash: str) -> Dict[str, Any]:
        """
        Check file reputation using MetaDefender
        
        :param file_hash: File hash to check
        :return: MetaDefender reputation results
        """
        if not self.metadefender_api_key:
            return {'verdict': 'unknown', 'details': 'No API key'}

        try:
            url = f'https://api.metadefender.com/v4/hash/{file_hash}'
            headers = {
                'apikey': self.metadefender_api_key,
                'Accept': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                scan_results = data.get('scan_results', {})
                
                # Count detections
                malicious_count = scan_results.get('total_detected_avs', 0)
                total_avs = scan_results.get('total_avs', 0)
                
                # Determine verdict
                if malicious_count > 0:
                    verdict = 'malicious' if malicious_count / total_avs > 0.5 else 'suspicious'
                else:
                    verdict = 'clean'
                
                return {
                    'verdict': verdict,
                    'details': {
                        'malicious_count': malicious_count,
                        'total_avs': total_avs,
                        'scan_results': scan_results
                    }
                }
            else:
                return {'verdict': 'unknown', 'details': f'API error: {response.status_code}'}
        except Exception as e:
            self.logger.error(f"MetaDefender API error: {str(e)}")
            return {'verdict': 'unknown', 'details': str(e)}

    def _kaspersky_tip_check(self, file_hash: str) -> Dict[str, Any]:
        """
        Check file reputation using Kaspersky Threat Intelligence Portal
        
        :param file_hash: File hash to check
        :return: Kaspersky TIP reputation results
        """
        if not self.kaspersky_tip_api_key:
            return {'verdict': 'unknown', 'details': 'No API key'}

        try:
            url = 'https://tip.kaspersky.com/api/v1/file_reputation'
            headers = {
                'Authorization': f'Bearer {self.kaspersky_tip_api_key}',
                'Content-Type': 'application/json'
            }
            payload = {'hash': file_hash}
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                risk_level = data.get('risk_level', 'unknown')
                
                # Map Kaspersky risk levels
                if risk_level in ['high', 'critical']:
                    verdict = 'malicious'
                elif risk_level in ['medium', 'low']:
                    verdict = 'suspicious'
                else:
                    verdict = 'clean'
                
                return {
                    'verdict': verdict,
                    'details': {
                        'risk_level': risk_level,
                        'additional_info': data
                    }
                }
            else:
                return {'verdict': 'unknown', 'details': f'API error: {response.status_code}'}
        except Exception as e:
            self.logger.error(f"Kaspersky TIP API error: {str(e)}")
            return {'verdict': 'unknown', 'details': str(e)}

    def check_file_reputation(self, filepath: str) -> Dict[str, Any]:
        """
        Perform comprehensive file reputation check
        
        :param filepath: Path to the file to check
        :return: Comprehensive reputation check results
        """
        # Validate file existence and size
        if not os.path.exists(filepath):
            return {'error': 'File not found'}
        
        max_file_size = int(os.getenv('MAX_REPUTATION_CHECK_SIZE_MB', 100)) * 1024 * 1024
        if os.path.getsize(filepath) > max_file_size:
            return {'error': 'File too large for reputation check'}

        # Calculate file hashes
        hashes = self._calculate_file_hashes(filepath)
        file_hash = hashes['sha256']

        # Check cache first
        cached_results = self._check_cache(file_hash)
        if cached_results:
            self.logger.info(f"Using cached reputation for {filepath}")
            return cached_results

        # Perform reputation checks
        results = {
            'virustotal': self._virustotal_check(file_hash),
            'cisco_talos': self._cisco_talos_check(file_hash),
            'metadefender': self._metadefender_check(file_hash),
            'kaspersky_tip': self._kaspersky_tip_check(file_hash)
        }

        # Save results to database
        self._save_reputation_result(filepath, hashes, results)

        return results

def load_reputation_config() -> Dict[str, Any]:
    """
    Load file reputation configuration from environment variables
    """
    return {
        'VIRUSTOTAL_API_KEY': os.getenv('VIRUSTOTAL_API_KEY'),
        'CISCO_TALOS_API_KEY': os.getenv('CISCO_TALOS_API_KEY'),
        'METADEFENDER_API_KEY': os.getenv('METADEFENDER_API_KEY'),
        'KASPERSKY_TIP_API_KEY': os.getenv('KASPERSKY_TIP_API_KEY'),
        'REPUTATION_DB_PATH': os.getenv('REPUTATION_DB_PATH', '/var/smtp-checker/file_reputation.db'),
        'REPUTATION_CACHE_DAYS': int(os.getenv('REPUTATION_CACHE_DAYS', 7))
    }
