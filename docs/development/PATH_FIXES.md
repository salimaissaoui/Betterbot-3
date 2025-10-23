# Path Handling Fixes

## Problem
The processed and cleaned data was not being saved into the correct project subfolders because the main script was using relative paths that didn't resolve correctly depending on the working directory.

## Solution
Updated all path handling in `main.py` to use absolute paths based on the project root directory.

## Changes Made

### 1. Updated `setup_directories()` method
- Added `self.project_root = os.path.dirname(os.path.abspath(__file__))` to get absolute project root
- Changed all directory creation to use absolute paths

### 2. Updated `setup_logging()` method
- Changed log file path to use absolute path: `os.path.join(logs_dir, ...)`

### 3. Updated `step_1_fetch_data()` method
- Changed raw data save path to: `os.path.join(self.project_root, "data", "raw", "raw_data")`
- Updated file tracking to use absolute paths

### 4. Updated `step_2_clean_data()` method
- Changed input directory to: `os.path.join(self.project_root, "data", "raw")`
- Changed output directory to: `os.path.join(self.project_root, "data", "cleaned")`
- Updated report path to use absolute path

### 5. Updated `step_3_calculate_indicators()` method
- Changed input directory to: `os.path.join(self.project_root, "data", "cleaned")`
- Changed output directory to: `os.path.join(self.project_root, "data", "processed")`

### 6. Updated `step_4_create_visualizations()` method
- Changed all paths to use absolute paths based on `self.project_root`

### 7. Updated `generate_pipeline_report()` method
- Changed report path to use absolute path

## File Structure Now Working
```
C:\Users\salim\Downloads\Betterbot 3\
├── data/
│   ├── raw/         ← Raw IBKR data saved here
│   ├── cleaned/     ← Cleaned data saved here
│   └── processed/   ← Data with indicators saved here
├── visualizations/  ← Charts saved here
├── reports/         ← Reports saved here
└── logs/           ← Log files saved here
```

## Verification
- Created `test_paths_simple.py` to verify path handling
- All directories are correctly resolved to absolute paths
- File operations work correctly within the project structure

## Usage
The pipeline now correctly saves all files within the project directory regardless of the working directory when the script is run:

```bash
# Works from project root
python main.py --quick

# Works from any directory
cd /some/other/directory
python "C:\Users\salim\Downloads\Betterbot 3\main.py" --quick
```

All files will still be saved in the correct project subdirectories.