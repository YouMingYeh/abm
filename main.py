"""
ABM Epidemic Simulation - Main Entry Point

A modular agent-based model with epidemic transmission layer.
Demonstrates clean architecture and separation of concerns.
"""

import sys
import os
import argparse
import random
import numpy as np
# Load .env file if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import SimulationConfig, EpidemicConfig, VisualizationConfig, GovernmentConfig
from config.constants import LLM_PROVIDER
from simulation.simulation import ABMSimulation
from llm.interval_decision_maker import IntervalDecisionMaker


def get_llm_api_key():
    """Get the appropriate API key based on LLM_PROVIDER setting."""
    if LLM_PROVIDER == "openai":
        key = os.getenv('OPENAI_API_KEY')
        env_var = 'OPENAI_API_KEY'
    else:
        key = os.getenv('GOOGLE_API_KEY')
        env_var = 'GOOGLE_API_KEY'
    return key, env_var


def create_configs_from_args(args) -> tuple[SimulationConfig, EpidemicConfig, VisualizationConfig, GovernmentConfig]:
    """Create configuration objects from command line arguments"""
    
    # Simulation configuration
    sim_config = SimulationConfig(
        grid_size=args.grid,
        num_agents=args.agents,
        num_homes=args.homes,
        max_hours=args.hours,
        delay=args.delay
    )
    
    # Epidemic configuration
    epidemic_config = EpidemicConfig(
        enabled=not args.no_epidemic,
        initial_infected=args.initial_infected,
        initial_exposed=args.initial_exposed,
        base_transmission_rate=args.transmission_rate,
        household_transmission_rate=args.household_transmission_rate,
        asymptomatic_rate=args.asymptomatic_rate,
        isolation_compliance_rate=args.isolation_compliance
    )
    
    # Visualization configuration
    viz_config = VisualizationConfig(
        use_colors=not args.no_colors,
        clear_screen=not args.no_clear,
        legend_style=args.legend_style,
        show_progress=not args.no_progress,
        show_home_interactions=args.show_home_interactions
    )
    
    # Government configuration with experimental condition support
    experiment = getattr(args, 'experiment', 'baseline')
    
    # Override policy style if experiment is specified
    if experiment != 'baseline':
        policy_style = experiment  # Use experiment name as policy style
    else:
        policy_style = getattr(args, 'policy_style', 'informational')
    
    government_config = GovernmentConfig(
        policy_style=policy_style,
        use_semantic_outcomes=not getattr(args, 'no_semantic_outcomes', False)
    )
    
    return sim_config, epidemic_config, viz_config, government_config


def validate_arguments(args) -> bool:
    """Validate command line arguments"""
    errors = []

    if args.grid < 5:
        errors.append("Grid size must be at least 5")
    
    if args.agents > args.grid * args.grid:
        errors.append("Too many agents for grid size")
    
    if args.homes > args.grid * args.grid:
        errors.append("Too many homes for grid size")
    
    if args.agents < args.homes:
        errors.append(f"Number of agents ({args.agents}) must be at least equal to number of homes ({args.homes})")
    
    if args.initial_infected > args.agents:
        errors.append(f"Initial infected ({args.initial_infected}) cannot exceed total agents ({args.agents})")
    
    if not 0.0 <= args.transmission_rate <= 1.0:
        errors.append("Transmission rate must be between 0.0 and 1.0")
    
    if errors:
        print("❌ Validation Errors:")
        for error in errors:
            print(f"   • {error}")
        return False
    
    return True


