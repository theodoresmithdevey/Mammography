# Mammography Dataset Catalog Report

## Overview

- **Total Images**: 32,191
- **Total Patients**: 10,079
- **Number of Datasets**: 7

## Dataset Breakdown

| Dataset | Images | Patients | Malignant | Benign | Normal | Unknown |
|---------|--------|----------|-----------|---------|---------|----------|
| cbis_ddsm | 2857 | 1460 | 1269 | 1588 | 0 | 0 |
| mini_mias | 322 | 322 | 52 | 63 | 207 | 0 |
| cmmd | 5202 | 1775 | 4094 | 1108 | 0 | 0 |
| inbreast | 410 | 410 | 100 | 23 | 287 | 0 |
| vindr | 20000 | 5000 | 988 | 930 | 18082 | 0 |
| dmid | 1022 | 511 | 244 | 308 | 400 | 70 |
| kau_bcmd | 2378 | 601 | 126 | 387 | 1865 | 0 |

## Overall Pathology Distribution

- **Normal**: 20,841 (64.7%)
- **Malignant**: 6,873 (21.4%)
- **Benign**: 4,407 (13.7%)
- **Unknown**: 70 (0.2%)

## Train/Val/Test Splits

| Split | Images | Patients | Malignant | Benign | Normal | Unknown |
|-------|--------|----------|-----------|---------|---------|----------|
| Train | 22502 | 7055 | 4919 | 3042 | 14487 | 54 |
| Val | 4837 | 1512 | 974 | 679 | 3174 | 10 |
| Test | 4852 | 1512 | 980 | 686 | 3180 | 6 |

## Data Quality Metrics

- Images with unknown pathology: 70 (0.2%)
- Images with unknown view: 27212
- Images with unknown laterality: 29403

## File Locations

- **Unified Catalog**: `data/catalog.csv`
- **Train Split**: `data/splits/train.csv`
- **Val Split**: `data/splits/val.csv`
- **Test Split**: `data/splits/test.csv`
