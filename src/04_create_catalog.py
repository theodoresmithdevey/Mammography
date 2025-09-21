#!/usr/bin/env python
"""
Script 04: Create unified catalog for all datasets
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple
from sklearn.model_selection import train_test_split
from collections import Counter

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from src.utils import (
    load_config, setup_logging, log_message, ensure_dir_exists
)


class CatalogCreator:
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the catalog creator"""
        self.config = load_config(config_path)
        self.logger = setup_logging()
        
        # Setup paths
        self.processed_data_path = Path(self.config['paths']['processed_data'])
        self.catalog_path = Path(self.config['paths']['catalog'])
        
        # Split configuration
        self.split_config = self.config['split_config']
        
    def load_dataset_catalogs(self) -> pd.DataFrame:
        """Load all individual dataset catalogs"""
        all_catalogs = []
        
        for dataset_name in self.config['datasets'].keys():
            catalog_file = self.processed_data_path / dataset_name / f"{dataset_name}_catalog.csv"
            
            if catalog_file.exists():
                df = pd.read_csv(catalog_file)
                all_catalogs.append(df)
                log_message(f"Loaded catalog for {dataset_name}: {len(df)} images", 
                           level='info', logger=self.logger)
            else:
                log_message(f"Catalog not found for {dataset_name}", 
                           level='warning', logger=self.logger)
        
        if all_catalogs:
            unified_catalog = pd.concat(all_catalogs, ignore_index=True)
            log_message(f"Total images in unified catalog: {len(unified_catalog)}", 
                       level='info', logger=self.logger)
            return unified_catalog
        else:
            log_message("No catalogs found!", level='error', logger=self.logger)
            return pd.DataFrame()
    
    def validate_patient_ids(self, catalog_df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Verify patient IDs are unique within datasets
        """
        issues = []
        
        # Check for duplicates within each dataset
        for dataset in catalog_df['dataset'].unique():
            dataset_df = catalog_df[catalog_df['dataset'] == dataset]
            
            # Check for duplicate patient IDs
            patient_counts = dataset_df['patient_id'].value_counts()
            
            # Each patient should have at most 4 images (2 breasts × 2 views)
            # But could have more if multiple time points
            suspicious_patients = patient_counts[patient_counts > 8]
            
            if len(suspicious_patients) > 0:
                for patient_id, count in suspicious_patients.items():
                    issues.append(f"{dataset}: Patient {patient_id} has {count} images (suspicious)")
        
        # Check for mixed pathology labels per patient
        for patient_id in catalog_df['patient_id'].unique():
            patient_rows = catalog_df[catalog_df['patient_id'] == patient_id]
            unique_pathologies = patient_rows['pathology'].unique()
            
            # Remove 'unknown' from consideration
            known_pathologies = [p for p in unique_pathologies if p != 'unknown']
            
            if len(known_pathologies) > 1:
                issues.append(f"Patient {patient_id} has mixed pathology labels: {known_pathologies}")
        
        is_valid = len(issues) == 0
        return is_valid, issues
    
    def validate_images_exist(self, catalog_df: pd.DataFrame) -> Tuple[int, List[str]]:
        """
        Validate that all images in catalog actually exist
        """
        missing_images = []
        valid_count = 0
        
        for _, row in catalog_df.iterrows():
            # The processed_path is relative to processed_data_path
            image_path = self.processed_data_path / row['processed_path']
            
            if image_path.exists():
                valid_count += 1
            else:
                missing_images.append(row['processed_path'])
        
        return valid_count, missing_images
    
    def create_splits(self, catalog_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Create train/val/test splits by patient (not by image)
        """
        train_ratio = self.split_config['train_ratio']
        val_ratio = self.split_config['val_ratio']
        test_ratio = self.split_config['test_ratio']
        random_seed = self.split_config['random_seed']
        stratify = self.split_config['stratify']
        
        # Ensure ratios sum to 1
        total_ratio = train_ratio + val_ratio + test_ratio
        if abs(total_ratio - 1.0) > 0.001:
            log_message(f"Split ratios sum to {total_ratio}, normalizing...", 
                       level='warning', logger=self.logger)
            train_ratio /= total_ratio
            val_ratio /= total_ratio
            test_ratio /= total_ratio
        
        # Get unique patients with their pathology
        patient_pathology = {}
        for patient_id in catalog_df['patient_id'].unique():
            patient_rows = catalog_df[catalog_df['patient_id'] == patient_id]
            
            # Get most common pathology for this patient (excluding unknown)
            pathologies = patient_rows['pathology'].value_counts()
            pathologies = pathologies[pathologies.index != 'unknown']
            
            if len(pathologies) > 0:
                patient_pathology[patient_id] = pathologies.index[0]
            else:
                patient_pathology[patient_id] = 'unknown'
        
        # Create splits
        patients = list(patient_pathology.keys())
        labels = list(patient_pathology.values())
        
        # First split: train+val vs test
        if stratify and 'unknown' not in labels:
            train_val_patients, test_patients = train_test_split(
                patients, test_size=test_ratio, random_state=random_seed,
                stratify=labels
            )
        else:
            train_val_patients, test_patients = train_test_split(
                patients, test_size=test_ratio, random_state=random_seed
            )
        
        # Second split: train vs val
        val_size_adjusted = val_ratio / (train_ratio + val_ratio)
        
        if stratify:
            train_val_labels = [patient_pathology[p] for p in train_val_patients]
            if 'unknown' not in train_val_labels:
                train_patients, val_patients = train_test_split(
                    train_val_patients, test_size=val_size_adjusted, 
                    random_state=random_seed, stratify=train_val_labels
                )
            else:
                train_patients, val_patients = train_test_split(
                    train_val_patients, test_size=val_size_adjusted, 
                    random_state=random_seed
                )
        else:
            train_patients, val_patients = train_test_split(
                train_val_patients, test_size=val_size_adjusted, 
                random_state=random_seed
            )
        
        # Create dataframes for each split
        splits = {
            'train': catalog_df[catalog_df['patient_id'].isin(train_patients)],
            'val': catalog_df[catalog_df['patient_id'].isin(val_patients)],
            'test': catalog_df[catalog_df['patient_id'].isin(test_patients)]
        }
        
        return splits
    
    def generate_statistics(self, catalog_df: pd.DataFrame, 
                           splits: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Generate comprehensive statistics"""
        stats = {
            'total_images': len(catalog_df),
            'total_patients': catalog_df['patient_id'].nunique(),
            'datasets': {}
        }
        
        # Per-dataset statistics
        for dataset in catalog_df['dataset'].unique():
            dataset_df = catalog_df[catalog_df['dataset'] == dataset]
            stats['datasets'][dataset] = {
                'images': len(dataset_df),
                'patients': dataset_df['patient_id'].nunique(),
                'pathology_distribution': dataset_df['pathology'].value_counts().to_dict(),
                'view_distribution': dataset_df['view'].value_counts().to_dict(),
                'laterality_distribution': dataset_df['laterality'].value_counts().to_dict()
            }
        
        # Overall pathology distribution
        stats['overall_pathology'] = catalog_df['pathology'].value_counts().to_dict()
        
        # Split statistics
        stats['splits'] = {}
        for split_name, split_df in splits.items():
            stats['splits'][split_name] = {
                'images': len(split_df),
                'patients': split_df['patient_id'].nunique(),
                'pathology_distribution': split_df['pathology'].value_counts().to_dict(),
                'datasets': split_df['dataset'].value_counts().to_dict()
            }
        
        # Data quality metrics
        unknown_count = len(catalog_df[catalog_df['pathology'] == 'unknown'])
        stats['data_quality'] = {
            'images_with_unknown_pathology': unknown_count,
            'percentage_unknown': (unknown_count / len(catalog_df)) * 100 if len(catalog_df) > 0 else 0,
            'images_with_unknown_view': len(catalog_df[catalog_df['view'] == 'U']),
            'images_with_unknown_laterality': len(catalog_df[catalog_df['laterality'] == 'U'])
        }
        
        return stats
    
    def save_catalog_and_splits(self, catalog_df: pd.DataFrame, 
                               splits: Dict[str, pd.DataFrame]):
        """Save the unified catalog and split files"""
        # Save main catalog
        catalog_df.to_csv(self.catalog_path, index=False)
        log_message(f"Saved unified catalog to {self.catalog_path}", 
                   level='info', logger=self.logger)
        
        # Create splits directory
        splits_dir = self.catalog_path.parent / 'splits'
        ensure_dir_exists(splits_dir)
        
        # Save split files
        for split_name, split_df in splits.items():
            split_path = splits_dir / f"{split_name}.csv"
            split_df.to_csv(split_path, index=False)
            log_message(f"Saved {split_name} split to {split_path} ({len(split_df)} images)", 
                       level='info', logger=self.logger)
    
    def create_markdown_report(self, stats: Dict[str, Any], issues: List[str]):
        """Create a detailed markdown report"""
        report_path = self.catalog_path.parent / "catalog_report.md"
        
        with open(report_path, 'w') as f:
            f.write("# Mammography Dataset Catalog Report\n\n")
            
            # Overview
            f.write("## Overview\n\n")
            f.write(f"- **Total Images**: {stats['total_images']:,}\n")
            f.write(f"- **Total Patients**: {stats['total_patients']:,}\n")
            f.write(f"- **Number of Datasets**: {len(stats['datasets'])}\n\n")
            
            # Dataset breakdown
            f.write("## Dataset Breakdown\n\n")
            f.write("| Dataset | Images | Patients | Malignant | Benign | Normal | Unknown |\n")
            f.write("|---------|--------|----------|-----------|---------|---------|----------|\n")
            
            for dataset, info in stats['datasets'].items():
                path_dist = info['pathology_distribution']
                f.write(f"| {dataset} | {info['images']} | {info['patients']} | ")
                f.write(f"{path_dist.get('malignant', 0)} | ")
                f.write(f"{path_dist.get('benign', 0)} | ")
                f.write(f"{path_dist.get('normal', 0)} | ")
                f.write(f"{path_dist.get('unknown', 0)} |\n")
            
            # Overall pathology distribution
            f.write("\n## Overall Pathology Distribution\n\n")
            for pathology, count in stats['overall_pathology'].items():
                percentage = (count / stats['total_images']) * 100
                f.write(f"- **{pathology.capitalize()}**: {count:,} ({percentage:.1f}%)\n")
            
            # Split statistics
            f.write("\n## Train/Val/Test Splits\n\n")
            f.write("| Split | Images | Patients | Malignant | Benign | Normal | Unknown |\n")
            f.write("|-------|--------|----------|-----------|---------|---------|----------|\n")
            
            for split_name, split_info in stats['splits'].items():
                path_dist = split_info['pathology_distribution']
                f.write(f"| {split_name.capitalize()} | {split_info['images']} | ")
                f.write(f"{split_info['patients']} | ")
                f.write(f"{path_dist.get('malignant', 0)} | ")
                f.write(f"{path_dist.get('benign', 0)} | ")
                f.write(f"{path_dist.get('normal', 0)} | ")
                f.write(f"{path_dist.get('unknown', 0)} |\n")
            
            # Data quality
            f.write("\n## Data Quality Metrics\n\n")
            quality = stats['data_quality']
            f.write(f"- Images with unknown pathology: {quality['images_with_unknown_pathology']} ")
            f.write(f"({quality['percentage_unknown']:.1f}%)\n")
            f.write(f"- Images with unknown view: {quality['images_with_unknown_view']}\n")
            f.write(f"- Images with unknown laterality: {quality['images_with_unknown_laterality']}\n")
            
            # Issues
            if issues:
                f.write("\n## Issues Found\n\n")
                for issue in issues:
                    f.write(f"- ⚠️ {issue}\n")
            else:
                f.write("\n## Issues Found\n\nNo issues detected.\n")
            
            # File locations
            f.write("\n## File Locations\n\n")
            f.write(f"- **Unified Catalog**: `{self.catalog_path}`\n")
            f.write(f"- **Train Split**: `{self.catalog_path.parent}/splits/train.csv`\n")
            f.write(f"- **Val Split**: `{self.catalog_path.parent}/splits/val.csv`\n")
            f.write(f"- **Test Split**: `{self.catalog_path.parent}/splits/test.csv`\n")
        
        log_message(f"Report saved to {report_path}", level='info', logger=self.logger)
    
    def create_unified_catalog(self):
        """Main function to create the unified catalog"""
        log_message("Creating unified catalog...", level='info', logger=self.logger)
        
        # Load all dataset catalogs
        catalog_df = self.load_dataset_catalogs()
        
        if catalog_df.empty:
            log_message("No data to process!", level='error', logger=self.logger)
            return
        
        # Validate patient IDs
        is_valid, issues = self.validate_patient_ids(catalog_df)
        if not is_valid:
            log_message(f"Found {len(issues)} patient ID issues", 
                       level='warning', logger=self.logger)
            for issue in issues[:10]:  # Show first 10 issues
                log_message(f"  - {issue}", level='warning', logger=self.logger)
        
        # Validate images exist
        valid_count, missing = self.validate_images_exist(catalog_df)
        if missing:
            log_message(f"Found {len(missing)} missing images", 
                       level='warning', logger=self.logger)
            # Remove missing images from catalog
            catalog_df = catalog_df[~catalog_df['processed_path'].isin(missing)]
        
        # Create train/val/test splits
        splits = self.create_splits(catalog_df)
        
        # Validate no data leakage
        train_patients = set(splits['train']['patient_id'].unique())
        val_patients = set(splits['val']['patient_id'].unique())
        test_patients = set(splits['test']['patient_id'].unique())
        
        # Check for overlaps
        train_val_overlap = train_patients & val_patients
        train_test_overlap = train_patients & test_patients
        val_test_overlap = val_patients & test_patients
        
        if train_val_overlap or train_test_overlap or val_test_overlap:
            log_message("DATA LEAKAGE DETECTED!", level='error', logger=self.logger)
            if train_val_overlap:
                log_message(f"Train-Val overlap: {len(train_val_overlap)} patients", 
                           level='error', logger=self.logger)
            if train_test_overlap:
                log_message(f"Train-Test overlap: {len(train_test_overlap)} patients", 
                           level='error', logger=self.logger)
            if val_test_overlap:
                log_message(f"Val-Test overlap: {len(val_test_overlap)} patients", 
                           level='error', logger=self.logger)
        else:
            log_message("✓ No data leakage detected", level='info', logger=self.logger)
        
        # Generate statistics
        stats = self.generate_statistics(catalog_df, splits)
        
        # Save everything
        self.save_catalog_and_splits(catalog_df, splits)
        
        # Save statistics as JSON
        stats_path = self.catalog_path.parent / "catalog_statistics.json"
        with open(stats_path, 'w') as f:
            json.dump(stats, f, indent=2)
        
        # Create markdown report
        self.create_markdown_report(stats, issues)
        
        # Print summary
        print("\n" + "="*60)
        print("CATALOG CREATION SUMMARY")
        print("="*60)
        print(f"Total images: {stats['total_images']:,}")
        print(f"Total patients: {stats['total_patients']:,}")
        print(f"Train: {len(splits['train']):,} images, {splits['train']['patient_id'].nunique()} patients")
        print(f"Val: {len(splits['val']):,} images, {splits['val']['patient_id'].nunique()} patients")
        print(f"Test: {len(splits['test']):,} images, {splits['test']['patient_id'].nunique()} patients")
        print("\nPathology distribution:")
        for pathology, count in stats['overall_pathology'].items():
            percentage = (count / stats['total_images']) * 100
            print(f"  {pathology}: {count:,} ({percentage:.1f}%)")
        print("="*60)


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Create unified catalog for all datasets")
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Path to configuration file')
    
    args = parser.parse_args()
    
    # Initialize catalog creator
    creator = CatalogCreator(args.config)
    
    # Create unified catalog
    creator.create_unified_catalog()
    
    print("\nCatalog creation completed!")


if __name__ == "__main__":
    main()