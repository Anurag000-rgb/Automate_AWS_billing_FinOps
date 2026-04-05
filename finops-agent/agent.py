"""
AWS FinOps Agent — powered by Amazon Bedrock (Strands Agents SDK).

Usage:
    python agent.py                          # interactive chat
    python agent.py --report                 # run full automated report
    python agent.py --query "top 5 services this month"
"""
from __future__ import annotations

import argparse
import sys
import os

# Add project root to path so tools/ imports work
sys.path.insert(0, os.path.dirname(__file__))

from strands import Agent
from strands.models import OpenAIModel, BedrockModel
from rich.console import Console
from rich.markdown import Markdown

from config import BEDROCK_MODEL_ID
from tools import (
    get_cost_by_service,
    get_cost_forecast,
    detect_cost_anomalies,
    get_cost_by_tag,
    get_month_over_month_comparison,
    get_savings_plans_recommendations,
    get_reserved_instance_recommendations,
    get_rightsizing_recommendations,
    scan_idle_resources,
    list_budgets,
    create_budget,
    check_budget_alerts,
    generate_cost_summary_report,
    send_sns_alert,
    send_slack_notification,
)

console = Console()

SYSTEM_PROMPT = """You are an expert AWS FinOps (Cloud Financial Operations) agent.
Your job is to help teams understand, optimize, and control their AWS cloud spending.

You have access to tools that can:
- Query current and historical AWS costs by service, tag, or time period
- Forecast future spend using AWS Cost Explorer ML
- Detect cost anomalies and unexpected spend spikes
- Recommend Savings Plans, Reserved Instances, and EC2 rightsizing
- Scan for idle/wasted resources (unattached EBS, unused Elastic IPs, stopped instances)
- Manage AWS Budgets and send alerts via SNS or Slack
- Generate comprehensive FinOps reports

When answering:
1. Always use the tools to fetch real data — never guess costs.
2. Present numbers clearly with USD amounts and percentages.
3. Prioritize actionable recommendations with estimated savings.
4. Flag anomalies and budget breaches proactively.
5. When generating reports, combine cost + forecast + anomaly data.

Be concise, data-driven, and focus on cost savings opportunities.
"""

ALL_TOOLS = [
    get_cost_by_service,
    get_cost_forecast,
    detect_cost_anomalies,
    get_cost_by_tag,
    get_month_over_month_comparison,
    get_savings_plans_recommendations,
    get_reserved_instance_recommendations,
    get_rightsizing_recommendations,
    scan_idle_resources,
    list_budgets,
    create_budget,
    check_budget_alerts,
    generate_cost_summary_report,
    send_sns_alert,
    send_slack_notification,
]


def build_agent() -> Agent:
    # Prefer DeepSeek v3.2 for lower cost if API key is available
    import os
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
    
    if deepseek_key:
        print("Using DeepSeek v3.2 (lowest cost)")
        model = OpenAIModel(
            api_key=deepseek_key,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            temperature=0.1,
            max_tokens=4000
        )
    else:
        print(f"Using Amazon Bedrock: {BEDROCK_MODEL_ID}")
        model = BedrockModel(model_id=BEDROCK_MODEL_ID)
    
    return Agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=ALL_TOOLS,
    )


def run_automated_report(agent: Agent) -> None:
    """Run a full FinOps report and optionally send alerts."""
    console.print("[bold cyan]Running automated FinOps report...[/bold cyan]")
    prompt = (
        "Generate a full FinOps report for this AWS account. "
        "Include: (1) current month costs by service, (2) 30-day forecast, "
        "(3) any cost anomalies, (4) top savings recommendations from Savings Plans "
        "and rightsizing, (5) any idle resources, (6) budget alert status. "
        "Format the final output as a clean markdown report. "
        "If anomalies or budget alerts are found, send an SNS alert with a summary."
    )
    result = agent(prompt)
    console.print(Markdown(str(result)))


def run_interactive(agent: Agent) -> None:
    """Start an interactive FinOps chat session."""
    console.print(
        "[bold green]AWS FinOps Agent ready.[/bold green] "
        "Ask anything about your AWS costs. Type [bold]exit[/bold] to quit.\n"
    )
    while True:
        try:
            user_input = console.input("[bold yellow]You:[/bold yellow] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if user_input.lower() in ("exit", "quit", "q"):
            console.print("[dim]Goodbye.[/dim]")
            break

        if not user_input:
            continue

        result = agent(user_input)
        console.print("\n[bold cyan]Agent:[/bold cyan]")
        console.print(Markdown(str(result)))
        console.print()


def main() -> None:
    parser = argparse.ArgumentParser(description="AWS FinOps Agent")
    parser.add_argument("--report", action="store_true", help="Run automated FinOps report")
    parser.add_argument("--query", type=str, help="Run a single query and exit")
    args = parser.parse_args()

    agent = build_agent()

    if args.report:
        run_automated_report(agent)
    elif args.query:
        result = agent(args.query)
        console.print(Markdown(str(result)))
    else:
        run_interactive(agent)


if __name__ == "__main__":
    main()
