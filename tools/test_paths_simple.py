#!/usr/bin/env python3
"""
Simple test to verify path handling is working correctly
"""

import os
import sys

def test_basic_paths():
    """Test basic path functionality"""
    print("Testing Basic Path Resolution")
    print("=" * 40)

    # Get project root (parent of tools directory)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(f"Project root: {project_root}")

    # Test directory paths
    directories = [
        'data/raw',
        'data/cleaned',
        'data/processed',
        'reports',
        'visualizations',
        'logs'
    ]

    print("\nDirectory Status:")
    for directory in directories:
        full_path = os.path.join(project_root, directory)
        exists = os.path.exists(full_path)
        status = "[OK]" if exists else "[MISSING]"
        print(f"{status} {full_path}")

    # Test file operations
    print("\nTesting File Operations:")
    reports_dir = os.path.join(project_root, "reports")
    test_file = os.path.join(reports_dir, "test_file.txt")

    try:
        # Create directory if needed
        os.makedirs(reports_dir, exist_ok=True)

        # Write test file
        with open(test_file, 'w') as f:
            f.write("Test content")
        print(f"[OK] File write test passed: {test_file}")

        # Read test file
        with open(test_file, 'r') as f:
            content = f.read()
        print(f"[OK] File read test passed, content: '{content}'")

        # Clean up
        os.remove(test_file)
        print("[OK] File cleanup completed")

        return True

    except Exception as e:
        print(f"[ERROR] File operation failed: {e}")
        return False

if __name__ == "__main__":
    print("Path Testing for IBKR Data Toolkit")
    print("=" * 50)

    success = test_basic_paths()

    if success:
        print("\n[SUCCESS] Path handling is working correctly!")
        print("\nThe main pipeline script should now save files to:")
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Use actual project root
        print(f"  Raw data: {os.path.join(project_root, 'data', 'raw')}")
        print(f"  Cleaned data: {os.path.join(project_root, 'data', 'cleaned')}")
        print(f"  Processed data: {os.path.join(project_root, 'data', 'processed')}")
        print(f"  Visualizations: {os.path.join(project_root, 'visualizations')}")
        print(f"  Reports: {os.path.join(project_root, 'reports')}")
        print(f"  Logs: {os.path.join(project_root, 'logs')}")
        print("\nYou can now run: python scripts/main.py --quick")
    else:
        print("\n[FAILED] Path setup failed")

    sys.exit(0 if success else 1)