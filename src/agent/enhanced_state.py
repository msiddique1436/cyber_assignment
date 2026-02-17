"""Enhanced state models to fully comply with requirements."""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

from .state import TaskStatus, Severity, TodoItem, Vulnerability


class TargetInfo(BaseModel):
    """Information about the assessment target."""
    url: str = Field(description="Target URL or system")
    credentials: Optional[Dict[str, str]] = Field(default=None, description="Authentication credentials")
    scope: List[str] = Field(default_factory=list, description="In-scope URLs/IPs")
    out_of_scope: List[str] = Field(default_factory=list, description="Explicitly out of scope")
    special_instructions: Optional[str] = Field(default=None, description="Special testing instructions")


class TokenBudget(BaseModel):
    """Token budget management for context engineering."""
    total_budget: int = Field(default=4096, description="Total token budget")
    used: int = Field(default=0, description="Tokens used so far")
    reserved: Dict[str, int] = Field(
        default_factory=lambda: {
            "system_prompt": 500,
            "task_context": 1500,
            "tool_results": 1000,
            "response": 1096
        },
        description="Reserved tokens by category"
    )
    per_agent_limit: int = Field(default=4096, description="Max tokens per subagent")

    @property
    def available(self) -> int:
        """Calculate available tokens."""
        total_reserved = sum(self.reserved.values())
        return self.total_budget - self.used - total_reserved

    def can_allocate(self, tokens: int) -> bool:
        """Check if tokens can be allocated."""
        return self.available >= tokens


class AgentInfo(BaseModel):
    """Information about an active or completed subagent."""
    id: str = Field(description="Unique agent ID")
    name: str = Field(description="Agent name")
    type: str = Field(description="Agent type (recon, scanner, exploit, etc.)")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    task: str = Field(description="Assigned task")
    tools: List[str] = Field(description="Assigned tools")
    skills: List[str] = Field(default_factory=list, description="Agent skills/capabilities")
    token_budget: TokenBudget = Field(default_factory=TokenBudget)
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = Field(default=None)
    findings: List[Vulnerability] = Field(default_factory=list)
    artifacts: List[str] = Field(default_factory=list, description="Generated file paths")
    shared_findings: List[Dict] = Field(default_factory=list, description="Findings shared by other agents")


class SubagentLog(BaseModel):
    """Log entry for subagent execution."""
    agent_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    action: str
    result: Optional[str] = None
    tokens_used: int = 0
    error: Optional[str] = None


class SharedFinding(BaseModel):
    """Finding shared between agents."""
    source_agent: str
    target_agents: List[str]
    finding_type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    acknowledged_by: List[str] = Field(default_factory=list)


class VulnerabilityReport(BaseModel):
    """Comprehensive vulnerability report."""
    vulnerability: Vulnerability
    cvss_score: Optional[float] = None
    cvss_vector: Optional[str] = None
    reproduction_steps: List[str] = Field(default_factory=list)
    evidence: List[str] = Field(default_factory=list, description="Evidence file paths")
    validated: bool = Field(default=False)
    validation_agent: Optional[str] = None
    remediation_guidance: Optional[str] = None
    references: List[str] = Field(default_factory=list)


class EnhancedSecurityAssessmentState(BaseModel):
    """Enhanced state with all required fields."""
    # Core fields
    objective: str
    target_info: TargetInfo
    todo_list: List[TodoItem] = Field(default_factory=list)
    completed_items: List[TodoItem] = Field(default_factory=list)

    # Findings & artifacts
    vulnerabilities: List[VulnerabilityReport] = Field(default_factory=list)
    artifacts: Dict[str, str] = Field(default_factory=dict, description="Path -> content mapping")

    # Subagent management
    subagent_logs: List[SubagentLog] = Field(default_factory=list)
    active_subagents: Dict[str, AgentInfo] = Field(default_factory=dict)
    completed_subagents: List[AgentInfo] = Field(default_factory=list)

    # Context tracking
    token_usage: TokenBudget = Field(default_factory=TokenBudget)
    iteration_count: int = Field(default=0)
    max_iterations: int = Field(default=300)

    # Agent coordination
    shared_findings: List[SharedFinding] = Field(default_factory=list)
    validation_queue: List[Vulnerability] = Field(default_factory=list, description="Findings pending validation")

    # Metadata
    start_time: datetime = Field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    final_report: Optional[str] = None


def create_enhanced_initial_state(
    objective: str,
    target_url: str,
    credentials: Optional[Dict[str, str]] = None,
    scope: Optional[List[str]] = None,
    max_iterations: int = 300
) -> dict:
    """Create an enhanced initial state."""
    target_info = TargetInfo(
        url=target_url,
        credentials=credentials or {},
        scope=scope or [target_url]
    )

    state = EnhancedSecurityAssessmentState(
        objective=objective,
        target_info=target_info,
        max_iterations=max_iterations
    )

    return state.model_dump()


