"""
System Check - Verify SCMS DSS Project Setup

This script checks if your system is ready to run the DSS pipeline:
- Python version
- Required packages
- Project structure
- Data files

Run this before executing the pipeline to catch any issues early.
"""

import sys
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("  ⚠️  WARNING: Python 3.8+ recommended. You have Python {}.{}.{}".format(
            version.major, version.minor, version.micro))
        return False
    else:
        print("  ✓ Python version is compatible")
        return True


def check_packages():
    """Check if required packages are installed"""
    print("\nChecking required packages:")
    
    packages = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'matplotlib': 'matplotlib',
        'sklearn': 'scikit-learn',
        'streamlit': 'streamlit'
    }
    
    all_ok = True
    for import_name, package_name in packages.items():
        try:
            __import__(import_name)
            print(f"  ✓ {package_name} installed")
        except ImportError:
            print(f"  ✗ {package_name} NOT installed")
            all_ok = False
    
    if not all_ok:
        print("\n  Run: pip install -r requirements.txt")
    
    return all_ok


def check_project_structure():
    """Check if project structure is correct"""
    print("\nChecking project structure:")
    
    project_root = Path(__file__).resolve().parent
    
    required_paths = {
        'data/raw': 'Raw data directory',
        'data/processed': 'Processed data directory',
        'notebooks': 'Scripts directory',
        'app': 'Application directory',
        'run_pipeline.py': 'Pipeline runner script',
    }
    
    all_ok = True
    for path_str, description in required_paths.items():
        path = project_root / path_str
        if path.exists():
            print(f"  ✓ {description}: {path_str}")
        else:
            print(f"  ✗ {description} NOT FOUND: {path_str}")
            all_ok = False
    
    return all_ok


def check_scripts():
    """Check if Python scripts exist"""
    print("\nChecking pipeline scripts:")
    
    project_root = Path(__file__).resolve().parent
    scripts_dir = project_root / "notebooks"
    
    required_scripts = [
        '01_subsetting.py',
        '02_eda.py',
        '03_model.py',
        '04_dss_decision_logic.py'
    ]
    
    all_ok = True
    for script in required_scripts:
        script_path = scripts_dir / script
        if script_path.exists():
            print(f"  ✓ {script}")
        else:
            print(f"  ✗ {script} NOT FOUND")
            all_ok = False
    
    return all_ok


def check_data_files():
    """Check if data files exist"""
    print("\nChecking data files:")
    
    project_root = Path(__file__).resolve().parent
    raw_data = project_root / "data" / "raw" / "SCMS_Delivery_History_Dataset.csv"
    
    if raw_data.exists():
        size_mb = raw_data.stat().st_size / (1024 * 1024)
        print(f"  ✓ Raw data file exists ({size_mb:.2f} MB)")
        return True
    else:
        print(f"  ✗ Raw data file NOT FOUND: {raw_data}")
        print("     Download from: https://www.kaggle.com/datasets/divyeshardeshana/supply-chain-shipment-pricing-data")
        return False


def check_outputs():
    """Check if output files exist (optional)"""
    print("\nChecking generated outputs (optional):")
    
    project_root = Path(__file__).resolve().parent
    processed_dir = project_root / "data" / "processed"
    
    outputs = [
        'scms_subset_for_dss.csv',
        'scms_with_risk_scores.csv',
        'scms_dss_output.csv'
    ]
    
    found_count = 0
    for output in outputs:
        output_path = processed_dir / output
        if output_path.exists():
            print(f"  ✓ {output} exists")
            found_count += 1
        else:
            print(f"  - {output} not generated yet")
    
    if found_count == 0:
        print("\n  Note: Run 'python run_pipeline.py' to generate outputs")
    
    return True  # This is optional, so always return True


def main():
    print("=" * 80)
    print("SCMS DSS Project - System Check")
    print("=" * 80)
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", check_packages),
        ("Project Structure", check_project_structure),
        ("Pipeline Scripts", check_scripts),
        ("Data Files", check_data_files),
        ("Generated Outputs", check_outputs),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n  ⚠️  Error during {name} check: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 80)
    print("System Check Summary")
    print("=" * 80)
    
    all_passed = True
    for name, result in results[:-1]:  # Exclude outputs from required checks
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
        if not result and name != "Generated Outputs":
            all_passed = False
    
    print("=" * 80)
    
    if all_passed:
        print("\n✅ System check PASSED! You're ready to run the pipeline.")
        print("\nNext steps:")
        print("  1. Run: python run_pipeline.py")
        print("  2. Launch dashboard: streamlit run app/streamlit_app.py")
    else:
        print("\n❌ System check FAILED. Please fix the issues above before running the pipeline.")
        print("\nCommon fixes:")
        print("  - Install packages: pip install -r requirements.txt")
        print("  - Download raw data if missing")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
