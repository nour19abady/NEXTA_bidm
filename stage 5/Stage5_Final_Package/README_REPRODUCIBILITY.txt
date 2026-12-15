STAGE 5 — REPRODUCIBILITY & FINAL OUTPUTS

CONTENTS
- Stage5_DataMining.ipynb: full EDA, classification, clustering, evaluation and output-generation notebook.
- olist_dw.sqlite: Stage 2 data warehouse database required by the notebook.
- stage5_outputs/: saved CSV tables, figures and summary snapshot.
- Stage 5 Report Data Mining.docx: written report.
- requirements.txt: Python packages.
- run_stage5.bat: Windows one-click execution after Python is installed.
- validate_stage5_outputs.py: checks that expected output files were created.

REPRODUCIBLE RUN (WINDOWS)
1. Install Python 3.10 or newer and make sure the Python launcher (py) is available.
2. Extract this complete folder; do not separate the notebook from olist_dw.sqlite.
3. Open Command Prompt inside this folder.
4. Run: py -m pip install -r requirements.txt
5. Run: py -m jupyter nbconvert --to notebook --execute --inplace Stage5_DataMining.ipynb
   This executes all cells from top to bottom. It may take several minutes depending on the laptop.
6. Run: py validate_stage5_outputs.py
7. The notebook writes regenerated files to stage5_outputs/. The generated model file is also saved there.

IMPORTANT REPRODUCIBILITY NOTES
- Random seed: 42.
- Input: olist_dw.sqlite, copied from Stage 2.
- Notebook and database must remain in the same folder.
- The notebook has assertions comparing the Stage 5 population and key KPIs with Stage 2.
- Do not edit the saved CSVs manually after execution; regenerate them by running the notebook.
- The output files currently included are the submitted output snapshot. The notebook is the source of truth for regenerating all artifacts. The included CSV/PNG files are the saved submission snapshot. The notebook also generates four additional runtime artifacts (hypothesis_check.csv, classification_cv_stability.csv, order_risk_scores.csv, and best_model_gradient_boosting.joblib) when executed fully. Some saved notebook cell displays may be from an earlier run; rerunning all cells refreshes the output files and displayed results together. The batch file validates these additional artifacts after execution.
