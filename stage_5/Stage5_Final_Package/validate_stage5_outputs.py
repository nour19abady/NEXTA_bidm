from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "stage5_outputs"

# Files included in the supplied submission snapshot.
SNAPSHOT_REQUIRED = [
    "01_target_overview.png", "02_classification_curves.png",
    "03_feature_importance.png", "04_risk_bands.png",
    "05_seller_feature_distributions.png", "06_kmeans_k_selection.png",
    "07_seller_segments.png", "classification_metrics_default_threshold.csv",
    "classification_metrics_best_model.csv", "classification_time_based_check.csv",
    "clustering_algorithm_comparison.csv", "feature_importance.csv",
    "hotspots_categories.csv", "hotspots_states.csv", "kmeans_k_selection.csv",
    "late_orders_by_segment.csv", "problem_sellers_action_list.csv",
    "risk_bands.csv", "seller_segment_profile.csv", "seller_segments.csv",
    "stage5_summary.json", "output_manifest.csv", "fact_orderitems.csv",
]

# Additional artifacts created by a complete notebook execution.
RUNTIME_REQUIRED = [
    "hypothesis_check.csv", "classification_cv_stability.csv",
    "order_risk_scores.csv", "best_model_gradient_boosting.joblib",
]

required = SNAPSHOT_REQUIRED + (RUNTIME_REQUIRED if "--after-run" in sys.argv else [])
missing = [name for name in required if not (OUT / name).is_file()]
print(f"Output folder: {OUT}")
print(f"Validation mode: {'complete notebook run' if '--after-run' in sys.argv else 'included submission snapshot'}")
if missing:
    print("MISSING:")
    for name in missing:
        print(f" - {name}")
    sys.exit(1)

summary = json.loads((OUT / "stage5_summary.json").read_text(encoding="utf-8"))
assert summary.get("scope", {}).get("orders") == 96203, "Unexpected order population in summary"
assert summary.get("classification", {}).get("best_model") == "Gradient Boosting", "Unexpected selected model"
assert summary.get("clustering", {}).get("algorithm") == "K-Means", "Unexpected clustering algorithm"
assert summary.get("clustering", {}).get("k") == 3, "Unexpected cluster count"

print("PASS: all files required for this validation mode exist.")
print("Orders:", summary["scope"]["orders"])
print("Best model:", summary["classification"]["best_model"])
print("Clustering:", summary["clustering"]["algorithm"], "(k =", summary["clustering"]["k"], ")")
if "--after-run" not in sys.argv:
    absent = [name for name in RUNTIME_REQUIRED if not (OUT / name).is_file()]
    if absent:
        print("NOTE: the following files are generated when the notebook is run fully:")
        for name in absent:
            print(f" - {name}")
