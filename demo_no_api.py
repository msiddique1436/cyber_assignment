#!/usr/bin/env python3
"""Demo that runs without OpenAI API key by simulating the workflow."""

import sys
import random
from pathlib import Path
from typing import Dict, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agent.state import (
    create_initial_state,
    TodoItem,
    Vulnerability,
    TaskStatus,
    Severity,
    SubagentConfig,
    SupervisorDecision,
)
from src.tools.registry import tool_registry, initialize_registry
from src.context.manager import ContextManager
from src.utils.logging import AssessmentLogger


class MockSupervisor:
    """Mock supervisor that simulates decision making."""

    def __init__(self, state):
        self.state = state
        self.decisions = [
            {
                "action": "create_subagent",
                "agent_name": "recon_agent",
                "task": "Perform reconnaissance on target",
                "tools": ["subdomain_enumerate", "scan_port", "http_request"],
                "prompt": "You are a reconnaissance specialist. Find subdomains and open ports."
            },
            {
                "action": "create_subagent",
                "agent_name": "web_scanner",
                "task": "Scan for web vulnerabilities",
                "tools": ["check_sqli", "check_xss", "analyze_headers"],
                "prompt": "You are a web security scanner. Find vulnerabilities in web applications."
            },
            {
                "action": "create_subagent",
                "agent_name": "exploit_tester",
                "task": "Test discovered vulnerabilities",
                "tools": ["fuzz_parameter", "check_directory_traversal"],
                "prompt": "You are an exploitation specialist. Verify and test vulnerabilities."
            },
            {
                "action": "finish",
                "reason": "Assessment complete"
            }
        ]

    def get_decision(self, iteration):
        """Get decision for current iteration."""
        if iteration < len(self.decisions):
            return self.decisions[iteration]
        return {"action": "finish", "reason": "Max iterations reached"}


