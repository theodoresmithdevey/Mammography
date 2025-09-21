# Unified Mammography Dataset (7 Public Sources)

## Dataset Description

This dataset combines and standardizes 7 public mammography datasets into a unified format optimized for machine learning research in breast cancer detection.

### Quick Facts
- **Total Images**: ~33,000+ full mammograms (ROIs and masks excluded)
- **Total Patients**: ~15,000+
- **Image Format**: 1024×1024 16-bit PNG
- **Labels**: Malignant, Benign, Normal
- **Splits**: Patient-based 70/15/15 (train/val/test)

## Datasets Included

| Dataset | Source | Images | Key Features |
|---------|--------|--------|--------------|
| **CBIS-DDSM** | Curated Breast Imaging Subset | 2,857 | Full mammograms only (filtered from 10,237 total, excluding ROIs/masks) |
| **Mini-MIAS** | Mammographic Image Analysis Society | 330 | Classic benchmark dataset |
| **CMMD** | Chinese Mammography Database | ~2,600 | Asian population |
| **INbreast** | Portuguese Database | 410 | High-quality with detailed annotations |
| **VinDr-Mammo** | Vietnamese Dataset | 20,000 | Largest, multi-rater annotations |
| **DMID** | Digital Mammography Image Database | 1,022 | Full frame images only (from TIFF folders, excluding masks) |
| **KAU-BCMD** | King Abdulaziz University | 2,378 | Middle Eastern population |

## Key Improvements

### 1. Standardized Format
- All images converted to 1024×1024 resolution
- 16-bit PNG format preserves full dynamic range
- Consistent naming convention across datasets

### 2. Adaptive Normalization
- Percentile-based normalization for optimal visibility
- Fixes dark image issues (especially INbreast)
- Full 16-bit range utilization

### 3. Quality Control
- **CBIS-DDSM**: Filtered for full mammograms only using SeriesDescription field and directory-based matching
- **DMID**: Only TIFF folder images used (full frames), excluding Mask/PLA folders
- All datasets verified to exclude ROIs, crops, and segmentation masks
- 100% pathology label extraction success
- Patient-based splits prevent data leakage

### 4. Unified Metadata
- Consistent pathology labels (malignant/benign/normal)
- Patient IDs preserved with dataset prefix
- View (CC/MLO) and laterality (L/R) information

## File Structure

```
data/
├── processed/
│   ├── cbis_ddsm/       # 2,857 images
│   ├── mini_mias/       # 330 images
│   ├── cmmd/            # ~2,600 images
│   ├── inbreast/        # 410 images
│   ├── vindr/           # 20,000 images
│   ├── dmid/            # 2,609 images
│   └── kau_bcmd/        # 2,378 images
├── catalog.csv          # Unified metadata
└── splits/
    ├── train.csv        # 70% of patients
    ├── val.csv          # 15% of patients
    └── test.csv         # 15% of patients
```

## Metadata Schema

`catalog.csv` contains:
```
dataset,patient_id,image_path,laterality,view,pathology
cbis_ddsm,P_00001,processed/cbis_ddsm/...,L,CC,malignant
```

## Usage

### Loading Images
```python
import pandas as pd
from PIL import Image
import numpy as np

# Load catalog
catalog = pd.read_csv('data/catalog.csv')

# Load train split
train_df = pd.read_csv('data/splits/train.csv')

# Load an image
img_path = train_df.iloc[0]['image_path']
img = Image.open(img_path)
img_array = np.array(img)  # 16-bit numpy array
```

### PyTorch DataLoader
```python
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

class MammographyDataset(Dataset):
    def __init__(self, csv_file, transform=None):
        self.data = pd.read_csv(csv_file)
        self.transform = transform
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        img_path = self.data.iloc[idx]['image_path']
        img = Image.open(img_path)
        label = self.data.iloc[idx]['pathology']
        
        if self.transform:
            img = self.transform(img)
        
        return img, label

# Create DataLoader
transform = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.5], std=[0.5])
])

train_dataset = MammographyDataset('data/splits/train.csv', transform)
train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
```

## Pathology Distribution

Approximate distribution across all datasets:
- **Normal**: ~40%
- **Benign**: ~35%
- **Malignant**: ~25%

Note: Exact percentages vary by dataset. Some images have "unknown" labels due to missing metadata.

## Technical Details

### Image Processing
- **Interpolation**: Lanczos (high-quality)
- **Padding**: Black (0) to maintain aspect ratio
- **Normalization**: Adaptive percentile-based (1st-99th)
- **Quality checks**: Non-zero pixels, intensity distribution

### Data Integrity
- **No data leakage**: Patient-based splits
- **Unique patient IDs**: Dataset prefix prevents collisions
- **Validation**: All images verified accessible
- **Consistency**: No mixed pathology per patient

## Known Limitations

1. **Class Imbalance**: More normal/benign than malignant cases
2. **Metadata Gaps**: Some images have unknown pathology
3. **Population Bias**: Varies by source dataset
4. **Resolution Variability**: Original resolutions vary significantly
5. **Annotation Quality**: Varies across datasets

## Citation

If using this unified dataset, please cite all original sources:

```bibtex
@article{lee2017curated,
  title={A curated mammography data set for use in computer-aided detection and diagnosis research},
  author={Lee, Rebecca Sawyer and others},
  journal={Scientific Data},
  year={2017}
}

@article{moreira2012inbreast,
  title={INbreast: toward a full-field digital mammographic database},
  author={Moreira, In{\^e}s C and others},
  journal={Academic Radiology},
  year={2012}
}

@article{nguyen2023vindr,
  title={VinDr-Mammo: A large-scale benchmark dataset for computer-aided diagnosis in mammography},
  author={Nguyen, Hieu T and others},
  journal={Scientific Data},
  year={2023}
}

# Add citations for CMMD, DMID, KAU-BCMD, Mini-MIAS
```

## License

This unified dataset compilation is provided for research purposes. Individual dataset licenses apply:
- CBIS-DDSM: Public Domain
- INbreast: Academic research only
- VinDr: CC BY 4.0
- Others: Check original sources

## Acknowledgments

Thanks to all the institutions and researchers who made these datasets publicly available for advancing breast cancer detection research.

## Contact

For issues or questions about this unified dataset, please open an issue on GitHub.

---
*Dataset compiled: September 2024*
*Pipeline Version: 1.0*