import os
import shutil
import subprocess

POLICY_STYLES = ["informational", "authoritative", "advisory", "fear_based"]
SIM_HOURS = 28 * 24  # 28 days (4 weeks)
REPORT_FILENAME = "simulation_report.txt"
RESULTS_DIR = "results"
SUMMARY_REPORT = os.path.join(RESULTS_DIR, "summary_report.md")


def run_simulation(policy_style):
    print(f"\n=== Running simulation for policy style: {policy_style} ===")
    cmd = [
        "python", "main.py",
        "--policy-style", policy_style,
        "--hours", str(SIM_HOURS),
        "--report"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    # Show simulation output for visibility
    print(result.stdout)
    if result.returncode != 0:
        print(f"Error running simulation for {policy_style}:\n{result.stderr}")
        return False
    return True


def save_report(policy_style):
    policy_dir = os.path.join(RESULTS_DIR, policy_style)
    os.makedirs(policy_dir, exist_ok=True)
    src = REPORT_FILENAME
    dst = os.path.join(policy_dir, REPORT_FILENAME)
    if os.path.exists(src):
        shutil.move(src, dst)
        print(f"Saved report to {dst}")
    else:
        print(f"Report file {src} not found for {policy_style}!")

def aggregate_reports():
    print("\n=== Aggregating reports ===")
    with open(SUMMARY_REPORT, "w") as summary:
        summary.write("# ABM Epidemic Simulation: Policy Style Comparison\n\n")
        for policy in POLICY_STYLES:
            policy_dir = os.path.join(RESULTS_DIR, policy)
            report_path = os.path.join(policy_dir, REPORT_FILENAME)
            summary.write(f"## Policy Style: {policy.capitalize()}\n\n")
            if os.path.exists(report_path):
                with open(report_path, "r") as f:
                    content = f.read()
                summary.write(content + "\n\n")
            else:
                summary.write("Report not found.\n\n")
        summary.write("---\n")
        summary.write("**End of comparison.**\n")
    print(f"Summary report generated at {SUMMARY_REPORT}")

def main():
    for policy in POLICY_STYLES:
        success = run_simulation(policy)
        if success:
            save_report(policy)
    aggregate_reports()
    print("\nAll done! Review the summary report in results/summary_report.md.")

if __name__ == "__main__":
    main() 