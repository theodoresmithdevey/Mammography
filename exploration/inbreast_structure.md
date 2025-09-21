# INBREAST Dataset Structure

**Path**: `data/raw/inbreast`

## Directory Structure

```
inbreast/
  INbreast Release 1.0/
    [1 .csv files]
    [1 .xls files]
    [1 .txt files]
    [1 .pdf files]
    AllDICOMs/
      [410 .dcm files]
      [2 .m files]
    AllROI/
      [343 .roi files]
    AllXML/
      [343 .xml files]
    MedicalReports/
      [117 .txt files]
    PectoralMuscle/
      Pectoral Muscle ROI/
      Pectoral Muscle XML/
```

## File Formats

| Extension | Count | Total Size (MB) | Examples |
|-----------|-------|-----------------|----------|
| .pdf | 1 | 1.05 | INbreast Release 1.0/inbreast.pdf |
| .xls | 1 | 0.12 | INbreast Release 1.0/INbreast.xls |
| .txt | 118 | 0.06 | INbreast Release 1.0/README.txt, INbreast Release 1.0/MedicalReports/fbb55bf7fff48540.txt |
| .csv | 1 | 0.02 | INbreast Release 1.0/INbreast.csv |
| .roi | 544 | 3.23 | INbreast Release 1.0/AllROI/50998086.roi, INbreast Release 1.0/AllROI/50996083.roi |
| .dcm | 410 | 8278.39 | INbreast Release 1.0/AllDICOMs/22670301_98429c0bdf78c0c7_MG_L_CC_ANON.dcm, INbreast Release 1.0/AllDICOMs/51049543_6f64793857feb5d0_MG_R_CC_ANON.dcm |
| .m | 2 | 0.00 | INbreast Release 1.0/AllDICOMs/inbreastBuilder.m, INbreast Release 1.0/AllDICOMs/read_mixed_csv.m |
| .xml | 544 | 305.77 | INbreast Release 1.0/AllXML/24055779.xml, INbreast Release 1.0/AllXML/22580015.xml |

## Image Properties

- **Total Images**: 410
- **Sample Size Analyzed**: 20

### Image Dimensions

- (3328, 2560): 14 images
- (4084, 3328): 6 images

- **Bit Depths**: uint16
- **Average File Size**: 19.15 MB

## Metadata Files

### Files Found

- `INbreast Release 1.0/INbreast.csv`
- `INbreast Release 1.0/INbreast.xls`
- `INbreast Release 1.0/README.txt`

## Data Organization

- **Patient Organization**: Unclear folder organization

## Sample Files

- `INbreast Release 1.0/AllDICOMs/22670301_98429c0bdf78c0c7_MG_L_CC_ANON.dcm`
- `INbreast Release 1.0/AllDICOMs/51049543_6f64793857feb5d0_MG_R_CC_ANON.dcm`
- `INbreast Release 1.0/AllDICOMs/24055149_606e9b184978a350_MG_L_ML_ANON.dcm`
- `INbreast Release 1.0/INbreast.csv`

## Potential Issues

No issues detected.
