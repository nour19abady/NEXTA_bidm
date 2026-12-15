# Stage 5 — Final Outputs Guide

This is the Stage 5 Data Mining package only. The notebook is the executable implementation; `stage5_outputs/` contains synchronized saved results.

## Classification
- Selected model: **Gradient Boosting**.
- Best-F1 threshold: **0.68**.
- Precision **0.308**, Recall **0.453**, F1 **0.367**, ROC-AUC **0.796**, PR-AUC **0.310**.
- 5-fold training CV: ROC-AUC **0.792 ± 0.006**, PR-AUC **0.293 ± 0.007**.
- Future-period check: ROC-AUC **0.712**, PR-AUC **0.127**, Recall **0.363**, Precision **0.147** at threshold 0.50.

## Clustering
- Algorithm: **K-Means**, **3 clusters**, 1,218 sellers.
- Silhouette **0.265**; Davies-Bouldin **1.201**; Calinski-Harabasz **495.2**.
- Seller profiles and action list: `seller_segment_profile.csv`, `seller_segments.csv`, `problem_sellers_action_list.csv`.

## Main interpretation
- Late orders average 2.57/5 reviews vs 4.29/5 for on-time orders; bad-review rates are 54.1% vs 9.2%.
- The top 20% risk bands contain **58.6%** of late orders in the test set.
- Sellers are grouped into Problem sellers, Volume leaders, and Reliable performers.

## Re-run
Use `run_stage5.bat` on Windows or follow `README_REPRODUCIBILITY.txt`. Then run `validate_stage5_outputs.py --after-run`.
