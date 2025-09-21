#!/usr/bin/env python
"""
Script 01: Download all mammography datasets from Kaggle
"""

import os
import sys
import json
import zipfile
import shutil
from pathlib import Path
from typing import Dict, Any
import kaggle
from kaggle.api.kaggle_api_extended import KaggleApi
from tqdm import tqdm

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from src.utils import (
    load_config, setup_logging, log_message, 
    ensure_dir_exists, get_file_size_mb, save_json
)


class DatasetDownloader:
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the dataset downloader"""
        self.config = load_config(config_path)
        self.logger = setup_logging()
        self.api = KaggleApi()
        self.api.authenticate()
        
        # Setup paths
        self.raw_data_path = Path(self.config['paths']['raw_data'])
        ensure_dir_exists(self.raw_data_path)
        
        # Download report
        self.download_report = {}
        
    def download_dataset(self, dataset_name: str, kaggle_slug: str, force: bool = False) -> bool:
        """
        Download a single dataset from Kaggle
        
        Args:
            dataset_name: Name of the dataset
            kaggle_slug: Kaggle dataset identifier
            force: Force re-download even if exists
            
        Returns:
            Success status
        """
        dataset_path = self.raw_data_path / dataset_name
        
        # Check if already downloaded
        if dataset_path.exists() and not force:
            log_message(f"Dataset {dataset_name} already exists, skipping download", 
                       level='info', logger=self.logger)
            
            # Still add to report
            self.download_report[dataset_name] = {
                'status': 'exists',
                'path': str(dataset_path),
                'size_mb': self._get_directory_size(dataset_path)
            }
            return True
        
        try:
            log_message(f"Downloading {dataset_name} from {kaggle_slug}", 
                       level='info', logger=self.logger)
            
            # Create temporary download directory
            temp_path = self.raw_data_path / f"{dataset_name}_temp"
            ensure_dir_exists(temp_path)
            
            # Download dataset
            self.api.dataset_download_files(
                dataset=kaggle_slug,
                path=str(temp_path),
                unzip=True,
                quiet=False
            )
            
            # Move to final location
            if dataset_path.exists():
                shutil.rmtree(dataset_path)
            temp_path.rename(dataset_path)
            
            # Get size and file count
            size_mb = self._get_directory_size(dataset_path)
            file_count = self._count_files(dataset_path)
            
            log_message(f"Successfully downloaded {dataset_name}: "
                       f"{file_count} files, {size_mb:.2f} MB", 
                       level='info', logger=self.logger)
            
            # Add to report
            self.download_report[dataset_name] = {
                'status': 'downloaded',
                'path': str(dataset_path),
                'size_mb': size_mb,
                'file_count': file_count,
                'kaggle_slug': kaggle_slug
            }
            
            return True
            
        except Exception as e:
            log_message(f"Error downloading {dataset_name}: {e}", 
                       level='error', logger=self.logger)
            
            # Clean up temp directory if exists
            temp_path = self.raw_data_path / f"{dataset_name}_temp"
            if temp_path.exists():
                shutil.rmtree(temp_path)
            
            # Add to report
            self.download_report[dataset_name] = {
                'status': 'failed',
                'error': str(e)
            }
            
            return False
    
    def _get_directory_size(self, directory: Path) -> float:
        """Get total size of directory in MB"""
        total_size = 0
        for path in directory.rglob('*'):
            if path.is_file():
                total_size += path.stat().st_size
        return total_size / (1024 * 1024)
    
    def _count_files(self, directory: Path) -> int:
        """Count total files in directory"""
        return sum(1 for _ in directory.rglob('*') if _.is_file())
    
    def download_all(self, skip_existing: bool = True):
        """Download all datasets sequentially"""
        datasets = self.config['datasets']
        
        log_message(f"Starting download of {len(datasets)} datasets", 
                   level='info', logger=self.logger)
        
        # Progress bar for all datasets
        with tqdm(total=len(datasets), desc="Downloading datasets") as pbar:
            for dataset_name, dataset_info in datasets.items():
                kaggle_slug = dataset_info['kaggle']
                
                success = self.download_dataset(
                    dataset_name, 
                    kaggle_slug,
                    force=not skip_existing
                )
                
                if not success:
                    log_message(f"Failed to download {dataset_name}, continuing with others",
                               level='warning', logger=self.logger)
                
                pbar.update(1)
        
        # Save download report
        report_path = self.raw_data_path / "download_report.json"
        save_json(self.download_report, report_path)
        
        log_message(f"Download report saved to {report_path}", 
                   level='info', logger=self.logger)
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print download summary"""
        print("\n" + "="*60)
        print("DOWNLOAD SUMMARY")
        print("="*60)
        
        total_size = 0
        successful = 0
        failed = 0
        existing = 0
        
        for dataset_name, info in self.download_report.items():
            status = info['status']
            
            if status == 'downloaded':
                successful += 1
                total_size += info['size_mb']
                print(f"✓ {dataset_name}: {info['size_mb']:.2f} MB, {info['file_count']} files")
            elif status == 'exists':
                existing += 1
                total_size += info['size_mb']
                print(f"• {dataset_name}: Already exists ({info['size_mb']:.2f} MB)")
            else:
                failed += 1
                print(f"✗ {dataset_name}: Failed - {info.get('error', 'Unknown error')}")
        
        print("="*60)
        print(f"Total datasets: {len(self.download_report)}")
        print(f"Downloaded: {successful}")
        print(f"Already existing: {existing}")
        print(f"Failed: {failed}")
        print(f"Total size: {total_size:.2f} MB ({total_size/1024:.2f} GB)")
        print("="*60)
    
    def verify_downloads(self):
        """Verify all downloads are complete"""
        log_message("Verifying downloads...", level='info', logger=self.logger)
        
        verification_results = {}
        
        for dataset_name in self.config['datasets'].keys():
            dataset_path = self.raw_data_path / dataset_name
            
            if dataset_path.exists():
                file_count = self._count_files(dataset_path)
                size_mb = self._get_directory_size(dataset_path)
                
                # Check for common issues
                issues = []
                
                # Check if directory is empty
                if file_count == 0:
                    issues.append("No files found")
                
                # Check for very small size (might indicate incomplete download)
                if size_mb < 1:
                    issues.append(f"Very small size: {size_mb:.2f} MB")
                
                verification_results[dataset_name] = {
                    'exists': True,
                    'file_count': file_count,
                    'size_mb': size_mb,
                    'issues': issues
                }
            else:
                verification_results[dataset_name] = {
                    'exists': False,
                    'issues': ['Dataset directory not found']
                }
        
        # Save verification results
        verify_path = self.raw_data_path / "verification_report.json"
        save_json(verification_results, verify_path)
        
        # Print results
        print("\n" + "="*60)
        print("VERIFICATION RESULTS")
        print("="*60)
        
        all_good = True
        for dataset_name, result in verification_results.items():
            if result['exists'] and not result['issues']:
                print(f"✓ {dataset_name}: OK ({result['file_count']} files, {result['size_mb']:.2f} MB)")
            else:
                all_good = False
                print(f"✗ {dataset_name}: Issues found - {', '.join(result['issues'])}")
        
        print("="*60)
        
        if all_good:
            print("All datasets verified successfully!")
        else:
            print("Some issues found. Please review the verification report.")
        
        return all_good


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Download mammography datasets from Kaggle")
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Path to configuration file')
    parser.add_argument('--force', action='store_true',
                       help='Force re-download even if datasets exist')
    parser.add_argument('--verify-only', action='store_true',
                       help='Only verify existing downloads')
    
    args = parser.parse_args()
    
    # Initialize downloader
    downloader = DatasetDownloader(args.config)
    
    if args.verify_only:
        # Just verify existing downloads
        downloader.verify_downloads()
    else:
        # Download all datasets
        downloader.download_all(skip_existing=not args.force)
        
        # Verify downloads
        downloader.verify_downloads()
    
    print("\nDownload script completed!")


if __name__ == "__main__":
    main()