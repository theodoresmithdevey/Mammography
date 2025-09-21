#!/usr/bin/env python
"""
Script 02: Explore and document the structure of each dataset
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple
from collections import defaultdict, Counter
import pydicom
from PIL import Image
import openpyxl

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from src.utils import (
    load_config, setup_logging, log_message, ensure_dir_exists,
    load_image, calculate_image_stats, get_file_size_mb
)


class DatasetExplorer:
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the dataset explorer"""
        self.config = load_config(config_path)
        self.logger = setup_logging()
        
        # Setup paths
        self.raw_data_path = Path(self.config['paths']['raw_data'])
        self.exploration_path = Path(self.config['paths']['exploration_reports'])
        ensure_dir_exists(self.exploration_path)
        
    def explore_dataset(self, dataset_name: str) -> Dict[str, Any]:
        """
        Thoroughly explore a single dataset's structure
        """
        dataset_path = self.raw_data_path / dataset_name
        
        if not dataset_path.exists():
            log_message(f"Dataset {dataset_name} not found at {dataset_path}", 
                       level='error', logger=self.logger)
            return {}
        
        log_message(f"Exploring dataset: {dataset_name}", level='info', logger=self.logger)
        
        exploration_results = {
            'dataset_name': dataset_name,
            'path': str(dataset_path),
            'directory_structure': self._get_directory_structure(dataset_path),
            'file_formats': self._analyze_file_formats(dataset_path),
            'image_properties': self._analyze_image_properties(dataset_path, dataset_name),
            'metadata_analysis': self._analyze_metadata(dataset_path, dataset_name),
            'data_organization': self._analyze_data_organization(dataset_path, dataset_name),
            'sample_files': self._get_sample_files(dataset_path),
            'potential_issues': []
        }
        
        # Check for potential issues
        exploration_results['potential_issues'] = self._check_for_issues(exploration_results)
        
        # Save exploration report
        self._save_exploration_report(dataset_name, exploration_results)
        
        return exploration_results
    
    def _get_directory_structure(self, path: Path, max_depth: int = 3) -> Dict[str, Any]:
        """Get directory structure up to max_depth"""
        structure = {
            'name': path.name,
            'type': 'directory',
            'children': []
        }
        
        if max_depth <= 0:
            return structure
        
        try:
            # Get immediate children
            items = sorted(path.iterdir())
            
            # Separate directories and files
            dirs = [item for item in items if item.is_dir()]
            files = [item for item in items if item.is_file()]
            
            # Add directories
            for dir_path in dirs[:20]:  # Limit to first 20 directories
                child_structure = self._get_directory_structure(dir_path, max_depth - 1)
                structure['children'].append(child_structure)
            
            if len(dirs) > 20:
                structure['children'].append({
                    'name': f'... and {len(dirs) - 20} more directories',
                    'type': 'info'
                })
            
            # Add file summary
            if files:
                file_types = defaultdict(int)
                for file_path in files:
                    ext = file_path.suffix.lower()
                    file_types[ext] += 1
                
                structure['files'] = dict(file_types)
                structure['total_files'] = len(files)
                
        except PermissionError:
            structure['error'] = 'Permission denied'
            
        return structure
    
    def _analyze_file_formats(self, path: Path) -> Dict[str, Any]:
        """Analyze all file formats in the dataset"""
        file_formats = defaultdict(lambda: {'count': 0, 'total_size_mb': 0, 'examples': []})
        
        for file_path in path.rglob('*'):
            if file_path.is_file():
                ext = file_path.suffix.lower()
                file_formats[ext]['count'] += 1
                file_formats[ext]['total_size_mb'] += get_file_size_mb(file_path)
                
                # Keep first 3 examples
                if len(file_formats[ext]['examples']) < 3:
                    file_formats[ext]['examples'].append(str(file_path.relative_to(path)))
        
        return dict(file_formats)
    
    def _analyze_image_properties(self, path: Path, dataset_name: str, 
                                 sample_size: int = 20) -> Dict[str, Any]:
        """Analyze properties of image files"""
        image_extensions = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.dcm', '.dicom', '.pgm'}
        image_files = []
        
        # Collect image files
        for file_path in path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in image_extensions:
                image_files.append(file_path)
        
        if not image_files:
            return {'error': 'No image files found'}
        
        # Sample images for analysis
        sample_files = np.random.choice(image_files, 
                                       min(sample_size, len(image_files)), 
                                       replace=False)
        
        properties = {
            'total_images': len(image_files),
            'sample_size': len(sample_files),
            'dimensions': [],
            'bit_depths': [],
            'file_sizes_mb': [],
            'stats': []
        }
        
        for file_path in sample_files:
            try:
                # Load image
                image = load_image(file_path)
                
                if image is not None:
                    properties['dimensions'].append(image.shape)
                    properties['bit_depths'].append(str(image.dtype))
                    properties['file_sizes_mb'].append(get_file_size_mb(file_path))
                    
                    # Calculate statistics
                    stats = calculate_image_stats(image)
                    properties['stats'].append(stats)
                    
            except Exception as e:
                log_message(f"Error analyzing image {file_path}: {e}", 
                           level='warning', logger=self.logger)
        
        # Summarize properties
        if properties['dimensions']:
            dimensions_counter = Counter(map(tuple, properties['dimensions']))
            properties['unique_dimensions'] = [
                {'shape': dim, 'count': count} 
                for dim, count in dimensions_counter.most_common()
            ]
            
        if properties['bit_depths']:
            properties['unique_bit_depths'] = list(set(properties['bit_depths']))
            
        if properties['file_sizes_mb']:
            properties['avg_file_size_mb'] = np.mean(properties['file_sizes_mb'])
            properties['min_file_size_mb'] = np.min(properties['file_sizes_mb'])
            properties['max_file_size_mb'] = np.max(properties['file_sizes_mb'])
        
        # Remove individual stats to keep report concise
        del properties['stats']
        
        return properties
    
    def _analyze_metadata(self, path: Path, dataset_name: str) -> Dict[str, Any]:
        """Analyze metadata files in the dataset"""
        metadata_info = {
            'files_found': [],
            'csv_analysis': {},
            'excel_analysis': {},
            'txt_analysis': {},
            'json_analysis': {}
        }
        
        # Look for common metadata file patterns
        metadata_patterns = ['*.csv', '*.xlsx', '*.xls', '*.txt', '*.json', 
                           '*metadata*', '*annotation*', '*label*', '*description*']
        
        for pattern in metadata_patterns:
            for file_path in path.glob(pattern):
                if file_path.is_file():
                    metadata_info['files_found'].append(str(file_path.relative_to(path)))
                    
                    # Analyze based on file type
                    if file_path.suffix.lower() == '.csv':
                        metadata_info['csv_analysis'][file_path.name] = self._analyze_csv(file_path)
                    elif file_path.suffix.lower() in ['.xlsx', '.xls']:
                        metadata_info['excel_analysis'][file_path.name] = self._analyze_excel(file_path)
                    elif file_path.suffix.lower() == '.txt':
                        metadata_info['txt_analysis'][file_path.name] = self._analyze_txt(file_path)
                    elif file_path.suffix.lower() == '.json':
                        metadata_info['json_analysis'][file_path.name] = self._analyze_json(file_path)
        
        # Look for metadata in subdirectories too
        for subdir in path.iterdir():
            if subdir.is_dir():
                for pattern in metadata_patterns:
                    for file_path in subdir.glob(pattern):
                        if file_path.is_file() and str(file_path.relative_to(path)) not in metadata_info['files_found']:
                            metadata_info['files_found'].append(str(file_path.relative_to(path)))
        
        return metadata_info
    
    def _analyze_csv(self, file_path: Path) -> Dict[str, Any]:
        """Analyze CSV file structure"""
        try:
            df = pd.read_csv(file_path, nrows=100)  # Read first 100 rows
            
            analysis = {
                'shape': df.shape,
                'columns': list(df.columns),
                'dtypes': {col: str(dtype) for col, dtype in df.dtypes.items()},
                'sample_values': {}
            }
            
            # Look for important columns
            important_keywords = ['patient', 'id', 'pathology', 'label', 'cancer', 
                                'benign', 'malignant', 'birads', 'finding', 'diagnosis']
            
            for col in df.columns:
                col_lower = col.lower()
                for keyword in important_keywords:
                    if keyword in col_lower:
                        # Get unique values if categorical
                        if df[col].dtype == 'object':
                            unique_vals = df[col].dropna().unique()[:10]
                            analysis['sample_values'][col] = list(unique_vals)
                        break
            
            return analysis
            
        except Exception as e:
            return {'error': str(e)}
    
    def _analyze_excel(self, file_path: Path) -> Dict[str, Any]:
        """Analyze Excel file structure"""
        try:
            # Try to read Excel file
            xl_file = pd.ExcelFile(file_path)
            
            analysis = {
                'sheets': xl_file.sheet_names,
                'sheet_analysis': {}
            }
            
            # Analyze first sheet or specific sheets
            for sheet_name in xl_file.sheet_names[:3]:  # Analyze first 3 sheets
                df = pd.read_excel(file_path, sheet_name=sheet_name, nrows=100)
                analysis['sheet_analysis'][sheet_name] = {
                    'shape': df.shape,
                    'columns': list(df.columns)
                }
            
            return analysis
            
        except Exception as e:
            return {'error': str(e)}
    
    def _analyze_txt(self, file_path: Path) -> Dict[str, Any]:
        """Analyze text file structure"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()[:100]  # Read first 100 lines
            
            analysis = {
                'total_lines': len(lines),
                'sample_lines': lines[:5],
                'appears_tabular': any('\t' in line for line in lines),
                'appears_csv': any(',' in line for line in lines)
            }
            
            return analysis
            
        except Exception as e:
            return {'error': str(e)}
    
    def _analyze_json(self, file_path: Path) -> Dict[str, Any]:
        """Analyze JSON file structure"""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            analysis = {
                'type': type(data).__name__,
                'keys': list(data.keys()) if isinstance(data, dict) else None,
                'length': len(data) if isinstance(data, (list, dict)) else None
            }
            
            return analysis
            
        except Exception as e:
            return {'error': str(e)}
    
    def _analyze_data_organization(self, path: Path, dataset_name: str) -> Dict[str, Any]:
        """Analyze how data is organized (patient folders, view pairing, etc.)"""
        organization = {
            'folder_structure': '',
            'patient_organization': '',
            'view_pairing': '',
            'naming_convention': ''
        }
        
        # Check for patient-based folder structure
        subdirs = [d for d in path.iterdir() if d.is_dir()]
        
        if subdirs:
            # Check if folders follow patient ID pattern
            folder_names = [d.name for d in subdirs[:20]]
            
            # Common patient ID patterns
            if any('patient' in name.lower() or 'p_' in name.lower() for name in folder_names):
                organization['patient_organization'] = 'Patient-based folders detected'
            elif any(name.startswith('P') and name[1:].isdigit() for name in folder_names):
                organization['patient_organization'] = 'Patient ID folders (P + number format)'
            else:
                organization['patient_organization'] = 'Unclear folder organization'
        
        # Analyze file naming for view pairing
        image_files = list(path.rglob('*.png'))[:100] + list(path.rglob('*.jpg'))[:100]
        
        if image_files:
            filenames = [f.name for f in image_files]
            
            # Check for CC/MLO views
            cc_count = sum('CC' in name.upper() for name in filenames)
            mlo_count = sum('MLO' in name.upper() for name in filenames)
            
            if cc_count > 0 and mlo_count > 0:
                organization['view_pairing'] = f'CC and MLO views found (CC: {cc_count}, MLO: {mlo_count})'
            
            # Check for left/right
            left_count = sum('LEFT' in name.upper() or '_L_' in name.upper() for name in filenames)
            right_count = sum('RIGHT' in name.upper() or '_R_' in name.upper() for name in filenames)
            
            if left_count > 0 and right_count > 0:
                organization['laterality'] = f'Left and Right breast images found (L: {left_count}, R: {right_count})'
        
        return organization
    
    def _get_sample_files(self, path: Path, num_samples: int = 10) -> List[str]:
        """Get sample file paths from the dataset"""
        sample_files = []
        
        # Get samples from different file types
        for ext in ['.png', '.jpg', '.dcm', '.csv']:
            files = list(path.rglob(f'*{ext}'))[:3]
            sample_files.extend([str(f.relative_to(path)) for f in files])
        
        return sample_files[:num_samples]
    
    def _check_for_issues(self, exploration_results: Dict[str, Any]) -> List[str]:
        """Check for potential issues in the dataset"""
        issues = []
        
        # Check if images are found
        if 'error' in exploration_results.get('image_properties', {}):
            issues.append("No image files found")
        
        # Check for metadata
        if not exploration_results.get('metadata_analysis', {}).get('files_found'):
            issues.append("No metadata files found")
        
        # Check for very small images (might be thumbnails or crops)
        if 'unique_dimensions' in exploration_results.get('image_properties', {}):
            for dim_info in exploration_results['image_properties']['unique_dimensions']:
                shape = dim_info['shape']
                if len(shape) >= 2 and (shape[0] < 512 or shape[1] < 512):
                    issues.append(f"Small images detected: {shape} (might be crops or thumbnails)")
        
        # Check for consistent file formats
        file_formats = exploration_results.get('file_formats', {})
        image_formats = [fmt for fmt in file_formats.keys() 
                        if fmt in ['.jpg', '.jpeg', '.png', '.dcm', '.tif']]
        if len(image_formats) > 2:
            issues.append(f"Multiple image formats found: {image_formats}")
        
        return issues
    
    def _save_exploration_report(self, dataset_name: str, results: Dict[str, Any]):
        """Save exploration report as markdown"""
        report_path = self.exploration_path / f"{dataset_name}_structure.md"
        
        with open(report_path, 'w') as f:
            f.write(f"# {dataset_name.upper()} Dataset Structure\n\n")
            f.write(f"**Path**: `{results['path']}`\n\n")
            
            # Directory structure
            f.write("## Directory Structure\n\n")
            f.write("```\n")
            f.write(self._format_directory_tree(results['directory_structure']))
            f.write("```\n\n")
            
            # File formats
            f.write("## File Formats\n\n")
            if results.get('file_formats'):
                f.write("| Extension | Count | Total Size (MB) | Examples |\n")
                f.write("|-----------|-------|-----------------|----------|\n")
                for ext, info in results['file_formats'].items():
                    examples = ', '.join(info['examples'][:2])
                    f.write(f"| {ext} | {info['count']} | {info['total_size_mb']:.2f} | {examples} |\n")
            f.write("\n")
            
            # Image properties
            f.write("## Image Properties\n\n")
            img_props = results.get('image_properties', {})
            if img_props and 'error' not in img_props:
                f.write(f"- **Total Images**: {img_props.get('total_images', 'Unknown')}\n")
                f.write(f"- **Sample Size Analyzed**: {img_props.get('sample_size', 0)}\n")
                
                if 'unique_dimensions' in img_props:
                    f.write("\n### Image Dimensions\n\n")
                    for dim_info in img_props['unique_dimensions']:
                        f.write(f"- {dim_info['shape']}: {dim_info['count']} images\n")
                
                if 'unique_bit_depths' in img_props:
                    f.write(f"\n- **Bit Depths**: {', '.join(img_props['unique_bit_depths'])}\n")
                
                if 'avg_file_size_mb' in img_props:
                    f.write(f"- **Average File Size**: {img_props['avg_file_size_mb']:.2f} MB\n")
            f.write("\n")
            
            # Metadata analysis
            f.write("## Metadata Files\n\n")
            metadata = results.get('metadata_analysis', {})
            if metadata.get('files_found'):
                f.write("### Files Found\n\n")
                for file in metadata['files_found']:
                    f.write(f"- `{file}`\n")
                
                # CSV analysis
                if metadata.get('csv_analysis'):
                    f.write("\n### CSV Files Analysis\n\n")
                    for filename, analysis in metadata['csv_analysis'].items():
                        f.write(f"#### {filename}\n\n")
                        if 'error' not in analysis:
                            f.write(f"- Shape: {analysis['shape']}\n")
                            f.write(f"- Columns: {', '.join(analysis['columns'][:10])}\n")
                            if analysis.get('sample_values'):
                                f.write("- Important columns found:\n")
                                for col, values in analysis['sample_values'].items():
                                    f.write(f"  - `{col}`: {values[:5]}\n")
            else:
                f.write("No metadata files found.\n")
            f.write("\n")
            
            # Data organization
            f.write("## Data Organization\n\n")
            org = results.get('data_organization', {})
            for key, value in org.items():
                if value:
                    f.write(f"- **{key.replace('_', ' ').title()}**: {value}\n")
            f.write("\n")
            
            # Sample files
            f.write("## Sample Files\n\n")
            for file in results.get('sample_files', []):
                f.write(f"- `{file}`\n")
            f.write("\n")
            
            # Issues
            if results.get('potential_issues'):
                f.write("## Potential Issues\n\n")
                for issue in results['potential_issues']:
                    f.write(f"- ⚠️ {issue}\n")
            else:
                f.write("## Potential Issues\n\n")
                f.write("No issues detected.\n")
        
        log_message(f"Exploration report saved to {report_path}", 
                   level='info', logger=self.logger)
    
    def _format_directory_tree(self, structure: Dict[str, Any], indent: int = 0) -> str:
        """Format directory structure as tree"""
        tree = ""
        prefix = "  " * indent
        
        tree += f"{prefix}{structure['name']}/\n"
        
        if 'files' in structure:
            for ext, count in structure['files'].items():
                tree += f"{prefix}  [{count} {ext} files]\n"
        
        if 'children' in structure:
            for child in structure['children']:
                if child['type'] == 'directory':
                    tree += self._format_directory_tree(child, indent + 1)
                else:
                    tree += f"{prefix}  {child['name']}\n"
        
        return tree
    
    def explore_all(self):
        """Explore all datasets"""
        datasets = self.config['datasets']
        
        log_message(f"Starting exploration of {len(datasets)} datasets", 
                   level='info', logger=self.logger)
        
        summary = {}
        
        for dataset_name in datasets.keys():
            print(f"\n{'='*60}")
            print(f"Exploring: {dataset_name}")
            print('='*60)
            
            results = self.explore_dataset(dataset_name)
            
            if results:
                summary[dataset_name] = {
                    'status': 'completed',
                    'issues': results.get('potential_issues', [])
                }
                print(f"✓ Exploration complete for {dataset_name}")
            else:
                summary[dataset_name] = {
                    'status': 'failed',
                    'issues': ['Dataset not found']
                }
                print(f"✗ Failed to explore {dataset_name}")
        
        # Save summary
        summary_path = self.exploration_path / "exploration_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"\n{'='*60}")
        print("EXPLORATION SUMMARY")
        print('='*60)
        
        for dataset_name, info in summary.items():
            if info['status'] == 'completed':
                if info['issues']:
                    print(f"⚠️ {dataset_name}: Completed with issues")
                    for issue in info['issues']:
                        print(f"   - {issue}")
                else:
                    print(f"✓ {dataset_name}: Completed successfully")
            else:
                print(f"✗ {dataset_name}: Failed")
        
        print(f"\nExploration reports saved to: {self.exploration_path}")


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Explore mammography dataset structures")
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Path to configuration file')
    parser.add_argument('--dataset', type=str, default=None,
                       help='Specific dataset to explore (default: all)')
    
    args = parser.parse_args()
    
    # Initialize explorer
    explorer = DatasetExplorer(args.config)
    
    if args.dataset:
        # Explore specific dataset
        explorer.explore_dataset(args.dataset)
    else:
        # Explore all datasets
        explorer.explore_all()
    
    print("\nExploration script completed!")


if __name__ == "__main__":
    main()