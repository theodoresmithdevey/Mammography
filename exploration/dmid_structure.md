# DMID Dataset Structure

**Path**: `data/raw/dmid`

## Directory Structure

```
dmid/
  DMID_PNG/
    [1 .xlsx files]
    1024/
      Masks/
      PLA/
      TIFF/
    512/
      Mask/
      PLA_PNG/
      TIFF/
    Reports/
      [510 .txt files]
```

## File Formats

| Extension | Count | Total Size (MB) | Examples |
|-----------|-------|-----------------|----------|
| .xlsx | 1 | 0.04 | DMID_PNG/Metadata.xlsx |
| .txt | 510 | 0.14 | DMID_PNG/Reports/Img231.txt, DMID_PNG/Reports/Img225.txt |
| .png | 2098 | 339.98 | DMID_PNG/512/Mask/IMG469.png, DMID_PNG/512/Mask/IMG327.png |

## Image Properties

- **Total Images**: 2098
- **Sample Size Analyzed**: 20

### Image Dimensions

- (512, 512): 12 images
- (1024, 1024): 8 images

- **Bit Depths**: uint16
- **Average File Size**: 0.11 MB

## Metadata Files

### Files Found

- `DMID_PNG/Metadata.xlsx`

## Data Organization

- **Patient Organization**: Unclear folder organization

## Sample Files

- `DMID_PNG/512/Mask/IMG469.png`
- `DMID_PNG/512/Mask/IMG327.png`
- `DMID_PNG/512/Mask/IMG441.png`

## Potential Issues

No issues detected.
