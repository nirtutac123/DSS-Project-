@echo off
REM ============================================================================
REM SCMS DSS Project - Demo Script for Windows
REM ============================================================================
REM
REM This batch script helps you run the DSS pipeline and dashboard easily.
REM Simply double-click this file or run it from command prompt.
REM
REM ============================================================================

echo.
echo ============================================================================
echo SCMS DSS Project - Demo Launcher
echo ============================================================================
echo.

REM Check if we're in the correct directory
if not exist "run_pipeline.py" (
    echo ERROR: run_pipeline.py not found!
    echo Please run this script from the project root directory.
    echo.
    pause
    exit /b 1
)

echo What would you like to do?
echo.
echo 1. Install dependencies (first time setup)
echo 2. Run complete pipeline (all stages)
echo 3. Run pipeline (skip EDA for faster execution)
echo 4. Launch Streamlit dashboard only
echo 5. Run pipeline AND launch dashboard
echo 6. Clean generated outputs (start fresh)
echo 7. Exit
echo.

set /p choice="Enter your choice (1-7): "

if "%choice%"=="1" goto install
if "%choice%"=="2" goto pipeline
if "%choice%"=="3" goto pipeline_skip_eda
if "%choice%"=="4" goto dashboard
if "%choice%"=="5" goto pipeline_and_dashboard
if "%choice%"=="6" goto clean
if "%choice%"=="7" goto end

echo Invalid choice. Please try again.
pause
exit /b 1

:install
echo.
echo ============================================================================
echo Installing dependencies...
echo ============================================================================
echo.
pip install -r requirements.txt
echo.
echo Installation complete!
echo.
pause
goto end

:pipeline
echo.
echo ============================================================================
echo Running complete pipeline (all stages)...
echo ============================================================================
echo.
python run_pipeline.py
echo.
echo Pipeline execution complete!
echo.
pause
goto end

:pipeline_skip_eda
echo.
echo ============================================================================
echo Running pipeline (skipping EDA for speed)...
echo ============================================================================
echo.
python run_pipeline.py --skip-eda
echo.
echo Pipeline execution complete!
echo.
pause
goto end

:dashboard
echo.
echo ============================================================================
echo Launching Streamlit dashboard...
echo ============================================================================
echo.
echo The dashboard will open in your browser at http://localhost:8501
echo Press Ctrl+C to stop the dashboard server.
echo.
streamlit run app/streamlit_app.py
goto end

:pipeline_and_dashboard
echo.
echo ============================================================================
echo Running pipeline and launching dashboard...
echo ============================================================================
echo.
python run_pipeline.py --skip-eda
if errorlevel 1 (
    echo.
    echo ERROR: Pipeline failed. Dashboard will not be launched.
    echo.
    pause
    goto end
)
echo.
echo Pipeline complete! Launching dashboard...
echo The dashboard will open in your browser at http://localhost:8501
echo Press Ctrl+C to stop the dashboard server.
echo.
streamlit run app/streamlit_app.py
goto end

:clean
echo.
echo ============================================================================
echo Cleaning generated outputs...
echo ============================================================================
echo.
if exist "data\processed\scms_subset_for_dss.csv" del "data\processed\scms_subset_for_dss.csv"
if exist "data\processed\scms_with_risk_scores.csv" del "data\processed\scms_with_risk_scores.csv"
if exist "data\processed\scms_dss_output.csv" del "data\processed\scms_dss_output.csv"
if exist "data\processed\*.png" del "data\processed\*.png"
echo.
echo Cleanup complete! Generated files removed.
echo Run option 2 or 3 to regenerate outputs.
echo.
pause
goto end

:end
echo.
echo ============================================================================
echo Thank you for using SCMS DSS Project!
echo ============================================================================
echo.
