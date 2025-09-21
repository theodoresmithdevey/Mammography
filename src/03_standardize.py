#!/usr/bin/env python
"""
Script 03: Standardize all images to unified format
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from tqdm import tqdm
import hashlib
import re
from collections import defaultdict
import openpyxl

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from src.utils import (
    load_config, setup_logging, log_message, ensure_dir_exists,
    load_image, save_image_as_png16, resize_with_padding,
    validate_image_quality, extract_patient_id_from_filename,
    extract_patient_id_from_path,
    normalize_pathology_label, extract_view_and_laterality,
    calculate_image_stats
)


class DatasetStandardizer:
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the dataset standardizer"""
        self.config = load_config(config_path)
        self.logger = setup_logging()
        
        # Setup paths
        self.raw_data_path = Path(self.config['paths']['raw_data'])
        self.processed_data_path = Path(self.config['paths']['processed_data'])
        ensure_dir_exists(self.processed_data_path)
        
        # Processing parameters
        self.target_size = self.config['processing']['target_size']
        self.padding_color = self.config['processing']['padding_color']
        self.min_valid_pixels = self.config['processing']['min_valid_pixels']
        
    def standardize_image(self, input_path: Path, output_path: Path) -> Tuple[bool, str]:
        """
        Standardize a single image to 2048x2048 16-bit PNG
        """
        try:
            # Load image
            image = load_image(input_path)
            
            if image is None:
                return False, "Failed to load image"
            
            # Validate quality
            is_valid, reason = validate_image_quality(image, self.min_valid_pixels)
            if not is_valid:
                return False, f"Quality check failed: {reason}"
            
            # Resize with padding
            standardized = resize_with_padding(image, self.target_size, self.padding_color)
            
            # Save as 16-bit PNG
            success = save_image_as_png16(standardized, output_path)
            
            if success:
                return True, "Success"
            else:
                return False, "Failed to save image"
                
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def extract_pathology_label(self, dataset_name: str, metadata: Any, 
                               patient_id: str, filename: str) -> str:
        """
        Extract and normalize pathology labels based on dataset
        """
        # Dataset-specific extraction logic
        if dataset_name == "cbis_ddsm":
            return self._extract_cbis_pathology(metadata, patient_id, filename)
        elif dataset_name == "mini_mias":
            return self._extract_mini_mias_pathology(metadata, filename)
        elif dataset_name == "cmmd":
            return self._extract_cmmd_pathology(metadata, patient_id)
        elif dataset_name == "inbreast":
            return self._extract_inbreast_pathology(metadata, patient_id)
        elif dataset_name == "vindr":
            return self._extract_vindr_pathology(metadata, patient_id, filename)
        elif dataset_name == "dmid":
            return self._extract_dmid_pathology(metadata, patient_id, filename)
        elif dataset_name == "kau_bcmd":
            return self._extract_kau_pathology(metadata, patient_id, filename)
        else:
            return 'unknown'
    
    def _extract_cbis_pathology(self, metadata: Dict, 
                                patient_id: str, filename: str) -> str:
        """Extract pathology from CBIS-DDSM metadata"""
        try:
            # Patient ID should already be in P_##### format from the extraction logic
            # Now search in mass/calc description files
            for csv_name, df in metadata.items():
                if ('mass' in csv_name.lower() or 'calc' in csv_name.lower()) and isinstance(df, pd.DataFrame):
                    if 'patient_id' in df.columns and 'pathology' in df.columns:
                        patient_rows = df[df['patient_id'] == patient_id]
                        if not patient_rows.empty:
                            pathology = patient_rows.iloc[0]['pathology']
                            return normalize_pathology_label(pathology, self.config)
                    
        except Exception as e:
            log_message(f"Error extracting CBIS pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def _extract_mini_mias_pathology(self, metadata: Dict, filename: str) -> str:
        """Extract pathology from Mini-MIAS metadata"""
        try:
            # Mini-MIAS files are like mdb001.pgm
            base_name = Path(filename).stem
            
            if base_name in metadata:
                info = metadata[base_name]
                if 'pathology' in info:
                    return info['pathology']  # Already normalized in parsing
                    
        except Exception as e:
            log_message(f"Error extracting Mini-MIAS pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def _extract_cmmd_pathology(self, metadata_df: pd.DataFrame, patient_id: str) -> str:
        """Extract pathology from CMMD metadata"""
        try:
            if isinstance(metadata_df, pd.DataFrame):
                # Patient ID should already be in format like "D1-0689" from extract_patient_id_from_path
                # No need to clean it
                
                if 'ID1' in metadata_df.columns and 'classification' in metadata_df.columns:
                    # Direct match with ID1 column
                    patient_rows = metadata_df[metadata_df['ID1'] == patient_id]
                    
                    if not patient_rows.empty:
                        classification = patient_rows.iloc[0]['classification']
                        # classification column contains "Benign" or "Malignant" strings
                        return normalize_pathology_label(str(classification), self.config)
                            
        except Exception as e:
            log_message(f"Error extracting CMMD pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def _extract_inbreast_pathology(self, metadata_df: pd.DataFrame, patient_id: str) -> str:
        """Extract pathology from INbreast metadata"""
        try:
            if isinstance(metadata_df, pd.DataFrame):
                # INbreast uses BI-RADS scores
                if 'Bi-Rads' in metadata_df.columns and 'File Name' in metadata_df.columns:
                    # Extract the numeric patient ID from our patient_id (e.g., "inbreast_22670301" -> "22670301")
                    clean_patient_id = patient_id.replace('inbreast_', '')
                    
                    # The File Name column contains just the patient ID number
                    # Match by converting File Name to string and comparing with the start of our patient ID
                    patient_rows = metadata_df[metadata_df['File Name'].astype(str) == clean_patient_id.split('_')[0]]
                    
                    if patient_rows.empty:
                        # Try substring match in case of variations
                        for idx, row in metadata_df.iterrows():
                            file_name_str = str(row['File Name'])
                            if file_name_str in clean_patient_id or clean_patient_id.startswith(file_name_str):
                                birads = str(row['Bi-Rads'])
                                birads_mapping = self.config.get('birads_mapping', {})
                                if birads in birads_mapping:
                                    return birads_mapping[birads]
                    else:
                        birads = str(patient_rows.iloc[0]['Bi-Rads'])
                        # Use BI-RADS mapping
                        birads_mapping = self.config.get('birads_mapping', {})
                        if birads in birads_mapping:
                            return birads_mapping[birads]
                        
        except Exception as e:
            log_message(f"Error extracting INbreast pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def _extract_vindr_pathology(self, metadata: Any, 
                                 patient_id: str, filename: str) -> str:
        """Extract pathology from VinDr metadata"""
        try:
            if isinstance(metadata, pd.DataFrame):
                # VinDr CSV has image_id column with .png extension
                # Our filename should match the image_id
                clean_filename = filename if filename.endswith('.png') else f"{filename}.png"
                
                if 'image_id' in metadata.columns and 'breast_birads' in metadata.columns:
                    # Match by image_id (filename)
                    patient_rows = metadata[metadata['image_id'] == clean_filename]
                    
                    if not patient_rows.empty:
                        # Get BI-RADS score
                        birads_str = str(patient_rows.iloc[0]['breast_birads'])
                        
                        # Extract number from "BI-RADS 3" format
                        import re
                        match = re.search(r'(\d)', birads_str)
                        if match:
                            birads_num = match.group(1)
                            birads_mapping = self.config.get('birads_mapping', {})
                            if birads_num in birads_mapping:
                                return birads_mapping[birads_num]
                            
        except Exception as e:
            log_message(f"Error extracting VinDr pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def _extract_dmid_pathology(self, metadata: Any, patient_id: str, filename: str) -> str:
        """Extract pathology from DMID metadata"""
        try:
            # DMID has Excel file with image info starting around row 31
            # Format: IMG001, view, tissue type, abnormality, pathology (M/B)
            if isinstance(metadata, pd.DataFrame):
                # Extract image number from patient_id (e.g., "dmid_IMG469" -> "IMG469")
                img_id = patient_id.replace('dmid_', '').upper()
                
                # Search for this image ID in the first column
                if len(metadata.columns) >= 5:
                    # Column 0: Image ID, Column 4: Pathology (M/B/NaN for normal)
                    matching_rows = metadata[metadata.iloc[:, 0].astype(str).str.strip() == img_id]
                    
                    if not matching_rows.empty:
                        # Get pathology from column 4 (index 4)
                        pathology = matching_rows.iloc[0, 4] if len(matching_rows.columns) > 4 else None
                        
                        if pd.notna(pathology):
                            pathology_str = str(pathology).strip().upper()
                            if pathology_str == 'M':
                                return 'malignant'
                            elif pathology_str == 'B':
                                return 'benign'
                        else:
                            # NaN usually means normal in DMID
                            return 'normal'
                        
        except Exception as e:
            log_message(f"Error extracting DMID pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def _extract_kau_pathology(self, metadata: Any, patient_id: str, filename: str) -> str:
        """Extract pathology from KAU-BCMD metadata"""
        try:
            # KAU-BCMD uses folder structure: birads1 (normal), birads3 (benign), birads4/5 (malignant)
            # The metadata is the folder name itself
            if isinstance(metadata, str):
                # metadata contains the BI-RADS folder name
                birads_mapping = self.config.get('birads_mapping', {})
                
                # Extract BI-RADS number from folder name
                match = re.search(r'birads(\d)', metadata.lower())
                if match:
                    birads_num = match.group(1)
                    if birads_num in birads_mapping:
                        return birads_mapping[birads_num]
                    # Direct mapping for KAU-BCMD
                    elif birads_num == '1':
                        return 'normal'
                    elif birads_num == '3':
                        return 'benign'
                    elif birads_num in ['4', '5']:
                        return 'malignant'
                        
        except Exception as e:
            log_message(f"Error extracting KAU pathology: {e}", level='warning', logger=self.logger)
        
        return 'unknown'
    
    def load_dataset_metadata(self, dataset_name: str) -> Any:
        """Load metadata for a specific dataset"""
        dataset_path = self.raw_data_path / dataset_name
        dataset_config = self.config['datasets'][dataset_name]
        
        metadata = {}
        
        try:
            # Load based on dataset configuration
            if dataset_name == "cbis_ddsm":
                # Load CSV files from csv directory, including dicom_info.csv for mapping
                csv_dir = dataset_path / "csv"
                if csv_dir.exists():
                    for csv_file in csv_dir.glob("*.csv"):
                        df = pd.read_csv(csv_file)
                        metadata[csv_file.name] = df
                        
                    # Create a list of full mammogram images to filter
                    if 'dicom_info.csv' in metadata:
                        dicom_df = metadata['dicom_info.csv']
                        if 'SeriesDescription' in dicom_df.columns:
                            full_images = dicom_df[dicom_df['SeriesDescription'] == 'full mammogram images']
                            # Store full paths (including directory ID) to avoid matching ROIs with same filename
                            # Extract the directory ID and filename together
                            metadata['full_image_list'] = set()
                            for path in full_images['image_path']:
                                # Path format: CBIS-DDSM/jpeg/[DIRECTORY_ID]/[FILENAME].jpg
                                parts = path.split('/')
                                if len(parts) >= 2:
                                    # Store directory_id/filename without extension
                                    dir_id = parts[-2]
                                    filename = parts[-1].replace('.jpg', '')
                                    metadata['full_image_list'].add(f"{dir_id}/{filename}")
                            
            elif dataset_name == "mini_mias":
                # Parse Info.txt file
                info_file = dataset_path / "Info.txt"
                if not info_file.exists():
                    # Search for it
                    for txt_file in dataset_path.rglob("*info*.txt"):
                        info_file = txt_file
                        break
                
                if info_file.exists():
                    metadata = self._parse_mini_mias_info(info_file)
                    
            elif dataset_name == "cmmd":
                # Load Excel file
                excel_file = dataset_path / dataset_config['metadata_file']
                if not excel_file.exists():
                    # Search for it
                    for xlsx_file in dataset_path.rglob("*.xlsx"):
                        excel_file = xlsx_file
                        break
                
                if excel_file.exists():
                    metadata = pd.read_excel(excel_file)
                    
            elif dataset_name == "inbreast":
                # Load CSV (semicolon-delimited)
                csv_file = dataset_path / "INbreast Release 1.0" / "INbreast.csv"
                if not csv_file.exists():
                    for csv in dataset_path.rglob("*.csv"):
                        csv_file = csv
                        break
                
                if csv_file.exists():
                    metadata = pd.read_csv(csv_file, sep=';')
                    
            elif dataset_name == "vindr":
                # Load VinDr CSV file
                vindr_csv = dataset_path / "vindr_detection_v1_folds.csv"
                if vindr_csv.exists():
                    metadata = pd.read_csv(vindr_csv)
                else:
                    # Search for any CSV file
                    for csv_file in dataset_path.rglob("*.csv"):
                        metadata = pd.read_csv(csv_file)
                        break
                    
            elif dataset_name == "dmid":
                # Load DMID Excel metadata
                excel_file = dataset_path / "DMID_PNG" / "Metadata.xlsx"
                if excel_file.exists():
                    # Read without header as the structure is non-standard
                    metadata = pd.read_excel(excel_file, header=None)
                    # Data starts around row 31
                    metadata = metadata.iloc[31:].reset_index(drop=True)
                    
            elif dataset_name == "kau_bcmd":
                # KAU-BCMD uses folder structure for metadata
                # No explicit metadata file, pathology is in folder name
                metadata = "folder_structure"  # Special marker
                            
            else:
                # Generic CSV loading for other datasets
                for csv_file in dataset_path.rglob("*.csv"):
                    metadata = pd.read_csv(csv_file)
                    break
                    
        except Exception as e:
            log_message(f"Error loading metadata for {dataset_name}: {e}", 
                       level='warning', logger=self.logger)
        
        return metadata
    
    def _parse_mini_mias_info(self, info_file: Path) -> Dict:
        """Parse Mini-MIAS Info.txt file"""
        metadata = {}
        
        try:
            with open(info_file, 'r') as f:
                lines = f.readlines()
            
            for line in lines[1:]:  # Skip header line
                parts = line.strip().split()
                if len(parts) >= 3:
                    image_id = parts[0]
                    bg_tissue = parts[1]
                    abnormality = parts[2]
                    
                    # Determine pathology
                    if abnormality == 'NORM':
                        pathology = 'normal'
                    elif len(parts) >= 4:
                        severity = parts[3]
                        if severity == 'B':
                            pathology = 'benign'
                        elif severity == 'M':
                            pathology = 'malignant'
                        else:
                            pathology = 'unknown'
                    else:
                        pathology = 'unknown'
                    
                    metadata[image_id] = {
                        'background_tissue': bg_tissue,
                        'class': abnormality,
                        'pathology': pathology
                    }
                    
        except Exception as e:
            log_message(f"Error parsing Mini-MIAS info: {e}", level='warning', logger=self.logger)
        
        return metadata
    
    def process_dataset(self, dataset_name: str, sample_only: bool = False, 
                       sample_size: int = 100) -> Dict[str, Any]:
        """
        Process and standardize an entire dataset
        """
        dataset_path = self.raw_data_path / dataset_name
        output_path = self.processed_data_path / dataset_name
        ensure_dir_exists(output_path)
        
        if not dataset_path.exists():
            log_message(f"Dataset {dataset_name} not found", level='error', logger=self.logger)
            return {}
        
        log_message(f"Processing dataset: {dataset_name}", level='info', logger=self.logger)
        
        # Load metadata
        metadata = self.load_dataset_metadata(dataset_name)
        
        # Collect all image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.dcm', '.dicom', '.pgm'}
        image_files = []
        
        for ext in image_extensions:
            files = list(dataset_path.rglob(f"*{ext}"))
            
            # For CBIS-DDSM, filter for full mammogram images only
            if dataset_name == "cbis_ddsm" and 'full_image_list' in metadata:
                original_count = len(files)
                filtered_files = []
                for f in files:
                    # Check if this is a full mammogram image by matching directory ID + filename
                    # Get the parent directory ID and filename
                    dir_id = f.parent.name  # Directory ID like "1.3.6.1.4.1.9590..."
                    file_id = f.stem  # Filename without extension like "1-232"
                    full_path_id = f"{dir_id}/{file_id}"
                    
                    if full_path_id in metadata['full_image_list']:
                        filtered_files.append(f)
                files = filtered_files
                log_message(f"Filtered CBIS-DDSM to {len(filtered_files)} full mammogram images (from {original_count} total)",
                           level='info', logger=self.logger)
            
            # For DMID, only use TIFF folder which contains full frame images
            if dataset_name == "dmid":
                original_count = len(files)
                filtered_files = []
                for f in files:
                    # Only include files from TIFF folders (full frame mammograms)
                    path_str = str(f).lower()
                    if '/tiff/' in path_str:
                        filtered_files.append(f)
                files = filtered_files
                if len(filtered_files) != original_count:
                    log_message(f"Filtered DMID to {len(filtered_files)} full frame mammograms from TIFF folders (excluded {original_count - len(filtered_files)} masks/ROIs)",
                               level='info', logger=self.logger)
            
            image_files.extend(files)
        
        if sample_only:
            image_files = image_files[:sample_size]
        
        # Process images
        catalog = []
        stats = {
            'total': len(image_files),
            'processed': 0,
            'failed': 0,
            'skipped': 0,
            'pathology_distribution': defaultdict(int)
        }
        
        with tqdm(total=len(image_files), desc=f"Processing {dataset_name}") as pbar:
            for image_path in image_files:
                # Extract patient ID - use full path for datasets that need it
                # For CBIS-DDSM, we need to look up in metadata
                if dataset_name == "cbis_ddsm" and 'dicom_info.csv' in metadata:
                    # Look up the real patient ID from dicom_info.csv
                    dicom_df = metadata['dicom_info.csv']
                    dir_id = image_path.parent.name
                    file_id = image_path.stem + '.jpg'
                    
                    # Find matching row in dicom_df
                    matching_rows = dicom_df[
                        (dicom_df['image_path'].str.contains(dir_id)) & 
                        (dicom_df['image_path'].str.contains(file_id))
                    ]
                    
                    if not matching_rows.empty:
                        patient_id_full = matching_rows.iloc[0]['PatientID']
                        # Extract P_##### pattern
                        if 'P_' in str(patient_id_full):
                            patient_id = 'P_' + str(patient_id_full).split('P_')[1].split('_')[0]
                        else:
                            patient_id = extract_patient_id_from_path(image_path, dataset_name)
                    else:
                        patient_id = extract_patient_id_from_path(image_path, dataset_name)
                else:
                    patient_id = extract_patient_id_from_path(image_path, dataset_name)
                
                # Extract pathology label
                # For KAU-BCMD, pass the folder name as metadata
                if dataset_name == "kau_bcmd":
                    # Extract BI-RADS folder from path
                    path_parts = image_path.parts
                    birads_folder = None
                    for part in path_parts:
                        if 'birads' in part.lower():
                            birads_folder = part
                            break
                    pathology = self.extract_pathology_label(
                        dataset_name, birads_folder, patient_id, image_path.name
                    )
                else:
                    pathology = self.extract_pathology_label(
                        dataset_name, metadata, patient_id, image_path.name
                    )
                
                # Extract view and laterality
                laterality, view = extract_view_and_laterality(image_path.name, dataset_name)
                
                # Generate unique output filename
                image_hash = hashlib.md5(str(image_path).encode()).hexdigest()[:8]
                output_filename = f"{dataset_name}_{patient_id}_{laterality}_{view}_{image_hash}.png"
                output_file_path = output_path / output_filename
                
                # Standardize image
                success, message = self.standardize_image(image_path, output_file_path)
                
                if success:
                    # Add to catalog
                    catalog.append({
                        'dataset': dataset_name,
                        'patient_id': f"{dataset_name}_{patient_id}",  # Prefix to avoid collision
                        'original_path': str(image_path.relative_to(self.raw_data_path)),
                        'processed_path': str(output_file_path.relative_to(self.processed_data_path)),
                        'laterality': laterality,
                        'view': view,
                        'pathology': pathology
                    })
                    
                    stats['processed'] += 1
                    stats['pathology_distribution'][pathology] += 1
                else:
                    if 'Quality check failed' in message:
                        stats['skipped'] += 1
                    else:
                        stats['failed'] += 1
                    
                    log_message(f"Failed to process {image_path.name}: {message}", 
                               level='warning', logger=self.logger)
                
                pbar.update(1)
        
        # Save dataset catalog
        catalog_df = pd.DataFrame(catalog)
        catalog_path = output_path / f"{dataset_name}_catalog.csv"
        catalog_df.to_csv(catalog_path, index=False)
        
        # Save processing stats
        stats_path = output_path / f"{dataset_name}_stats.json"
        with open(stats_path, 'w') as f:
            json.dump(stats, f, indent=2)
        
        log_message(f"Processed {stats['processed']}/{stats['total']} images for {dataset_name}", 
                   level='info', logger=self.logger)
        
        return stats
    
    def validate_patient_consistency(self, catalog_df: pd.DataFrame) -> Dict[str, List[str]]:
        """
        Check that no patient has mixed pathology labels
        """
        inconsistencies = {}
        
        for patient_id in catalog_df['patient_id'].unique():
            patient_rows = catalog_df[catalog_df['patient_id'] == patient_id]
            unique_pathologies = patient_rows['pathology'].unique()
            
            # Remove 'unknown' from consideration
            unique_pathologies = [p for p in unique_pathologies if p != 'unknown']
            
            if len(unique_pathologies) > 1:
                inconsistencies[patient_id] = list(unique_pathologies)
        
        return inconsistencies
    
    def process_all(self, sample_only: bool = False, sample_size: int = 100):
        """Process all datasets"""
        datasets = self.config['datasets']
        
        log_message(f"Starting standardization of {len(datasets)} datasets", 
                   level='info', logger=self.logger)
        
        all_stats = {}
        
        for dataset_name in datasets.keys():
            print(f"\n{'='*60}")
            print(f"Processing: {dataset_name}")
            print('='*60)
            
            stats = self.process_dataset(dataset_name, sample_only, sample_size)
            
            if stats:
                all_stats[dataset_name] = stats
                print(f"✓ Processed {stats['processed']}/{stats['total']} images")
            else:
                print(f"✗ Failed to process {dataset_name}")
        
        # Save overall summary
        summary_path = self.processed_data_path / "standardization_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(all_stats, f, indent=2)
        
        # Print summary
        print(f"\n{'='*60}")
        print("STANDARDIZATION SUMMARY")
        print('='*60)
        
        total_processed = 0
        total_failed = 0
        total_skipped = 0
        
        for dataset_name, stats in all_stats.items():
            print(f"\n{dataset_name}:")
            print(f"  Processed: {stats['processed']}")
            print(f"  Failed: {stats['failed']}")
            print(f"  Skipped: {stats['skipped']}")
            print(f"  Pathology distribution: {dict(stats['pathology_distribution'])}")
            
            total_processed += stats['processed']
            total_failed += stats['failed']
            total_skipped += stats['skipped']
        
        print(f"\n{'='*60}")
        print(f"TOTAL: {total_processed} processed, {total_failed} failed, {total_skipped} skipped")
        print(f"Standardized images saved to: {self.processed_data_path}")


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Standardize mammography images")
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Path to configuration file')
    parser.add_argument('--dataset', type=str, default=None,
                       help='Specific dataset to process (default: all)')
    parser.add_argument('--sample', action='store_true',
                       help='Process only a sample of images')
    parser.add_argument('--sample-size', type=int, default=100,
                       help='Number of images to sample (default: 100)')
    
    args = parser.parse_args()
    
    # Initialize standardizer
    standardizer = DatasetStandardizer(args.config)
    
    if args.dataset:
        # Process specific dataset
        standardizer.process_dataset(args.dataset, args.sample, args.sample_size)
    else:
        # Process all datasets
        standardizer.process_all(args.sample, args.sample_size)
    
    print("\nStandardization script completed!")


if __name__ == "__main__":
    main()