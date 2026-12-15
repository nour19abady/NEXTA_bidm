@echo off
cd /d "%~dp0"
echo Installing required packages...
py -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Running Stage 5 notebook. This may take several minutes...
py -m jupyter nbconvert --to notebook --execute --inplace Stage5_DataMining.ipynb
if errorlevel 1 goto error
echo Checking generated outputs...
py validate_stage5_outputs.py --after-run
if errorlevel 1 goto error
echo Stage 5 completed successfully.
pause
exit /b 0
:error
echo Stage 5 did not complete. Check the error above.
pause
exit /b 1
