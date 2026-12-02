import argparse
from .agent import AgentConfig, ResearchAgent


def main():
    parser = argparse.ArgumentParser(description="ResearchPilot: a tool-using research agent")
    parser.add_argument("goal", nargs="?", help="Natural-language research goal")
    parser.add_argument("--demo-failure", action="store_true",
                        help="Inject one temporary search failure to demonstrate recovery")
    parser.add_argument("--output", default="output", help="Directory for report and JSON trace")
    args = parser.parse_args()
    goal = args.goal or input("Enter your research goal: ").strip()
    agent = ResearchAgent(AgentConfig(
        inject_demo_failure=args.demo_failure,
        output_dir=args.output,
    ))
    result = agent.run(goal)
    print("\n=== FINAL REPORT ===\n")
    print(result["markdown_report"])
    print(f"\nMarkdown: {result['report_path']}")
    print(f"JSON trace: {result['json_path']}")


if __name__ == "__main__":
    main()
