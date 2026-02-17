#!/usr/bin/env python3
"""Main entry point for the Cybersecurity AI Supervisor."""

import os
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agent.graph import run_security_assessment, create_simple_graph_visualization
from src.utils.logging import AssessmentLogger


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Cybersecurity AI Supervisor - Automated Security Assessment"
    )

    parser.add_argument(
        "--target",
        type=str,
        default="http://localhost:3000",
        help="Target URL or system to assess (default: http://localhost:3000)",
    )

    parser.add_argument(
        "--max-iterations",
        type=int,
        default=20,
        help="Maximum iterations for the assessment (default: 20)",
    )

    parser.add_argument(
        "--token-budget",
        type=int,
        default=4096,
        help="Token budget for the assessment (default: 4096)",
    )

    parser.add_argument(
        "--model",
        type=str,
        default="gpt-4o-mini",
        help="OpenAI model to use (default: gpt-4o-mini)",
    )

    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )

    parser.add_argument(
        "--no-langfuse",
        action="store_true",
        help="Disable Langfuse tracing",
    )

    parser.add_argument(
        "--show-graph",
        action="store_true",
        help="Show the graph structure and exit",
    )

    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a demo assessment with predefined target",
    )

    return parser.parse_args()


def load_environment():
    """Load environment variables from .env file."""
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        print(f"Loaded environment from {env_file}")
    else:
        print(f"No .env file found at {env_file}")
        print("Using environment variables or defaults")

    # Check for required environment variables
    if not os.getenv("OPENAI_API_KEY"):
        print("\nERROR: OPENAI_API_KEY not set!")
        print("Please set it in your environment or create a .env file")
        print("You can copy .env.example to .env and fill in your API key")
        sys.exit(1)


def run_demo_assessment():
    """Run a demonstration assessment."""
    print("\n" + "=" * 60)
    print("RUNNING DEMO ASSESSMENT")
    print("=" * 60)

    # Demo objective
    objective = """
    Perform a basic security assessment of a simulated web application at http://demo.example.com.
    Focus on:
    1. Reconnaissance (subdomain enumeration, port scanning)
    2. Web application testing (header analysis, basic vulnerability checks)
    3. Report any security findings

    This is a SIMULATION - all tools will return mock data.
    """

    print(f"\nObjective: {objective}\n")

    # Create logger
    logger = AssessmentLogger(log_level="INFO")

    # Configuration
    config = {
        "max_iterations": 10,
        "token_budget": 4096,
        "model_name": "gpt-4o-mini",
    }

    # Log start
    logger.start_assessment(objective, config)

    try:
        # Run the assessment
        print("\nStarting assessment... This may take a few minutes.\n")
        final_state = run_security_assessment(
            objective=objective,
            max_iterations=config["max_iterations"],
            use_langfuse=False,
        )

        # Log end
        logger.end_assessment(final_state)

        # Print final report
        if final_state.get("final_report"):
            print("\n" + final_state["final_report"])
        else:
            print("\nNo final report generated")

        # Save report to file
        report_file = Path("assessment_report.txt")
        with open(report_file, "w") as f:
            f.write(final_state.get("final_report", "No report generated"))
        print(f"\nReport saved to: {report_file}")

    except Exception as e:
        logger.error(f"Assessment failed: {e}")
        print(f"\nERROR: Assessment failed - {e}")
        return 1

    return 0


def main():
    """Main execution function."""
    args = parse_arguments()

    # Show graph structure if requested
    if args.show_graph:
        print(create_simple_graph_visualization())
        return 0

    # Load environment variables
    load_environment()

    # Run demo if requested
    if args.demo:
        return run_demo_assessment()

    # Create logger
    logger = AssessmentLogger(log_level=args.log_level)

    # Create objective
    objective = f"""
    Perform a comprehensive security assessment of the target: {args.target}

    Execute the following phases:
    1. Reconnaissance: Enumerate subdomains, scan ports, analyze headers
    2. Vulnerability Discovery: Test for common web vulnerabilities (SQLi, XSS, etc.)
    3. Risk Assessment: Categorize and prioritize findings
    4. Reporting: Generate detailed findings with remediation recommendations

    Note: This uses simulated tools that return mock data for safety.
    """

    # Configuration
    config = {
        "max_iterations": args.max_iterations,
        "token_budget": args.token_budget,
        "model_name": args.model,
    }

    # Set model in environment for OpenAI
    os.environ["MODEL_NAME"] = args.model

    # Log assessment start
    logger.start_assessment(objective, config)

    print("\n" + "=" * 60)
    print("CYBERSECURITY AI SUPERVISOR")
    print("=" * 60)
    print(f"\nTarget: {args.target}")
    print(f"Max Iterations: {args.max_iterations}")
    print(f"Token Budget: {args.token_budget}")
    print(f"Model: {args.model}")
    print(f"Langfuse Tracing: {'Disabled' if args.no_langfuse else 'Enabled'}")
    print("\n" + "=" * 60)

    try:
        # Run the assessment
        print("\nStarting security assessment...")
        print("This may take several minutes depending on the complexity.\n")

        final_state = run_security_assessment(
            objective=objective,
            max_iterations=args.max_iterations,
            use_langfuse=not args.no_langfuse,
        )

        # Log assessment end
        logger.end_assessment(final_state)

        # Print final report
        if final_state.get("final_report"):
            print("\n" + final_state["final_report"])
        else:
            print("\nNo final report generated")

        # Save report to file
        report_file = Path(f"assessment_{args.target.replace('://', '_').replace('/', '_')}.txt")
        with open(report_file, "w") as f:
            f.write(final_state.get("final_report", "No report generated"))
        print(f"\nReport saved to: {report_file}")

        # Save logs location
        if logger.log_file:
            print(f"Detailed logs saved to: {logger.log_file}")

    except KeyboardInterrupt:
        logger.warning("Assessment interrupted by user")
        print("\n\nAssessment interrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Assessment failed: {e}")
        print(f"\n\nERROR: Assessment failed")
        print(f"Details: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())