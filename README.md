# Mammography Dataset Pipeline

A comprehensive data processing pipeline for standardizing and unifying 7 public mammography datasets from Kaggle, creating a large-scale dataset suitable for deep learning research.

## Overview

This pipeline processes and standardizes mammography images from multiple public datasets into a unified format, creating a combined dataset of **32,191 images** from **7,079 unique patients**.

### Datasets Included

| Dataset | Images | Patients | Pathology Source |
|---------|--------|----------|------------------|
| VinDr-Mammo | 20,000 | 5,000 | BI-RADS scores |
| CMMD | 5,202 | 1,775 | Biopsy-confirmed |
| CBIS-DDSM | 2,857 | 1,460 | Biopsy-confirmed |
| KAU-BCMD | 2,378 | 601 | BI-RADS scores |
| DMID | 1,022 | 511 | Biopsy-confirmed |
| INbreast | 410 | 115 | BI-RADS scores |
| Mini-MIAS | 322 | 161 | Biopsy-confirmed |

All images are standardized to:
- **Format**: 16-bit PNG (grayscale)
- **Resolution**: 1024×1024 pixels  
- **Labels**: Malignant, Benign, Normal, or Unknown

## Quick Start

### 1. Setup Environment

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Kaggle API

Ensure your Kaggle API credentials are set up:
- The `kaggle.json` file should be in `~/.kaggle/`
- Run `chmod 600 ~/.kaggle/kaggle.json` for proper permissions

### 3. Run the Pipeline

Execute the scripts in order:

```bash
# Step 1: Download all datasets
python src/01_download.py

# Step 2: Explore dataset structures
python src/02_explore.py

# Step 3: Standardize images to 1024x1024 16-bit PNG
python src/03_standardize.py

# Step 4: Create unified catalog with train/val/test splits
python src/04_create_catalog.py
```

### Optional: Test with Sample Data First

To test the pipeline with a small sample before processing all data:

```bash
# Process only 100 images per dataset
python src/03_standardize.py --sample --sample-size 100
```

## Project Structure
```
mammography-pipeline/
├── README.md            # This file
├── requirements.txt     # Python dependencies
├── config.yaml          # Configuration file
├── src/                 # Source code
│   ├── 01_download.py   # Download datasets from Kaggle
│   ├── 02_explore.py    # Explore and document structures
│   ├── 03_standardize.py# Standardize images
│   ├── 04_create_catalog.py
│   └── utils.py         # Shared utilities
├── exploration/         # Dataset exploration reports
│   └── *_structure.md   # Detailed structure for each dataset
├── data/                
│   ├── raw/             # Original downloaded data
│   ├── processed/       # Standardized images
│   ├── catalog.csv      # Unified catalog
│   └── splits/          # Train/val/test splits
└── tests/               
    └── test_pipeline.py
```

## Output Format

### Standardized Images
- **Resolution**: 1024×1024 pixels
- **Format**: 16-bit PNG (grayscale)
- **Naming**: `{dataset}_{patient_id}_{laterality}_{view}_{hash}.png`

### Catalog Structure
The unified catalog (`data/catalog.csv`) contains:
- `dataset`: Source dataset name
- `patient_id`: Unique patient identifier (prefixed by dataset)
- `processed_path`: Path to standardized image
- `laterality`: L (left), R (right), or U (unknown)
- `view`: CC, MLO, ML, or U (unknown)
- `pathology`: malignant, benign, normal, or unknown

### Train/Val/Test Splits
- **Split by patient**, not by image (prevents data leakage)
- Default ratios: 70% train, 15% validation, 15% test
- Stratified by pathology label when possible

## Configuration

Edit `config.yaml` to customize:
- Dataset sources and metadata files
- Processing parameters (target size, interpolation method)
- Pathology label mappings
- Split ratios and random seed

## Dataset Information

| Dataset | Kaggle Source | Format | Size Estimate |
|---------|--------------|--------|---------------|
| CBIS-DDSM | `awsaf49/cbis-ddsm-breast-cancer-image-dataset` | JPG | ~10 GB |
| Mini-MIAS | `kmader/mias-mammography` | PNG | ~50 MB |
| CMMD | `tommyngx/cmmd2022` | DICOM | ~5 GB |
| INbreast | `ramanathansp20/inbreast-dataset` | Mixed | ~1 GB |
| VinDr-Mammo | `shantanughosh/vindr-mammogram-dataset-dicom-to-png` | PNG | ~20 GB |
| DMID | `orvile/dmid-breast-cancer-mammography-dataset-png` | PNG | ~2 GB |
| KAU-BCMD | `orvile/kau-bcmd-mamography-dataset` | PNG | ~1 GB |

**Note**: RSNA dataset is excluded by default due to its large size (100+ GB).

## Testing

Run the test suite to verify the pipeline:

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v
```

Key tests include:
- Patient ID extraction
- Pathology label normalization
- Image standardization
- Data leakage prevention
- Image quality validation

## Common Commands

```bash
# Download specific dataset
python src/01_download.py --dataset cbis_ddsm

# Explore specific dataset
python src/02_explore.py --dataset mini_mias

# Process with custom config
python src/03_standardize.py --config custom_config.yaml

# Force re-download of datasets
python src/01_download.py --force

# Verify downloads without downloading
python src/01_download.py --verify-only
```

## Troubleshooting

### Kaggle API Issues
- Ensure `kaggle.json` is in `~/.kaggle/` with correct permissions
- Verify API key is valid and active

### Memory Issues
- Process datasets individually: `python src/03_standardize.py --dataset [name]`
- Use sampling: `python src/03_standardize.py --sample --sample-size 50`.

### Missing Metadata
- Check exploration reports in `exploration/` directory
- Metadata file names may vary; check actual downloaded files

### Storage Space
- Each dataset requires 2-3x its download size during processing
- Processed images are larger (16-bit vs 8-bit)
- Consider processing datasets sequentially and cleaning raw data

## Data Quality Notes

- Some images may have `unknown` pathology labels if metadata is missing
- View and laterality extraction is based on filename patterns
- Images failing quality checks (too small, all black/white) are skipped
- Patient IDs are prefixed with dataset name to prevent cross-dataset collisions

## Citation

If you use this pipeline, please cite the original dataset papers:
- CBIS-DDSM: [Lee et al., 2017](https://doi.org/10.1038/sdata.2017.177)
- Mini-MIAS: [Suckling et al., 1994](http://peipa.essex.ac.uk/info/mias.html)
- CMMD: [Cui et al., 2022](https://doi.org/10.1016/j.media.2022.102661)
- INbreast: [Moreira et al., 2012](https://doi.org/10.1016/j.acra.2011.09.014)
- VinDr-Mammo: [Nguyen et al., 2023](https://doi.org/10.1038/s41597-023-02100-7)

## License

This pipeline code is provided as-is for research purposes. Please refer to individual dataset licenses for usage restrictions.
