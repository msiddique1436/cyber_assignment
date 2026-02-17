"""Supervisor agent that orchestrates the security assessment process."""

import json
import uuid
from typing import Dict, Any, List, Optional
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate

from .state import (
    SecurityAssessmentState,
    SupervisorDecision,
    SubagentConfig,
    TodoItem,
    TaskStatus,
    Vulnerability,
)
from ..context.manager import ContextManager


SUPERVISOR_SYSTEM_PROMPT = """
You are a Lead Security Supervisor managing an automated penetration testing operation.

Your objective: {objective}

You oversee a team of specialized security testing agents. Your responsibilities:
1. Analyze the current assessment state
2. Manage and prioritize the TODO list
3. Delegate specific tasks to subagents with appropriate tools
4. Track vulnerabilities discovered
5. Determine when the assessment is complete

Current State Summary:
- Completed Tasks: {completed_count}
- Pending Tasks: {pending_count}
- Vulnerabilities Found: {vuln_count}
- Iteration: {iteration}/{max_iterations}
- Token Usage: {token_usage}%

DO NOT execute tests yourself. Your role is planning and delegation only.

Available tool categories for subagents:
- recon: Subdomain enumeration, port scanning, header analysis
- web_testing: HTTP requests, vulnerability checks
- exploitation: SQL injection, XSS, directory traversal testing
- file_ops: File operations within virtual environment

When creating a subagent, specify:
1. A clear, specific task
2. Required tools/categories
3. Relevant context from previous findings

Make strategic decisions based on:
- Systematic coverage (recon -> testing -> exploitation)
- Risk prioritization (test high-value targets first)
- Resource efficiency (avoid redundant tests)
"""


def create_supervisor_prompt(state: SecurityAssessmentState) -> str:
    """
    Create a detailed prompt for the supervisor based on current state.

    Args:
        state: Current assessment state

    Returns:
        Formatted prompt string
    """
    # Calculate metrics
    completed_count = len(state["completed_items"])
    pending_count = len(state["todo_list"])
    vuln_count = len(state["vulnerabilities"])
    token_percentage = (state["token_usage"].get("total", 0) / 4096) * 100

    # Format TODO list
    todo_section = "Current TODO List:\n"
    if state["todo_list"]:
        for item in state["todo_list"][:5]:  # Show top 5
            todo_section += f"- [{item.status.value}] {item.task}\n"
    else:
        todo_section += "- No pending tasks\n"

    # Format recent completions
    completed_section = "Recently Completed:\n"
    if state["completed_items"]:
        for item in state["completed_items"][-3:]:  # Show last 3
            completed_section += f"- {item.task} ({item.status.value})\n"
    else:
        completed_section += "- No completed tasks yet\n"

    # Format vulnerabilities
    vuln_section = "Vulnerabilities Discovered:\n"
    if state["vulnerabilities"]:
        for vuln in state["vulnerabilities"][-3:]:  # Show last 3
            vuln_section += f"- [{vuln.severity.value}] {vuln.name}: {vuln.description[:100]}...\n"
    else:
        vuln_section += "- No vulnerabilities found yet\n"

    # Build the full prompt
    prompt = f"""
Current Assessment Status:
{todo_section}
{completed_section}
{vuln_section}

Token Budget: {state['token_usage'].get('total', 0)}/4096 tokens used

Based on this state, decide your next action:
1. create_subagent: Delegate a new task to a specialized agent
2. update_plan: Modify the TODO list (add/remove/reprioritize tasks)
3. finish: Complete the assessment and generate final report

Provide your decision with clear reasoning.
"""

    return prompt


def supervisor_node(state: SecurityAssessmentState) -> Dict[str, Any]:
    """
    Supervisor node that analyzes state and makes decisions.

    Args:
        state: Current assessment state

    Returns:
        Updated state dictionary
    """
    # Initialize context manager
    context_manager = ContextManager(model_name="gpt-4o-mini", max_tokens=4096)

    # Check iteration limit
    if state["iteration_count"] >= state["max_iterations"]:
        return create_finish_decision(state, "Maximum iterations reached")

    # Check token budget
    if state["token_usage"].get("total", 0) >= 4096:
        return create_finish_decision(state, "Token budget exhausted")

    # Create LLM
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.7,
    )

    # Create output parser for structured output
    parser = PydanticOutputParser(pydantic_object=SupervisorDecision)

    # Build the supervisor prompt
    system_prompt = SUPERVISOR_SYSTEM_PROMPT.format(
        objective=state["objective"],
        completed_count=len(state["completed_items"]),
        pending_count=len(state["todo_list"]),
        vuln_count=len(state["vulnerabilities"]),
        iteration=state["iteration_count"],
        max_iterations=state["max_iterations"],
        token_usage=int((state["token_usage"].get("total", 0) / 4096) * 100),
    )

    human_prompt = create_supervisor_prompt(state)

    # Add parser instructions
    human_prompt += f"\n\n{parser.get_format_instructions()}"

    # Create messages
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt),
    ]

    # Check and trim if needed
    within_budget, current_tokens, _ = context_manager.check_budget(messages)
    if not within_budget:
        messages = context_manager.trim_history(messages)

    try:
        # Get supervisor decision
        response = llm.invoke(messages)

        # Parse the response
        decision = parser.parse(response.content)

        # Update state based on decision
        state = process_supervisor_decision(state, decision)

        # Update token usage
        tokens_used = context_manager.count_messages_tokens(messages) + context_manager.count_tokens(response.content)
        state["token_usage"]["supervisor"] = state["token_usage"].get("supervisor", 0) + tokens_used
        state["token_usage"]["total"] = state["token_usage"].get("total", 0) + tokens_used

    except Exception as e:
        # Fallback decision on error
        print(f"Supervisor error: {e}")
        decision = SupervisorDecision(
            next_action="finish",
            reasoning=f"Error in supervisor: {str(e)}",
        )
        state["supervisor_decision"] = decision

    # Increment iteration count
    state["iteration_count"] += 1

    return state


