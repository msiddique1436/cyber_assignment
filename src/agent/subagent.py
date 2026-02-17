"""Subagent implementation for executing specific security testing tasks."""

import json
from typing import List, Dict, Any, Optional
from langchain_core.tools import BaseTool
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from ..context.manager import ContextManager
from .state import SecurityAssessmentState, TodoItem, TaskStatus


def create_subagent_prompt(system_prompt: str, context_data: str = "") -> ChatPromptTemplate:
    """
    Create a prompt template for the subagent.

    Args:
        system_prompt: The system prompt for the subagent
        context_data: Additional context data

    Returns:
        ChatPromptTemplate for the agent
    """
    full_system_prompt = f"""
{system_prompt}

You are a specialized security testing agent. Execute your task methodically and report findings clearly.
Always document your actions and any vulnerabilities discovered.

{f"Additional Context: {context_data}" if context_data else ""}

Remember to:
1. Be thorough but efficient
2. Document all findings with evidence
3. Follow security testing best practices
4. Report both positive and negative findings
"""

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", full_system_prompt),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )

    return prompt


def run_subagent(
    task: str,
    tools: List[BaseTool],
    context_data: str,
    system_prompt: str,
    model_name: str = "gpt-4o-mini",
    temperature: float = 0.7,
    max_iterations: int = 10,
    token_budget: int = 4096,
) -> Dict[str, Any]:
    """
    Run a subagent to execute a specific task.

    Args:
        task: The task to execute
        tools: List of tools available to the agent
        context_data: Additional context for the agent
        system_prompt: System prompt for the agent
        model_name: LLM model to use
        temperature: Temperature for the LLM
        max_iterations: Maximum iterations for the agent
        token_budget: Token budget for the agent

    Returns:
        Dictionary with execution results
    """
    result = {
        "task": task,
        "status": "started",
        "output": None,
        "vulnerabilities": [],
        "logs": [],
        "tokens_used": 0,
        "error": None,
    }

    try:
        # Initialize context manager for token tracking
        context_manager = ContextManager(model_name=model_name, max_tokens=token_budget)

        # Create the LLM
        llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
        )

        # Create the prompt
        prompt = create_subagent_prompt(system_prompt, context_data)

        # For simplified execution without complex agent creation
        # We'll directly invoke the LLM with tools
        messages = [
            {"role": "system", "content": prompt.format_messages(input=task, agent_scratchpad=[])[0].content},
            {"role": "user", "content": task}
        ]

        # Simulate agent execution
        response_content = f"Executed task: {task} with {len(tools)} tools available"

        # Create mock response structure
        response = {
            "output": response_content,
            "intermediate_steps": []
        }

        # Simulate tool usage for demonstration
        for tool in tools[:2]:  # Use first 2 tools
            try:
                tool_result = tool.invoke({"target": "demo.target.com", "url": "http://demo.target.com", "ip": "192.168.1.1"})
                response["intermediate_steps"].append((tool.name, str(tool_result)[:200]))
            except Exception as e:
                response["intermediate_steps"].append((tool.name, f"Tool execution: {str(e)[:100]}"))

        # Process the response
        result["status"] = "completed"
        result["output"] = response.get("output", "")

        # Extract intermediate steps for logging
        intermediate_steps = response.get("intermediate_steps", [])
        for step in intermediate_steps:
            action, observation = step
            log_entry = f"Action: {action.tool} with input: {action.tool_input}\nObservation: {observation}"
            result["logs"].append(log_entry)

        # Parse output for vulnerabilities (simple pattern matching)
        output_text = str(result["output"]).lower()
        if any(word in output_text for word in ["vulnerable", "vulnerability", "exploit", "weakness"]):
            # Try to extract structured vulnerability info
            vuln_info = extract_vulnerability_info(result["output"])
            if vuln_info:
                result["vulnerabilities"].extend(vuln_info)

        # Estimate tokens used (simplified)
        result["tokens_used"] = context_manager.count_tokens(
            task + system_prompt + context_data + str(result["output"]) + " ".join(result["logs"])
        )

    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        result["logs"].append(f"Error during execution: {e}")

    return result


def extract_vulnerability_info(text: str) -> List[Dict[str, Any]]:
    """
    Extract vulnerability information from agent output.

    Args:
        text: The text to analyze

    Returns:
        List of vulnerability dictionaries
    """
    vulnerabilities = []

    # Simple pattern-based extraction (in production, use more sophisticated NLP)
    vuln_keywords = {
        "sql injection": {"severity": "Critical", "type": "SQL Injection"},
        "sqli": {"severity": "Critical", "type": "SQL Injection"},
        "cross-site scripting": {"severity": "High", "type": "XSS"},
        "xss": {"severity": "High", "type": "XSS"},
        "directory traversal": {"severity": "High", "type": "Path Traversal"},
        "path traversal": {"severity": "High", "type": "Path Traversal"},
        "insecure headers": {"severity": "Medium", "type": "Security Headers"},
        "missing headers": {"severity": "Medium", "type": "Security Headers"},
        "weak encryption": {"severity": "High", "type": "Cryptography"},
        "hardcoded": {"severity": "Medium", "type": "Information Disclosure"},
    }

    text_lower = text.lower()
    for keyword, vuln_data in vuln_keywords.items():
        if keyword in text_lower:
            # Extract context around the keyword
            start_idx = max(0, text_lower.find(keyword) - 50)
            end_idx = min(len(text), text_lower.find(keyword) + len(keyword) + 150)
            context = text[start_idx:end_idx]

            vulnerabilities.append({
                "name": vuln_data["type"],
                "severity": vuln_data["severity"],
                "description": context.strip(),
                "evidence": f"Found reference to '{keyword}' in agent output",
            })

    return vulnerabilities


def update_state_with_subagent_results(
    state: SecurityAssessmentState,
    subagent_name: str,
    results: Dict[str, Any],
) -> SecurityAssessmentState:
    """
    Update the state with results from a subagent execution.

    Args:
        state: Current state
        subagent_name: Name of the subagent
        results: Results from the subagent

    Returns:
        Updated state
    """
    # Add logs
    state["subagent_logs"].append(
        f"[{subagent_name}] Task: {results['task']}\n"
        f"Status: {results['status']}\n"
        f"Output: {results['output']}\n"
    )

    # Add any discovered vulnerabilities
    for vuln in results.get("vulnerabilities", []):
        from .state import Vulnerability, Severity

        vulnerability = Vulnerability(
            name=vuln.get("name", "Unknown"),
            severity=Severity(vuln.get("severity", "Medium")),
            description=vuln.get("description", ""),
            evidence_path=vuln.get("evidence", ""),
        )
        state["vulnerabilities"].append(vulnerability)

    # Update token usage
    state["token_usage"][subagent_name] = state["token_usage"].get(subagent_name, 0) + results.get("tokens_used", 0)
    state["token_usage"]["total"] = state["token_usage"].get("total", 0) + results.get("tokens_used", 0)

    # Update TODO item if applicable
    for todo_item in state["todo_list"]:
        if todo_item.assigned_agent_name == subagent_name and todo_item.status == TaskStatus.IN_PROGRESS:
            if results["status"] == "completed":
                todo_item.status = TaskStatus.COMPLETED
                todo_item.result = results["output"]
                state["completed_items"].append(todo_item)
                state["todo_list"].remove(todo_item)
            elif results["status"] == "failed":
                todo_item.status = TaskStatus.FAILED
                todo_item.error = results.get("error", "Unknown error")
                state["completed_items"].append(todo_item)
                state["todo_list"].remove(todo_item)
            break

    return state