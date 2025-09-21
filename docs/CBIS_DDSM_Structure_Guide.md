# CBIS-DDSM Dataset Structure Guide

## Overview
CBIS-DDSM (Curated Breast Imaging Subset of Digital Database for Screening Mammography) is a curated version of the DDSM dataset. It contains 2,620 mammography studies from 1,566 participants.

## Dataset Organization

### 1. Image Types (Critical to Understand)
CBIS-DDSM contains THREE types of images per case:
- **Full mammograms**: Complete breast images (what you typically want)
- **ROI (cropped) images**: Small regions containing the abnormality
- **ROI masks**: Binary masks showing the exact abnormality location

**⚠️ Critical**: Most directories contain ROI/mask images. Full mammograms are the minority (~2,857 out of 10,238 total images).

### 2. Directory Structure
```
cbis_ddsm/
├── jpeg/                    # All images converted to JPEG format
│   └── {long_directory_id}/ # Directory with unique DICOM-style ID
│       └── {image_id}.jpg   # Individual images (e.g., 1-232.jpg)
└── csv/                      # Metadata files
    ├── dicom_info.csv        # CRITICAL: Maps images to patient IDs
    ├── Mass-Training-Description.csv
    ├── Mass-Test-Description.csv
    ├── Calc-Training-Description.csv
    └── Calc-Test-Description.csv
```

### 3. Directory ID Format
Each directory has a long ID like: `1.3.6.1.4.1.9590.100.1.2.374115997612041521536486041137878371108`
- These are DICOM UIDs
- Same patient can have multiple directories
- Directory name does NOT indicate patient ID

## CSV Files Structure

### 1. dicom_info.csv (Most Important)
**10,238 rows** - One row per image file

Key columns:
- `PatientID`: Full patient identifier (e.g., "Calc-Training_P_00038_LEFT_CC")
- `SeriesDescription`: Indicates image type:
  - "full mammogram images" → Full mammogram (what you want)
  - "cropped images" → ROI crop
  - "ROI mask images" → Binary mask
- `image_path`: Relative path to DICOM file
- `SeriesInstanceUID`: Maps to directory names
- `Modality`, `Laterality`, `ImageLaterality`: Additional metadata

**Patient ID Format in dicom_info.csv:**
- Format: `{Split}_{Case_Type}_P_{Number}_{Laterality}_{View}`
- Example: `Calc-Training_P_00038_LEFT_CC`
- The actual patient ID is the `P_#####` portion

### 2. Mass/Calc Description CSVs
Four files for different splits and abnormality types:
- `Mass-Training-Description.csv` (1,318 rows)
- `Mass-Test-Description.csv` (378 rows)  
- `Calc-Training-Description.csv` (1,546 rows)
- `Calc-Test-Description.csv` (326 rows)

Key columns:
- `patient_id`: Clean format like "P_00038"
- `left_cc_path`, `left_mlo_path`, `right_cc_path`, `right_mlo_path`: Paths to full mammograms
- `pathology`: "MALIGNANT" or "BENIGN" or "BENIGN_WITHOUT_CALLBACK"
- `image_view`: CC or MLO
- `abnormality_type`: "mass" or "calcification"
- Assessment scores and BI-RADS ratings

## Critical Implementation Details

### 1. Patient ID Extraction
```python
# WRONG - Don't use filename as patient ID
patient_id = "1-232"  # This is NOT unique!

# CORRECT - Extract from dicom_info.csv
# 1. Match directory + filename to find row in dicom_info.csv
# 2. Extract PatientID column
# 3. Parse out the P_##### portion
patient_id = "P_00038"  # Correct unique patient ID
```

### 2. Filtering for Full Mammograms
```python
# Method 1: Use SeriesDescription in dicom_info.csv
full_mammograms = dicom_df[
    dicom_df['SeriesDescription'].str.contains('full mammogram', case=False)
]

# Method 2: Build list from Mass/Calc description files
# These files only reference full mammograms in their path columns
```

### 3. Common Pitfalls

**Pitfall 1: Counting all images**
- ❌ Wrong: "CBIS-DDSM has 10,238 images"
- ✅ Right: "CBIS-DDSM has 2,857 full mammogram images (10,238 total including ROIs/masks)"

**Pitfall 2: Using directory or filename as patient ID**
- ❌ Wrong: Using "1-232" as patient ID (multiple patients can have this filename)
- ✅ Right: Looking up actual patient ID from metadata

**Pitfall 3: Not filtering image types**
- ❌ Wrong: Processing all images including ROIs and masks
- ✅ Right: Filtering for only "full mammogram images"

**Pitfall 4: Assuming one directory = one patient**
- ❌ Wrong: Using directory name as patient identifier
- ✅ Right: One patient has multiple directories (different views/times)

### 4. Patient Count Verification
- Total participants: 1,566
- Participants with full mammograms: 1,460
- Participants with only cropped images: 106
- Total full mammogram images: 2,857

### 5. Pathology Labels
CBIS-DDSM provides high-quality pathology labels:
- Source: Biopsy-proven results
- Values: "MALIGNANT", "BENIGN", "BENIGN_WITHOUT_CALLBACK"
- Location: `pathology` column in Mass/Calc description files
- Coverage: All cases have pathology labels

## Sample Code for Correct Processing

```python
import pandas as pd
from pathlib import Path

def process_cbis_ddsm(data_path):
    # Load metadata
    dicom_info = pd.read_csv(data_path / 'csv/dicom_info.csv')
    
    # Filter for full mammograms only
    full_mammos = dicom_info[
        dicom_info['SeriesDescription'].str.contains('full mammogram', case=False)
    ].copy()
    
    # Extract clean patient IDs
    def extract_patient_id(patient_id_full):
        if 'P_' in str(patient_id_full):
            return 'P_' + str(patient_id_full).split('P_')[1].split('_')[0]
        return None
    
    full_mammos['clean_patient_id'] = full_mammos['PatientID'].apply(extract_patient_id)
    
    # Load pathology from description files
    pathology_map = {}
    for csv_file in ['Mass-Training-Description.csv', 'Mass-Test-Description.csv',
                     'Calc-Training-Description.csv', 'Calc-Test-Description.csv']:
        df = pd.read_csv(data_path / 'csv' / csv_file)
        for _, row in df.iterrows():
            pathology_map[row['patient_id']] = row['pathology']
    
    # Process images
    for _, row in full_mammos.iterrows():
        patient_id = row['clean_patient_id']
        pathology = pathology_map.get(patient_id, 'unknown')
        # Process the image...
```

## Key Takeaways

1. **Always use dicom_info.csv** to map images to patient IDs
2. **Filter for full mammograms** - only ~28% of images are full mammograms
3. **Patient ID is P_#####** format, not the filename or directory name
4. **Cross-reference with description CSVs** for pathology labels
5. **Expect 1,460 unique patients** with full mammograms (not 1,566)

## Dataset Statistics
- Train/Test split: Provided by dataset (use Mass/Calc-Training vs Test files)
- Pathology distribution: ~44% malignant, ~56% benign
- Views: CC (craniocaudal) and MLO (mediolateral oblique)
- Laterality: LEFT and RIGHT breasts