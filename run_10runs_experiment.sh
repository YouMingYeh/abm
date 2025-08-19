#!/bin/bash

# Run 10 runs per policy experiment for statistical significance
# Total: 4 policies × 10 runs = 40 simulations

echo "🧪 Starting 10-run experiment for statistical significance"
echo "================================================"
echo "Policies: informational, authoritative, advisory, fear_based"
echo "Runs per policy: 10"
echo "Simulation duration: 30 days (720 hours)"
echo "Sample rate: 10%"
echo ""

# Activate virtual environment
source abm_env/bin/activate

# Check if GOOGLE_API_KEY is set
if [ -z "$GOOGLE_API_KEY" ]; then
    echo "⚠️  Warning: GOOGLE_API_KEY not set"
    echo "Please set it or the simulation will run without LLM features"
    exit 1
fi

# Create timestamp for output directory
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_DIR="results_10runs_${TIMESTAMP}"

echo "Output directory: $OUTPUT_DIR"
echo ""
echo "Estimated cost: $20-30"
echo "Estimated time: 3-4 hours with 4 parallel workers"
echo ""
read -p "Continue? (y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 1
fi

# Run the experiment
python3 run_experiment_parallel.py \
    --runs 10 \
    --days 30 \
    --sample-rate 0.1 \
    --workers 4 \
    --output-dir "$OUTPUT_DIR"

echo ""
echo "✅ Experiment complete!"
echo "Results saved to: $OUTPUT_DIR/"