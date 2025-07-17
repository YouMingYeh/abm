#!/usr/bin/env python3
"""
Quick demo analysis for immediate results and professor communication
"""

import subprocess
import os
import sys

def run_quick_demo():
    """Run a very quick demo to get immediate results"""
    
    print("🚀 Quick Demo Analysis (Budget: ~$2-3)")
    print("="*50)
    
    # Ultra-minimal settings for immediate results
    policies = ["informational", "authoritative"]  # Just 2 policies
    
    for i, policy in enumerate(policies, 1):
        print(f"\n📊 Running {policy} policy ({i}/{len(policies)})...")
        
        cmd = [
            "python", "main.py",
            "--policy-style", policy,
            "--agents", "30",        # Only 30 agents
            "--grid", "15",          # Smaller grid
            "--homes", "8",          # Fewer homes
            "--hours", str(3*24),    # Only 3 days
            "--report"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                print(f"   ✅ {policy} completed successfully")
                
                # Quick analysis of the report
                if os.path.exists("simulation_report.txt"):
                    with open("simulation_report.txt", "r") as f:
                        content = f.read()
                        
                    # Extract key metrics
                    if "Go Out Rate" in content:
                        lines = content.split('\n')
                        for line in lines:
                            if "Go Out Rate" in line or "Final" in line:
                                print(f"   📈 {line.strip()}")
                    
                    # Save report with policy name
                    os.rename("simulation_report.txt", f"demo_{policy}_report.txt")
                    
            else:
                print(f"   ❌ {policy} failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            print(f"   ⏱️ {policy} timed out (>5 min)")
    
    print(f"\n✅ Quick demo complete!")
    print(f"📋 Reports saved: demo_informational_report.txt, demo_authoritative_report.txt")
    print(f"💰 Estimated cost: ~$2-3 USD")

if __name__ == "__main__":
    # Change to virtual environment
    venv_python = "./abm_env/bin/python"
    if os.path.exists(venv_python):
        import subprocess
        subprocess.run([venv_python, __file__])
    else:
        run_quick_demo()