class MockSubagent:
    """Mock subagent that simulates task execution."""

    def __init__(self):
        self.tool_registry = tool_registry

    def execute(self, agent_name, task, tools, prompt):
        """Simulate subagent execution."""
        print(f"\n[SUBAGENT: {agent_name}]")
        print(f"  Task: {task}")
        print(f"  Tools: {tools}")
        print(f"  Executing...")

        # Get actual tools from registry
        actual_tools = self.tool_registry.get_tools_for_agent(tools)

        results = {
            "status": "completed",
            "findings": [],
            "logs": [],
            "tokens_used": random.randint(200, 500)
        }

        # Simulate tool execution based on agent type
        if "recon" in agent_name:
            # Use actual subdomain enumeration tool
            if "subdomain_enumerate" in tools:
                tool = self.tool_registry.get_tool("subdomain_enumerate")
                if tool:
                    subdomains = tool.invoke({"target": "demo.target.com"})
                    results["logs"].append(f"Found {len(subdomains)} subdomains: {', '.join(subdomains[:3])}...")

            # Use actual port scanning tool
            if "scan_port" in tools:
                tool = self.tool_registry.get_tool("scan_port")
                if tool:
                    ports = tool.invoke({"ip": "192.168.1.1"})
                    results["logs"].append(f"Open ports: {[p['port'] for p in ports[:3]]}")

            # Randomly add a finding
            if random.random() > 0.5:
                results["findings"].append(
                    Vulnerability(
                        name="Exposed Admin Panel",
                        severity=Severity.MEDIUM,
                        description="Admin panel found at admin.demo.target.com",
                        evidence_path="recon/admin.txt"
                    )
                )

        elif "scanner" in agent_name:
            # Use actual SQL injection checker
            if "check_sqli" in tools:
                tool = self.tool_registry.get_tool("check_sqli")
                if tool:
                    sqli_result = tool.invoke({"url": "http://demo.target.com/login?id=1"})
                    if sqli_result["vulnerable"]:
                        results["findings"].append(
                            Vulnerability(
                                name="SQL Injection",
                                severity=Severity.CRITICAL,
                                description=sqli_result.get("evidence", "SQL injection vulnerability detected"),
                                evidence_path="scan/sqli.txt"
                            )
                        )
                        results["logs"].append("SQL injection vulnerability found!")

            # Use actual XSS checker
            if "check_xss" in tools:
                tool = self.tool_registry.get_tool("check_xss")
                if tool:
                    xss_result = tool.invoke({"url": "http://demo.target.com/search?q=test"})
                    if xss_result["vulnerable"]:
                        results["findings"].append(
                            Vulnerability(
                                name="Cross-Site Scripting",
                                severity=Severity.HIGH,
                                description=xss_result.get("location", "XSS vulnerability detected"),
                                evidence_path="scan/xss.txt"
                            )
                        )
                        results["logs"].append("XSS vulnerability found!")

            # Use actual header analyzer
            if "analyze_headers" in tools:
                tool = self.tool_registry.get_tool("analyze_headers")
                if tool:
                    headers = tool.invoke({"url": "http://demo.target.com"})
                    if headers["headers_missing"]:
                        results["findings"].append(
                            Vulnerability(
                                name="Missing Security Headers",
                                severity=Severity.LOW,
                                description=f"Missing headers: {', '.join(headers['headers_missing'][:3])}",
                                evidence_path="scan/headers.txt"
                            )
                        )
                        results["logs"].append(f"Missing {len(headers['headers_missing'])} security headers")

        elif "exploit" in agent_name:
            # Use actual directory traversal checker
            if "check_directory_traversal" in tools:
                tool = self.tool_registry.get_tool("check_directory_traversal")
                if tool:
                    traversal = tool.invoke({"url": "http://demo.target.com/file?path=test.txt"})
                    if traversal["vulnerable"]:
                        results["findings"].append(
                            Vulnerability(
                                name="Directory Traversal",
                                severity=Severity.HIGH,
                                description="Path traversal vulnerability in file parameter",
                                evidence_path="exploit/traversal.txt"
                            )
                        )
                        results["logs"].append("Directory traversal vulnerability found!")

            # Use actual fuzzing tool
            if "fuzz_parameter" in tools:
                tool = self.tool_registry.get_tool("fuzz_parameter")
                if tool:
                    fuzz_results = tool.invoke({"url": "http://demo.target.com", "parameter": "input"})
                    interesting = [r for r in fuzz_results if r.get("interesting")]
                    if interesting:
                        results["logs"].append(f"Fuzzing found {len(interesting)} interesting responses")

        # Print results
        for log in results["logs"]:
            print(f"    → {log}")

        if results["findings"]:
            print(f"  🔴 Vulnerabilities found: {len(results['findings'])}")
            for vuln in results["findings"]:
                print(f"     [{vuln.severity.value}] {vuln.name}")

        return results


