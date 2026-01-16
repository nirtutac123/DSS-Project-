"""
Main Pipeline Runner for SCMS DSS Project

This script executes all stages of the DSS pipeline in sequence:
    1. Data Subsetting (01_subsetting.py)
    2. Exploratory Data Analysis (02_eda.py)
    3. Machine Learning Model (03_model.py)
    4. DSS Decision Logic (04_dss_decision_logic.py)

Usage:
    python run_pipeline.py              # Run all stages
    python run_pipeline.py --stage 1    # Run only stage 1
    python run_pipeline.py --stage 1-3  # Run stages 1 through 3

After running this pipeline, use the Streamlit app to visualize results:
    streamlit run app/streamlit_app.py
"""

import sys
import argparse
from pathlib import Path


def run_stage(stage_num: int, scripts_dir: Path):
    """Run a specific stage of the pipeline"""
    
    stage_scripts = {
        1: "01_subsetting.py",
        2: "02_eda.py",
        3: "03_model.py",
        4: "04_dss_decision_logic.py"
    }
    
    if stage_num not in stage_scripts:
        print(f"ERROR: Invalid stage number {stage_num}")
        return False
    
    script_path = scripts_dir / stage_scripts[stage_num]
    
    if not script_path.exists():
        print(f"ERROR: Script not found: {script_path}")
        return False
    
    print(f"\n{'='*80}")
    print(f"Running Stage {stage_num}: {stage_scripts[stage_num]}")
    print(f"{'='*80}\n")
    
    # Import and run the script's main function
    try:
        # Add scripts directory to path
        if str(scripts_dir) not in sys.path:
            sys.path.insert(0, str(scripts_dir))
        
        # Import the module
        module_name = stage_scripts[stage_num].replace('.py', '')
        module = __import__(module_name)
        
        # Run the main function
        module.main()
        
        print(f"\n✓ Stage {stage_num} completed successfully\n")
        return True
        
    except Exception as e:
        print(f"\n✗ Stage {stage_num} failed with error:")
        print(f"  {type(e).__name__}: {e}\n")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Run SCMS DSS pipeline stages",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_pipeline.py              # Run all stages (1-4)
  python run_pipeline.py --stage 1    # Run only stage 1
  python run_pipeline.py --stage 2-4  # Run stages 2, 3, and 4
  python run_pipeline.py --skip-eda   # Run all stages except EDA (stage 2)
        """
    )
    
    parser.add_argument(
        '--stage',
        type=str,
        default='1-4',
        help='Stage(s) to run: single number (e.g., "3") or range (e.g., "1-3"). Default: "1-4"'
    )
    
    parser.add_argument(
        '--skip-eda',
        action='store_true',
        help='Skip the EDA stage (stage 2) - useful for quick pipeline runs'
    )
    
    args = parser.parse_args()
    
    # Determine project root and scripts directory
    PROJECT_ROOT = Path(__file__).resolve().parent
    SCRIPTS_DIR = PROJECT_ROOT / "notebooks"
    
    # Parse stage argument
    if '-' in args.stage:
        start, end = args.stage.split('-')
        stages = list(range(int(start), int(end) + 1))
    else:
        stages = [int(args.stage)]
    
    # Remove stage 2 if skip-eda is set
    if args.skip_eda and 2 in stages:
        stages.remove(2)
        print("INFO: Skipping EDA stage (stage 2) as requested\n")
    
    print("=" * 80)
    print("SCMS DSS Pipeline Runner")
    print("=" * 80)
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Scripts directory: {SCRIPTS_DIR}")
    print(f"Stages to run: {stages}")
    print("=" * 80)
    
    # Run each stage
    results = {}
    for stage_num in stages:
        success = run_stage(stage_num, SCRIPTS_DIR)
        results[stage_num] = success
        
        if not success:
            print(f"\n{'='*80}")
            print("PIPELINE STOPPED: Stage {stage_num} failed")
            print(f"{'='*80}\n")
            sys.exit(1)
    
    # Print summary
    print("\n" + "=" * 80)
    print("PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 80)
    print("\nStage Summary:")
    for stage_num, success in results.items():
        status = "✓ SUCCESS" if success else "✗ FAILED"
        print(f"  Stage {stage_num}: {status}")
    
    print("\n" + "=" * 80)
    print("Next Steps:")
    print("=" * 80)
    print("1. Review the generated outputs in: data/processed/")
    print("2. Launch the Streamlit dashboard:")
    print("   streamlit run app/streamlit_app.py")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
