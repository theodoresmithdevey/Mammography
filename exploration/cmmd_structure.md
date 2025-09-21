# CMMD Dataset Structure

**Path**: `data/raw/cmmd`

## Directory Structure

```
cmmd/
  TheChineseMammographyDatabase/
    [1 .xlsx files]
    [1 .csv files]
    CMMD/
      [1  files]
      D1-0001/
      D1-0002/
      D1-0003/
      D1-0004/
      D1-0005/
      D1-0006/
      D1-0007/
      D1-0008/
      D1-0009/
      D1-0010/
      D1-0011/
      D1-0012/
      D1-0013/
      D1-0014/
      D1-0015/
      D1-0016/
      D1-0017/
      D1-0018/
      D1-0019/
      D1-0020/
      ... and 1755 more directories
```

## File Formats

| Extension | Count | Total Size (MB) | Examples |
|-----------|-------|-----------------|----------|
| .xlsx | 1 | 0.07 | TheChineseMammographyDatabase/CMMD_clinicaldata_revision.xlsx |
| .csv | 1 | 0.65 | TheChineseMammographyDatabase/metadata.csv |
|  | 1 | 0.00 | TheChineseMammographyDatabase/CMMD/LICENSE |
| .dcm | 5202 | 21802.83 | TheChineseMammographyDatabase/CMMD/D1-0689/07-18-2010-NA-NA-69384/1.000000-NA-69333/1-2.dcm, TheChineseMammographyDatabase/CMMD/D1-0689/07-18-2010-NA-NA-69384/1.000000-NA-69333/1-1.dcm |

## Image Properties

- **Total Images**: 5202
- **Sample Size Analyzed**: 20

### Image Dimensions

- (2294, 1914): 20 images

- **Bit Depths**: uint16
- **Average File Size**: 4.19 MB

## Metadata Files

### Files Found

- `TheChineseMammographyDatabase/metadata.csv`
- `TheChineseMammographyDatabase/CMMD_clinicaldata_revision.xlsx`

## Data Organization

- **Patient Organization**: Unclear folder organization

## Sample Files

- `TheChineseMammographyDatabase/CMMD/D1-0689/07-18-2010-NA-NA-69384/1.000000-NA-69333/1-2.dcm`
- `TheChineseMammographyDatabase/CMMD/D1-0689/07-18-2010-NA-NA-69384/1.000000-NA-69333/1-1.dcm`
- `TheChineseMammographyDatabase/CMMD/D1-1569/07-18-2011-NA-NA-25731/1.000000-NA-44597/1-2.dcm`
- `TheChineseMammographyDatabase/metadata.csv`

## Potential Issues

No issues detected.
