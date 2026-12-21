#!/bin/bash
# Links the trained models into models/ without copying them.
# Usage, from the repository root:  bash scripts/link_models.sh /path/to/Data
set -e
DATA="${1:-../Data}"
if [ ! -d "$DATA/processed" ]; then
    echo "No processed/ folder in $DATA. Pass the path to your data folder."
    exit 1
fi
DATA="$(cd "$DATA" && pwd)"
mkdir -p models samples/private

ln -sfn "$DATA/processed/transformer_full/final_model" models/practice_model
ln -sfn "$DATA/processed/transformer_ec/final_model" models/dark_pattern_model
ln -sfn "$DATA/processed/final_model_opp115.joblib" models/baseline_opp115.joblib

# real policies used for testing are copied into samples/private, which Git ignores
for f in meta youtube x; do
    if [ -f "$DATA/demo_policies/$f.txt" ]; then
        cp "$DATA/demo_policies/$f.txt" samples/private/
    fi
done

ls -l models
ls samples/private
