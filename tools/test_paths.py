#!/usr/bin/env python3
"""
Test script to verify that path handling is working correctly
"""

import os
import sys

# Add src to path
project_root = os.path.dirname(os.path.dirname(__file__))  # Parent of tools directory
sys.path.insert(0, os.path.join(project_root, 'src'))

def test_paths():
    """Test that all paths are correctly resolved"""
    print("Testing Path Resolution")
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
    all_exist = True
    for directory in directories:
        full_path = os.path.join(project_root, directory)
        exists = os.path.exists(full_path)
        status = "[OK]" if exists else "[MISSING]"
        print(f"{status} {full_path} {'(exists)' if exists else '(missing)'}")
        if not exists:
            all_exist = False

    # Test creating directories
    if not all_exist:
        print("\nCreating missing directories...")
        for directory in directories:
            full_path = os.path.join(project_root, directory)
            os.makedirs(full_path, exist_ok=True)
            print(f"[CREATED] {full_path}")

    # Test pipeline import
    print("\nTesting Pipeline Import:")
    try:
        from main import IBKRPipeline
        pipeline = IBKRPipeline(verbose=False)
        print(f"[OK] Pipeline imported successfully")
        print(f"[OK] Project root set to: {pipeline.project_root}")
    except Exception as e:
        print(f"[ERROR] Pipeline import failed: {e}")
        return False

    # Test file operations
    print("\nTesting File Operations:")
    test_file = os.path.join(project_root, "reports", "test_file.txt")
    try:
        with open(test_file, 'w') as f:
            f.write("Test file content")
        print(f"[OK] File write test passed: {test_file}")

        # Clean up
        os.remove(test_file)
        print("[OK] File cleanup completed")
    except Exception as e:
        print(f"[ERROR] File operation failed: {e}")
        return False

    print("\nAll path tests passed!")
    return True

if __name__ == "__main__":
    success = test_paths()
    if success:
        print("\n[SUCCESS] Ready to run the pipeline!")
        print("Try: python main.py --quick")
    else:
        print("\n[FAILED] Path setup failed - please check the errors above")

    sys.exit(0 if success else 1)