def run_demo():
    """Run the demonstration."""
    print("=" * 70)
    print("CYBERSECURITY AI SUPERVISOR - DEMONSTRATION (No API Key Required)")
    print("=" * 70)

    # Initialize components
    print("\n📦 Initializing components...")
    initialize_registry()
    logger = AssessmentLogger(log_level="INFO", log_to_file=False)
    context_manager = ContextManager(max_tokens=4096)

    # Create initial state
    objective = "Perform security assessment of http://demo.target.com"
    state = create_initial_state(objective, max_iterations=10)

    print(f"✅ Components initialized")
    print(f"🎯 Objective: {objective}")
    print(f"🔧 Max iterations: {state['max_iterations']}")
    print(f"💰 Token budget: 4096")

    # Initialize mock components
    supervisor = MockSupervisor(state)
    subagent = MockSubagent()

    print("\n" + "=" * 70)
    print("STARTING ASSESSMENT")
    print("=" * 70)

    # Run the assessment loop
    iteration = 0
    while iteration < state["max_iterations"]:
        print(f"\n┌─ Iteration {iteration + 1}/{state['max_iterations']} " + "─" * 50)

        # Get supervisor decision
        print(f"\n[SUPERVISOR] Analyzing state...")
        print(f"  • Completed tasks: {len(state['completed_items'])}")
        print(f"  • Vulnerabilities found: {len(state['vulnerabilities'])}")
        print(f"  • Token usage: {state['token_usage'].get('total', 0)}/4096")

        decision = supervisor.get_decision(iteration)
        print(f"  • Decision: {decision['action']}")

        if decision["action"] == "finish":
            print(f"  • Reason: {decision.get('reason', 'Assessment complete')}")
            break

        elif decision["action"] == "create_subagent":
            # Execute subagent
            results = subagent.execute(
                decision["agent_name"],
                decision["task"],
                decision["tools"],
                decision.get("prompt", "")
            )

            # Update state
            todo = TodoItem(
                id=f"task-{iteration}",
                task=decision["task"],
                status=TaskStatus.COMPLETED,
                assigned_agent_name=decision["agent_name"],
                result=f"Completed with {len(results['findings'])} findings"
            )
            state["completed_items"].append(todo)

            # Add vulnerabilities
            for vuln in results["findings"]:
                state["vulnerabilities"].append(vuln)

            # Update logs
            for log in results["logs"]:
                state["subagent_logs"].append(f"[{decision['agent_name']}] {log}")

            # Update token usage
            tokens = results.get("tokens_used", 0)
            state["token_usage"][decision["agent_name"]] = tokens
            state["token_usage"]["total"] = state["token_usage"].get("total", 0) + tokens

        iteration += 1
        state["iteration_count"] = iteration

    # Generate final report
    print("\n" + "=" * 70)
    print("FINAL REPORT")
    print("=" * 70)

    print(f"\n📊 EXECUTIVE SUMMARY")
    print(f"  • Objective: {objective}")
    print(f"  • Tasks completed: {len(state['completed_items'])}")
    print(f"  • Vulnerabilities found: {len(state['vulnerabilities'])}")
    print(f"  • Total iterations: {state['iteration_count']}")
    print(f"  • Token usage: {state['token_usage'].get('total', 0)}/4096")

    # Vulnerability breakdown
    severity_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for vuln in state["vulnerabilities"]:
        severity_counts[vuln.severity.value] += 1

    print(f"\n🔍 VULNERABILITY BREAKDOWN")
    for severity, count in severity_counts.items():
        if count > 0:
            icon = "🔴" if severity == "Critical" else "🟠" if severity == "High" else "🟡" if severity == "Medium" else "🟢"
            print(f"  {icon} {severity}: {count}")

    # Detailed findings
    if state["vulnerabilities"]:
        print(f"\n📋 DETAILED FINDINGS")
        for i, vuln in enumerate(state["vulnerabilities"], 1):
            print(f"\n  {i}. [{vuln.severity.value}] {vuln.name}")
            print(f"     {vuln.description[:80]}...")
            if vuln.evidence_path:
                print(f"     Evidence: {vuln.evidence_path}")

    # Token usage report
    print(f"\n💰 TOKEN USAGE REPORT")
    print(f"  Total: {state['token_usage'].get('total', 0)}/4096 ({(state['token_usage'].get('total', 0)/4096)*100:.1f}%)")
    for agent, tokens in state["token_usage"].items():
        if agent != "total" and tokens > 0:
            print(f"  • {agent}: {tokens} tokens")

    print("\n" + "=" * 70)
    print("✅ ASSESSMENT COMPLETE")
    print("=" * 70)

    print("\n📝 This demonstration shows:")
    print("  1. Supervisor → Subagent → Tool architecture working")
    print("  2. Dynamic task delegation and execution")
    print("  3. Mock security tools providing realistic data")
    print("  4. State management and tracking")
    print("  5. Token usage monitoring")
    print("  6. Vulnerability discovery and reporting")

    print("\n💡 To run with real OpenAI API:")
    print("  1. Set OPENAI_API_KEY in .env file")
    print("  2. Run: python main.py --demo")

    return state


if __name__ == "__main__":
    try:
        final_state = run_demo()
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)