# Supervisor tools as explicit functions
def update_todo(state: dict, operation: str, todo_item: Optional[TodoItem] = None) -> dict:
    """
    Explicit tool for updating the TODO list.

    Operations:
    - add: Add a new TODO item
    - remove: Remove a TODO item by ID
    - update: Update an existing TODO item
    - prioritize: Reorder TODO items
    """
    if operation == "add" and todo_item:
        state["todo_list"].append(todo_item.model_dump())
    elif operation == "remove" and todo_item:
        state["todo_list"] = [
            item for item in state["todo_list"]
            if item.get("id") != todo_item.id
        ]
    elif operation == "update" and todo_item:
        for i, item in enumerate(state["todo_list"]):
            if item.get("id") == todo_item.id:
                state["todo_list"][i] = todo_item.model_dump()
                break
    elif operation == "prioritize":
        # Move high-priority items to the front
        high_priority = [i for i in state["todo_list"] if "HIGH" in i.get("task", "")]
        critical = [i for i in state["todo_list"] if "CRITICAL" in i.get("task", "")]
        others = [i for i in state["todo_list"]
                 if i not in high_priority and i not in critical]
        state["todo_list"] = critical + high_priority + others

    return state


def share_finding(state: dict, finding: Dict[str, Any], source_agent: str, target_agents: List[str]) -> dict:
    """
    Share a finding between agents.

    This implements the bonus challenge for agent information sharing.
    """
    shared = SharedFinding(
        source_agent=source_agent,
        target_agents=target_agents,
        finding_type=finding.get("type", "general"),
        data=finding
    )

    state["shared_findings"].append(shared.model_dump())

    # Add to target agents' shared findings
    for agent_id in target_agents:
        if agent_id in state["active_subagents"]:
            agent = state["active_subagents"][agent_id]
            if "shared_findings" not in agent:
                agent["shared_findings"] = []
            agent["shared_findings"].append(finding)

    return state


def spawn_validation_agent(state: dict, vulnerability: Vulnerability) -> Optional[AgentInfo]:
    """
    Automatically spawn a validation agent for critical vulnerabilities.

    This implements the bonus challenge for automatic validation.
    """
    if vulnerability.severity == Severity.CRITICAL:
        validation_agent = AgentInfo(
            id=f"validator_{vulnerability.name.lower().replace(' ', '_')}",
            name=f"Validation Agent for {vulnerability.name}",
            type="validator",
            task=f"Validate and confirm the {vulnerability.name} vulnerability",
            tools=["exploit_verification", "proof_of_concept", "write_file"],
            skills=["vulnerability_validation", "exploitation", "reporting"],
            status=TaskStatus.PENDING
        )

        # Add to active agents
        state["active_subagents"][validation_agent.id] = validation_agent.model_dump()

        # Add to validation queue
        state["validation_queue"].append(vulnerability.model_dump())

        return validation_agent

    return None


class ContextCompressor:
    """
    Context compression for managing conversation history.

    Part of context engineering to handle token limits.
    """

    @staticmethod
    def compress_findings(findings: List[Dict]) -> str:
        """Compress multiple findings into a summary."""
        if not findings:
            return "No findings yet."

        summary = f"Found {len(findings)} issues: "
        by_severity = {}
        for f in findings:
            sev = f.get("severity", "Unknown")
            by_severity[sev] = by_severity.get(sev, 0) + 1

        parts = [f"{count} {sev}" for sev, count in by_severity.items()]
        summary += ", ".join(parts)

        return summary

    @staticmethod
    def compress_logs(logs: List[SubagentLog], max_entries: int = 5) -> List[SubagentLog]:
        """Keep only the most recent and important log entries."""
        if len(logs) <= max_entries:
            return logs

        # Keep first, last, and any errors
        important = []
        important.append(logs[0])  # First
        important.extend([l for l in logs if l.error])  # Errors
        important.extend(logs[-max_entries+len(important):])  # Recent

        return important[:max_entries]


class SkillTemplate:
    """
    Skill templates for different agent types.

    These would normally be loaded from src/skills/ directory.
    """

    RECON_SKILLS = [
        "subdomain_discovery",
        "port_scanning",
        "technology_fingerprinting",
        "directory_enumeration",
        "information_gathering"
    ]

    SCANNER_SKILLS = [
        "vulnerability_scanning",
        "web_application_testing",
        "authentication_testing",
        "session_management_analysis",
        "input_validation_testing"
    ]

    EXPLOIT_SKILLS = [
        "exploitation",
        "proof_of_concept_development",
        "privilege_escalation",
        "lateral_movement",
        "persistence_techniques"
    ]

    VALIDATOR_SKILLS = [
        "vulnerability_validation",
        "false_positive_detection",
        "impact_assessment",
        "exploitability_analysis",
        "remediation_verification"
    ]

    @classmethod
    def get_skills_for_type(cls, agent_type: str) -> List[str]:
        """Get appropriate skills for an agent type."""
        mapping = {
            "recon": cls.RECON_SKILLS,
            "scanner": cls.SCANNER_SKILLS,
            "exploit": cls.EXPLOIT_SKILLS,
            "validator": cls.VALIDATOR_SKILLS
        }
        return mapping.get(agent_type, [])