def main():
    """Main application entry point with enhanced argument parsing"""
    parser = argparse.ArgumentParser(
        description='Modular Agent-Based Model with Epidemic Transmission Layer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                              # Default simulation with epidemic
  python main.py --experiment authoritative  # Run authoritative government experiment
  python main.py --experiment advisory       # Run advisory government experiment
  python main.py --experiment fear_based     # Run fear-based government experiment
  python main.py --grid 40 --agents 50 --homes 15 --hours 48
  python main.py --no-epidemic               # Disable epidemic simulation
  python main.py --policy-style informational # Use specific policy style
  python main.py --legend-style simple       # Use compact legend
  python main.py --no-colors --no-progress   # Plain text mode
  python main.py --report                    # Generate report only

Architecture:
  This simulation uses a modular design with clean separation of concerns:
  - models/: Core data structures (Agent, Position, Metrics)
  - epidemic/: Disease transmission engine
  - visualization/: Terminal rendering and display
  - simulation/: Main simulation controller
  - config/: Configuration management
  - llm/: AI-powered decision making with natural language processing

Research Features:
  - Semantic outcome feedback (human-like experience descriptions)
  - Multiple government communication styles for experimental conditions
  - Natural language agent decision-making (no exposed scoring systems)
  - Memory-driven agent behavior with qualitative reflections
  - Predefined experimental conditions for research studies
        """
    )
    
    # Core simulation parameters
    parser.add_argument('--grid', type=int, default=10,
                       help='Grid size (default: 10, reduced for higher contact density)')
    parser.add_argument('--agents', type=int, default=100,
                       help='Number of agents (default: 100)')
    parser.add_argument('--homes', type=int, default=20,
                       help='Number of homes (default: 20)')
    parser.add_argument('--hours', type=int, default=168,
                       help='Simulation duration in hours (default: 48)')
    parser.add_argument('--delay', type=float, default=0.05,
                       help='Delay between steps in seconds (default: 0.05)')
    
    # Epidemic parameters
    parser.add_argument('--no-epidemic', action='store_true',
                       help='Disable epidemic simulation')
    parser.add_argument('--initial-infected', type=int, default=0,
                       help='Number of initially infected agents (default: 0)')
    parser.add_argument('--initial-exposed', type=int, default=5,
                       help='Number of initially exposed agents (default: 5)')
    parser.add_argument('--transmission-rate', type=float, default=0.15,
                       help='Base transmission rate per contact outside (default: 0.15)')
    parser.add_argument('--household-transmission-rate', type=float, default=0.01,
                       help='Household transmission rate per hour (default: 0.01)')
    parser.add_argument('--asymptomatic-rate', type=float, default=0.3,
                       help='Fraction of infected who are asymptomatic (default: 0.3)')
    parser.add_argument('--isolation-compliance', type=float, default=0.7,
                       help='Fraction of symptomatic who self-isolate (default: 0.7)')
    
    # Visualization parameters
    parser.add_argument('--no-colors', action='store_true',
                       help='Disable color output')
    parser.add_argument('--no-clear', action='store_true',
                       help='Disable screen clearing between updates')
    parser.add_argument('--legend-style', choices=['simple', 'detailed', 'minimal'], default='detailed',
                       help='Legend style: simple (compact), detailed (comprehensive), or minimal (grid only)')
    parser.add_argument('--no-progress', action='store_true',
                       help='Hide progress indicators')
    parser.add_argument('--show-home-interactions', action='store_true',
                       help='Show home interactions in addition to outside interactions')
    
    # Execution modes
    parser.add_argument('--report', action='store_true',
                       help='Generate report instead of real-time simulation')
    parser.add_argument('--dry-run', action='store_true',
                       help='Mock LLM calls for testing (no API calls, detailed logging)')
    
    # Experimental parameters
    parser.add_argument('--experiment', choices=['baseline', 'informational', 'authoritative', 'advisory', 'fear_based'], 
                       default='baseline',
                       help='Run predefined experimental condition (default: baseline)')
    parser.add_argument('--policy-style', choices=['authoritative', 'advisory', 'fear_based', 'informational'], 
                       default='informational',
                       help='Government communication style (default: informational)')
    parser.add_argument('--no-semantic-outcomes', action='store_true',
                       help='Disable semantic outcome descriptions (use numerical scores)')
    
    # Output and reproducibility parameters
    parser.add_argument('--output-dir', type=str, default='results',
                       help='Output directory for results (default: results)')
    parser.add_argument('--seed', type=int, default=None,
                       help='Random seed for reproducibility (default: None)')
    parser.add_argument('--sample-rate', type=float, default=0.1,
                       help='Fraction of agents to use LLM (0.0-1.0, default: 0.1)')
    
    # Rule-based parameters for experiments
    parser.add_argument('--go-out-prob', type=float, default=0.6,
                       help='Probability of going out for rule-based (0.0-1.0, default: 0.6)')
    parser.add_argument('--mask-prob', type=float, default=0.3,
                       help='Probability of wearing mask for rule-based (0.0-1.0, default: 0.3)')
    parser.add_argument('--sampling-interval', type=int, default=5,
                       help='Days between full LLM sampling (default: 5, means Day 0, 5, 10, ...)')
    
    # Ablation study support
    parser.add_argument('--ablation-mode', choices=['rule_based', 'llm_with_reflection'],
                       default=None,
                       help='Run specific ablation condition (for ablation study)')
    
    args = parser.parse_args()
    
    # Create output directory if it doesn't exist
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Validate critical parameters
    if args.grid <= 0:
        parser.error("Grid size must be positive")
    if args.agents <= 0:
        parser.error("Number of agents must be positive")
    if args.homes <= 0:
        parser.error("Number of homes must be positive")
    if args.hours <= 0:
        parser.error("Simulation hours must be positive")
    if args.initial_infected < 0:
        parser.error("Initial infected count cannot be negative")
    if args.initial_exposed < 0:
        parser.error("Initial exposed count cannot be negative")
    if args.initial_infected + args.initial_exposed > args.agents:
        parser.error("Initial infected + exposed cannot exceed total agents")
    if args.transmission_rate < 0 or args.transmission_rate > 1:
        parser.error("Transmission rate must be between 0 and 1")
    if args.homes > args.agents:
        parser.error("Number of homes cannot exceed number of agents")
    
    # Set random seed if provided
    if args.seed is not None:
        random.seed(args.seed)
        np.random.seed(args.seed)
        print(f"🎲 Random seed set to: {args.seed}")
    
    # Validate arguments
    if not validate_arguments(args):
        return 1
    
    # Create configurations
    sim_config, epidemic_config, viz_config, government_config = create_configs_from_args(args)
    
    # Create and run simulation
    try:
        # Initialize Decision Maker based on ablation mode or default
        llm_decision_maker = None

        # DRY RUN MODE - Mock LLM for testing
        if args.dry_run:
            from llm.mock_decision_maker import create_mock_decision_maker
            llm_decision_maker = create_mock_decision_maker(
                sampling_interval=args.sampling_interval,
                enable_reflection=True,
                random_seed=args.seed
            )
            print(f"🧪 Dry run mode will show detailed timing logs")

        elif args.ablation_mode:
            # Ablation study mode - use specific decision maker
            print(f"🧪 Ablation Mode: {args.ablation_mode}")
            
            if args.ablation_mode == 'rule_based':
                from llm.rule_based_decision_maker import RuleBasedDecisionMaker
                llm_decision_maker = RuleBasedDecisionMaker(
                    go_out_prob=args.go_out_prob,
                    mask_prob=args.mask_prob
                )
                print(f"🤖 Decision Making: Rule-based (fixed probabilities)")
                    
            elif args.ablation_mode == 'llm_with_reflection':
                api_key, env_var = get_llm_api_key()
                if api_key:
                    sample_size = int(args.agents * args.sample_rate)
                    llm_decision_maker = IntervalDecisionMaker(
                        api_key=api_key,
                        sample_size=sample_size,
                        enable_reflection=True,
                        go_out_prob=args.go_out_prob,
                        mask_prob=args.mask_prob,
                        random_seed=args.seed,
                        sampling_interval=args.sampling_interval
                    )
                    print(f"🤖 Decision Making: LLM with reflection (ALL {args.agents} agents every {args.sampling_interval} days)")
                else:
                    print(f"❌ LLM conditions require {env_var}")
                    return 1
        else:
            # Default mode - original behavior
            api_key, env_var = get_llm_api_key()

            # DEBUG: Check API key status
            print(f"🔍 LLM Provider: {LLM_PROVIDER.upper()}")
            print(f"🔍 API Key ({env_var}): {'Found' if api_key else 'Not set'}")

            if api_key:
                try:
                    # Use IntervalDecisionMaker with sampling interval strategy
                    sample_size = int(args.agents * args.sample_rate)  # Legacy parameter
                    llm_decision_maker = IntervalDecisionMaker(
                        api_key=api_key,
                        sample_size=sample_size,
                        go_out_prob=args.go_out_prob,
                        mask_prob=args.mask_prob,
                        random_seed=args.seed,
                        sampling_interval=args.sampling_interval
                    )
                    print(f"🤖 LLM Decision Making: ✅ Enabled (ALL {args.agents} agents every {args.sampling_interval} days)")
                except Exception as e:
                    print(f"⚠️  LLM Decision Making: ❌ Failed to initialize ({e})")
                    print("   Falling back to simple rule-based decisions")
            else:
                print("🤖 LLM Decision Making: ❌ Disabled (no API key)")
                print(f"   Set {env_var} environment variable to enable LLM decisions")
        
        simulation = ABMSimulation(sim_config, epidemic_config, viz_config, llm_decision_maker, government_config, args.output_dir)
        
        # Display experimental condition information
        if government_config.policy_style != 'informational':
            print(f"🧪 Experimental Condition: {government_config.policy_style.upper()}")
            print(f"   Government will use {government_config.policy_style} communication style")
        
        if government_config.use_semantic_outcomes:
            print("📝 Semantic Outcomes: ✅ Enabled (human-like descriptions)")
        else:
            print("📝 Semantic Outcomes: ❌ Disabled (numerical scores)")
            
        print("💾 Data Recording: ✅ Enabled")
        print("   • Agent memories (CSV)")
        if epidemic_config.enabled:
            print("   • Epidemic dynamics (SEIRD time series)")
            print("   • Transmission events")
            print("   • Daily behavior metrics (go out/mask/isolate rates)")
            print("   • Epidemic summary statistics")
            print("   • Epidemic curve visualization (if matplotlib available)")
        
        import io
        from contextlib import redirect_stdout

        if args.report:
            # Capture printed report content and save to file
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                simulation.generate_report(hours=args.hours)
            report_content = buffer.getvalue()
            report_path = os.path.join(args.output_dir, "simulation_report.txt")
            with open(report_path, "w") as f:
                f.write(report_content)
            print(f"\n📝 Report saved to: {report_path}")
        else:
            simulation.run_simulation()
            
    except Exception as e:
        print(f"❌ Simulation error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
