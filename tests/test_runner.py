#!/usr/bin/env python3
"""
Test runner script for IBKR Data Toolkit

This script provides various test execution options and utilities.

Usage:
    python tests/test_runner.py                    # Run all tests
    python tests/test_runner.py --unit             # Run only unit tests
    python tests/test_runner.py --integration      # Run only integration tests
    python tests/test_runner.py --smoke            # Run smoke tests
    python tests/test_runner.py --coverage         # Run with coverage report
    python tests/test_runner.py --fast             # Run fast tests only
"""

import argparse
import subprocess
import sys
import os
from pathlib import Path


class TestRunner:
    """Test runner for IBKR Data Toolkit"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.tests_dir = self.project_root / "tests"

    def run_command(self, cmd, description="Running tests"):
        """Run a command and handle output"""
        print(f"\n[TEST] {description}")
        print("=" * 60)
        print(f"Command: {' '.join(cmd)}")
        print("=" * 60)

        try:
            # Use virtual environment Python if available
            venv_python = self.project_root / ".venv" / "Scripts" / "python.exe"
            if venv_python.exists() and cmd[0] == "python":
                cmd[0] = str(venv_python)

            result = subprocess.run(cmd, cwd=self.project_root, check=True)
            print(f"\n[OK] {description} completed successfully!")
            return result.returncode
        except subprocess.CalledProcessError as e:
            print(f"\n[ERROR] {description} failed with exit code {e.returncode}")
            return e.returncode
        except FileNotFoundError:
            print(f"\n[ERROR] pytest not found. Please install pytest: pip install pytest")
            return 1

    def run_unit_tests(self):
        """Run unit tests only"""
        cmd = [
            "python", "-m", "pytest",
            "tests/unit/",
            "-v",
            "--tb=short",
            "-m", "not slow"
        ]
        return self.run_command(cmd, "Unit Tests")

    def run_integration_tests(self):
        """Run integration tests only"""
        cmd = [
            "python", "-m", "pytest",
            "tests/integration/",
            "-v",
            "--tb=short"
        ]
        return self.run_command(cmd, "Integration Tests")

    def run_smoke_tests(self):
        """Run smoke tests for basic functionality"""
        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "-v",
            "--tb=short",
            "-m", "smoke or (unit and not slow)",
            "--maxfail=5"
        ]
        return self.run_command(cmd, "Smoke Tests")

    def run_all_tests(self):
        """Run all tests"""
        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "-v",
            "--tb=short"
        ]
        return self.run_command(cmd, "All Tests")

    def run_with_coverage(self):
        """Run tests with coverage report"""
        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "--cov=src/ibkr_data_toolkit",
            "--cov-report=html:reports/coverage",
            "--cov-report=term-missing",
            "--cov-fail-under=70",
            "-v"
        ]
        return self.run_command(cmd, "Tests with Coverage")

    def run_fast_tests(self):
        """Run fast tests only (excluding slow tests)"""
        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "-v",
            "--tb=short",
            "-m", "not slow and not network and not ibkr"
        ]
        return self.run_command(cmd, "Fast Tests")

    def run_specific_module(self, module_name):
        """Run tests for a specific module"""
        test_file = self.tests_dir / "unit" / f"test_{module_name}.py"
        if not test_file.exists():
            print(f"❌ Test file not found: {test_file}")
            return 1

        cmd = [
            "python", "-m", "pytest",
            str(test_file),
            "-v",
            "--tb=short"
        ]
        return self.run_command(cmd, f"Tests for {module_name}")

    def run_parallel_tests(self):
        """Run tests in parallel using pytest-xdist"""
        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "-v",
            "--tb=short",
            "-n", "auto"  # Use all available CPU cores
        ]
        return self.run_command(cmd, "Parallel Tests")

    def check_test_environment(self):
        """Check if test environment is properly set up"""
        print("\n[CHECK] Checking Test Environment")
        print("=" * 40)

        issues = []

        # Check pytest installation
        try:
            import pytest
            print(f"[OK] pytest installed: {pytest.__version__}")
        except ImportError:
            issues.append("pytest not installed")
            print("[ERROR] pytest not installed")

        # Check coverage tools
        try:
            import coverage
            print(f"[OK] coverage installed: {coverage.__version__}")
        except ImportError:
            issues.append("coverage not installed")
            print("[ERROR] coverage not installed")

        # Check test dependencies
        dependencies = ['pandas', 'numpy', 'unittest.mock']
        for dep in dependencies:
            try:
                __import__(dep)
                print(f"[OK] {dep} available")
            except ImportError:
                issues.append(f"{dep} not available")
                print(f"[ERROR] {dep} not available")

        # Check project structure
        required_dirs = ['tests/unit', 'tests/integration', 'src/ibkr_data_toolkit']
        for dir_path in required_dirs:
            full_path = self.project_root / dir_path
            if full_path.exists():
                print(f"[OK] {dir_path} exists")
            else:
                issues.append(f"{dir_path} missing")
                print(f"[ERROR] {dir_path} missing")

        if issues:
            print(f"\n[ERROR] Issues found:")
            for issue in issues:
                print(f"  - {issue}")
            print(f"\nTo fix these issues:")
            print(f"  pip install pytest pytest-cov pytest-mock pytest-xdist")
            return False
        else:
            print(f"\n[OK] Test environment is properly configured!")
            return True

    def generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n[REPORT] Generating Comprehensive Test Report")
        print("=" * 50)

        # Create reports directory
        reports_dir = self.project_root / "reports"
        reports_dir.mkdir(exist_ok=True)

        # Run tests with detailed reporting
        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "--html=reports/test_report.html",
            "--self-contained-html",
            "--cov=src/ibkr_data_toolkit",
            "--cov-report=html:reports/coverage",
            "--cov-report=xml:reports/coverage.xml",
            "--junit-xml=reports/junit.xml",
            "-v"
        ]

        result = self.run_command(cmd, "Comprehensive Test Report")

        if result == 0:
            print(f"\n[REPORT] Reports generated in: {reports_dir}")
            print(f"  - HTML Test Report: reports/test_report.html")
            print(f"  - Coverage Report: reports/coverage/index.html")
            print(f"  - JUnit XML: reports/junit.xml")

        return result

    def list_available_tests(self):
        """List all available tests"""
        print("\n[LIST] Available Tests")
        print("=" * 30)

        cmd = [
            "python", "-m", "pytest",
            "tests/",
            "--collect-only",
            "-q"
        ]

        return self.run_command(cmd, "Test Collection")


def main():
    """Main test runner entry point"""
    parser = argparse.ArgumentParser(
        description="Test runner for IBKR Data Toolkit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tests/test_runner.py                    # Run all tests
  python tests/test_runner.py --unit             # Unit tests only
  python tests/test_runner.py --integration      # Integration tests only
  python tests/test_runner.py --smoke            # Smoke tests
  python tests/test_runner.py --coverage         # With coverage
  python tests/test_runner.py --fast             # Fast tests only
  python tests/test_runner.py --parallel         # Parallel execution
  python tests/test_runner.py --module data_fetcher  # Specific module
  python tests/test_runner.py --check            # Check environment
  python tests/test_runner.py --report           # Generate reports
        """
    )

    parser.add_argument('--unit', action='store_true', help='Run unit tests only')
    parser.add_argument('--integration', action='store_true', help='Run integration tests only')
    parser.add_argument('--smoke', action='store_true', help='Run smoke tests')
    parser.add_argument('--coverage', action='store_true', help='Run with coverage report')
    parser.add_argument('--fast', action='store_true', help='Run fast tests only')
    parser.add_argument('--parallel', action='store_true', help='Run tests in parallel')
    parser.add_argument('--module', help='Run tests for specific module')
    parser.add_argument('--check', action='store_true', help='Check test environment')
    parser.add_argument('--report', action='store_true', help='Generate comprehensive report')
    parser.add_argument('--list', action='store_true', help='List available tests')

    args = parser.parse_args()

    runner = TestRunner()

    print("IBKR Data Toolkit - Test Runner")
    print("=" * 50)

    # Handle different test modes
    if args.check:
        success = runner.check_test_environment()
        sys.exit(0 if success else 1)

    elif args.list:
        exit_code = runner.list_available_tests()

    elif args.unit:
        exit_code = runner.run_unit_tests()

    elif args.integration:
        exit_code = runner.run_integration_tests()

    elif args.smoke:
        exit_code = runner.run_smoke_tests()

    elif args.coverage:
        exit_code = runner.run_with_coverage()

    elif args.fast:
        exit_code = runner.run_fast_tests()

    elif args.parallel:
        exit_code = runner.run_parallel_tests()

    elif args.module:
        exit_code = runner.run_specific_module(args.module)

    elif args.report:
        exit_code = runner.generate_test_report()

    else:
        # Default: run all tests
        exit_code = runner.run_all_tests()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()