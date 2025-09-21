# KAU_BCMD Dataset Structure

**Path**: `data/raw/kau_bcmd`

## Directory Structure

```
kau_bcmd/
  King Abdulaziz University Mammogram Dataset/
    birads1/
      [1865 .png files]
    birads3/
      king_birads3/
    birads4/
      [102 .png files]
    birads5/
      [24 .png files]
```

## File Formats

| Extension | Count | Total Size (MB) | Examples |
|-----------|-------|-----------------|----------|
| .png | 2378 | 6824.00 | King Abdulaziz University Mammogram Dataset/birads1/2016_BC014181_ CC_R.png, King Abdulaziz University Mammogram Dataset/birads1/2018_BC015561_ MLO_L.png |

## Image Properties

- **Total Images**: 2378
- **Sample Size Analyzed**: 20

### Image Dimensions

- (3584, 2816): 16 images
- (578, 467): 3 images
- (577, 1284): 1 images

- **Bit Depths**: uint16
- **Average File Size**: 3.89 MB

## Metadata Files

No metadata files found.

## Data Organization

- **Patient Organization**: Unclear folder organization
- **View Pairing**: CC and MLO views found (CC: 51, MLO: 49)

## Sample Files

- `King Abdulaziz University Mammogram Dataset/birads1/2016_BC014181_ CC_R.png`
- `King Abdulaziz University Mammogram Dataset/birads1/2018_BC015561_ MLO_L.png`
- `King Abdulaziz University Mammogram Dataset/birads1/2018_BC004221_ CC_L.png`

## Potential Issues

- ⚠️ No metadata files found
- ⚠️ Small images detected: (578, 467) (might be crops or thumbnails)
