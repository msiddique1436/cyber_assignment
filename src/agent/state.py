"""State management for the Security Assessment AI system."""

from typing import Dict, List, Literal, Optional, Any
from pydantic import BaseModel, Field
from typing_extensions import TypedDict
from enum import Enum


class TaskStatus(str, Enum):
    """Status of a task in the TODO list."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Severity(str, Enum):
    """Severity levels for vulnerabilities."""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class TodoItem(BaseModel):
    """Represents a single task in the TODO list."""
    id: str = Field(description="Unique identifier for the task")
    task: str = Field(description="Description of the task to be performed")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="Current status of the task")
    assigned_agent_name: Optional[str] = Field(default=None, description="Name of the agent assigned to this task")
    result: Optional[str] = Field(default=None, description="Result or output from the task execution")
    error: Optional[str] = Field(default=None, description="Error message if the task failed")


class Vulnerability(BaseModel):
    """Represents a discovered vulnerability."""
    name: str = Field(description="Name or type of the vulnerability")
    severity: Severity = Field(description="Severity level of the vulnerability")
    description: str = Field(description="Detailed description of the vulnerability")
    evidence_path: Optional[str] = Field(default=None, description="Path to evidence file or location")
    affected_component: Optional[str] = Field(default=None, description="Component affected by the vulnerability")
    remediation: Optional[str] = Field(default=None, description="Suggested remediation steps")


class SubagentConfig(BaseModel):
    """Configuration for dynamically created subagents."""
    name: str = Field(description="Name of the subagent")
    system_prompt: str = Field(description="System prompt for the subagent")
    tools_required: List[str] = Field(description="List of tool names required by the subagent")
    context_data: Optional[str] = Field(default="", description="Additional context data for the subagent")


class SupervisorDecision(BaseModel):
    """Structured output from the Supervisor."""
    next_action: Literal["create_subagent", "finish", "update_plan"] = Field(
        description="The next action to take"
    )
    subagent_config: Optional[SubagentConfig] = Field(
        default=None, description="Configuration if creating a new subagent"
    )
    plan_updates: Optional[Dict[str, Any]] = Field(
        default=None, description="Updates to the TODO list or plan"
    )
    reasoning: str = Field(description="Reasoning behind the decision")


class SecurityAssessmentState(TypedDict):
    """Main state for the Security Assessment graph."""
    objective: str
    todo_list: List[TodoItem]
    completed_items: List[TodoItem]
    vulnerabilities: List[Vulnerability]
    subagent_logs: List[str]
    token_usage: Dict[str, int]  # Track total and per-agent token usage
    iteration_count: int
    max_iterations: int
    current_subagent_config: Optional[SubagentConfig]
    supervisor_decision: Optional[SupervisorDecision]
    final_report: Optional[str]


def create_initial_state(objective: str, max_iterations: int = 50) -> SecurityAssessmentState:
    """Create an initial state for the security assessment."""
    return {
        "objective": objective,
        "todo_list": [],
        "completed_items": [],
        "vulnerabilities": [],
        "subagent_logs": [],
        "token_usage": {"total": 0},
        "iteration_count": 0,
        "max_iterations": max_iterations,
        "current_subagent_config": None,
        "supervisor_decision": None,
        "final_report": None,
    }