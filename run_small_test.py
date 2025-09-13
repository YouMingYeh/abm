#!/usr/bin/env python3
"""
Small-scale test before running full experiments
Tests 4 rule-based combinations and 1 LLM run
"""

import subprocess
import sys
import os

print("🧪 Small-scale Test Run")
print("="*50)

# Test 1: Quick rule-based parameter sweep (2x2 = 4 combinations)
print("\n1. Testing rule-based (4 combinations)...")
test_combos = [(0.3, 0.3), (0.3, 0.7), (0.7, 0.3), (0.7, 0.7)]

for i, (go, mask) in enumerate(test_combos, 1):
    print(f"   [{i}/4] go={go:.0%}, mask={mask:.0%}", end="")
    cmd = [
        sys.executable, "main.py",
        "--ablation-mode", "rule_based",
        "--go-out-prob", str(go),
        "--mask-prob", str(mask),
        "--hours", "168",  # 7 days
        "--output-dir", f"small_test/rule_{i}",
        "--seed", "42",
        "--no-clear"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode == 0:
        print(" ✅")
    else:
        print(" ❌")

# Test 2: Quick LLM run (if API key exists)
if os.getenv('GOOGLE_API_KEY'):
    print("\n2. Testing LLM-based (1 run)...")
    cmd = [
        sys.executable, "main.py",
        "--ablation-mode", "llm_with_reflection",
        "--policy-style", "advisory",
        "--hours", "24",  # Just 1 day to save API calls
        "--output-dir", "small_test/llm_test",
        "--seed", "42",
        "--sample-rate", "0.05",  # Only 5 agents use LLM
        "--no-clear"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode == 0:
        print("   ✅ LLM test successful")
    else:
        print("   ❌ LLM test failed")
else:
    print("\n2. Skipping LLM test (no API key)")

print("\n" + "="*50)
print("Test complete! Ready for full experiments.")