def process_supervisor_decision(
    state: SecurityAssessmentState, decision: SupervisorDecision
) -> SecurityAssessmentState:
    """
    Process the supervisor's decision and update state accordingly.

    Args:
        state: Current state
        decision: Supervisor's decision

    Returns:
        Updated state
    """
    state["supervisor_decision"] = decision

    if decision.next_action == "create_subagent" and decision.subagent_config:
        # Add task to TODO list
        todo_item = TodoItem(
            id=str(uuid.uuid4()),
            task=decision.subagent_config.context_data or "Execute security test",
            status=TaskStatus.PENDING,
            assigned_agent_name=decision.subagent_config.name,
        )
        state["todo_list"].append(todo_item)
        state["current_subagent_config"] = decision.subagent_config

        # Mark task as in progress
        todo_item.status = TaskStatus.IN_PROGRESS

    elif decision.next_action == "update_plan" and decision.plan_updates:
        # Process plan updates
        updates = decision.plan_updates

        # Add new tasks
        if "add_tasks" in updates:
            for task_desc in updates["add_tasks"]:
                todo_item = TodoItem(
                    id=str(uuid.uuid4()),
                    task=task_desc,
                    status=TaskStatus.PENDING,
                )
                state["todo_list"].append(todo_item)

        # Remove tasks
        if "remove_task_ids" in updates:
            state["todo_list"] = [
                item for item in state["todo_list"]
                if item.id not in updates["remove_task_ids"]
            ]

        # Reprioritize (simple reordering)
        if "prioritize_task_id" in updates:
            task_id = updates["prioritize_task_id"]
            for i, item in enumerate(state["todo_list"]):
                if item.id == task_id:
                    # Move to front
                    state["todo_list"].insert(0, state["todo_list"].pop(i))
                    break

    elif decision.next_action == "finish":
        # Generate final report
        state["final_report"] = generate_final_report(state)

    return state


def create_finish_decision(state: SecurityAssessmentState, reason: str) -> Dict[str, Any]:
    """
    Create a finish decision and final report.

    Args:
        state: Current state
        reason: Reason for finishing

    Returns:
        Updated state with finish decision
    """
    decision = SupervisorDecision(
        next_action="finish",
        reasoning=reason,
    )

    state["supervisor_decision"] = decision
    state["final_report"] = generate_final_report(state)

    return state


def generate_final_report(state: SecurityAssessmentState) -> str:
    """
    Generate a final assessment report.

    Args:
        state: Final state

    Returns:
        Formatted report string
    """
    report = []
    report.append("=" * 60)
    report.append("SECURITY ASSESSMENT FINAL REPORT")
    report.append("=" * 60)
    report.append(f"\nObjective: {state['objective']}\n")

    # Executive Summary
    report.append("EXECUTIVE SUMMARY")
    report.append("-" * 40)
    report.append(f"Total Tasks Completed: {len(state['completed_items'])}")
    report.append(f"Vulnerabilities Discovered: {len(state['vulnerabilities'])}")

    # Severity breakdown
    severity_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for vuln in state["vulnerabilities"]:
        severity_counts[vuln.severity.value] += 1

    report.append(f"  - Critical: {severity_counts['Critical']}")
    report.append(f"  - High: {severity_counts['High']}")
    report.append(f"  - Medium: {severity_counts['Medium']}")
    report.append(f"  - Low: {severity_counts['Low']}")

    # Detailed Findings
    if state["vulnerabilities"]:
        report.append("\nDETAILED FINDINGS")
        report.append("-" * 40)

        for i, vuln in enumerate(state["vulnerabilities"], 1):
            report.append(f"\n{i}. [{vuln.severity.value}] {vuln.name}")
            report.append(f"   Description: {vuln.description}")
            if vuln.evidence_path:
                report.append(f"   Evidence: {vuln.evidence_path}")
            if vuln.remediation:
                report.append(f"   Remediation: {vuln.remediation}")

    # Task Summary
    report.append("\nTASK EXECUTION SUMMARY")
    report.append("-" * 40)
    report.append(f"Iterations: {state['iteration_count']}/{state['max_iterations']}")
    report.append(f"Token Usage: {state['token_usage'].get('total', 0)}/4096")

    # Completed tasks
    if state["completed_items"]:
        report.append("\nCompleted Tasks:")
        for item in state["completed_items"][-10:]:  # Show last 10
            status_icon = "✓" if item.status == TaskStatus.COMPLETED else "✗"
            report.append(f"  {status_icon} {item.task}")

    # Pending tasks (if any)
    if state["todo_list"]:
        report.append("\nIncomplete Tasks:")
        for item in state["todo_list"][:5]:  # Show first 5
            report.append(f"  - {item.task}")

    report.append("\n" + "=" * 60)
    report.append("END OF REPORT")
    report.append("=" * 60)

    return "\n".join(report)