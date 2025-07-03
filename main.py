"""
ABM Epidemic Simulation - Main Entry Point

A modular agent-based model with epidemic transmission layer.
Demonstrates clean architecture and separation of concerns.
"""

import sys
import os
import argparse
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import SimulationConfig, EpidemicConfig, VisualizationConfig
from simulation.simulation import ABMSimulation
from llm.decision_maker import LLMDecisionMaker


def create_configs_from_args(args) -> tuple[SimulationConfig, EpidemicConfig, VisualizationConfig]:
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
        base_transmission_rate=args.transmission_rate
    )
    
    # Visualization configuration
    viz_config = VisualizationConfig(
        use_colors=not args.no_colors,
        clear_screen=not args.no_clear,
        legend_style=args.legend_style,
        show_progress=not args.no_progress,
        show_home_interactions=args.show_home_interactions
    )
    
    return sim_config, epidemic_config, viz_config


def validate_arguments(args) -> bool:
    """Validate command line arguments"""
    errors = []
    
    if args.grid < 10:
        errors.append("Grid size must be at least 10")
    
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
  python main.py --grid 40 --agents 50 --homes 15 --hours 48
  python main.py --no-epidemic               # Disable epidemic simulation
  python main.py --initial-infected 5 --transmission-rate 0.15
  python main.py --legend-style simple       # Use compact legend
  python main.py --no-colors --no-progress   # Plain text mode
  python main.py --no-clear                  # Don't clear screen between updates
  python main.py --report                    # Generate report only

Architecture:
  This simulation uses a modular design with clean separation of concerns:
  - models/: Core data structures (Agent, Position, Metrics)
  - epidemic/: Disease transmission engine
  - visualization/: Terminal rendering and display
  - simulation/: Main simulation controller
  - config/: Configuration management
        """
    )
    
    # Core simulation parameters
    parser.add_argument('--grid', type=int, default=25,
                       help='Grid size (default: 25)')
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
    parser.add_argument('--initial-infected', type=int, default=3,
                       help='Number of initially infected agents (default: 3)')
    parser.add_argument('--transmission-rate', type=float, default=0.20,
                       help='Base transmission rate (default: 0.20)')
    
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
    
    args = parser.parse_args()
    
    # Validate arguments
    if not validate_arguments(args):
        return 1
    
    # Create configurations
    sim_config, epidemic_config, viz_config = create_configs_from_args(args)
    
    # Create and run simulation
    try:
        # Initialize LLM Decision Maker (optional)
        llm_decision_maker = None
        api_key = os.getenv('GOOGLE_API_KEY', 'YOUR_API_KEY_HERE')  # Replace with your actual API key
        
        if api_key and api_key != 'YOUR_API_KEY_HERE':
            try:
                llm_decision_maker = LLMDecisionMaker(api_key=api_key)
                print("🤖 LLM Decision Making: ✅ Enabled")
            except Exception as e:
                print(f"⚠️  LLM Decision Making: ❌ Failed to initialize ({e})")
                print("   Falling back to simple rule-based decisions")
        else:
            print("🤖 LLM Decision Making: ❌ Disabled (no API key)")
            print("   Set GOOGLE_API_KEY environment variable to enable LLM decisions")
        
        simulation = ABMSimulation(sim_config, epidemic_config, viz_config, llm_decision_maker)
        
        if args.report:
            simulation.generate_report(hours=24)
        else:
            simulation.run_simulation()
            
    except Exception as e:
        print(f"❌ Simulation error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
