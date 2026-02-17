"""LangGraph implementation for the security assessment system."""

from typing import Dict, Any, List, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import SecurityAssessmentState, create_initial_state
from .supervisor import supervisor_node
from .subagent import run_subagent, update_state_with_subagent_results
from ..tools.registry import tool_registry, initialize_registry


def subagent_node(state: SecurityAssessmentState) -> Dict[str, Any]:
    """
    Subagent execution node that runs tasks delegated by the supervisor.

    Args:
        state: Current assessment state

    Returns:
        Updated state dictionary
    """
    # Get current subagent configuration
    config = state.get("current_subagent_config")

    if not config:
        # No subagent to run
        return state

    # Get tools for the subagent
    tools = tool_registry.get_tools_for_agent(config.tools_required)

    if not tools:
        # Log error if no tools available
        state["subagent_logs"].append(
            f"[ERROR] No tools available for subagent {config.name} with requirements: {config.tools_required}"
        )
        return state

    # Run the subagent
    result = run_subagent(
        task=config.context_data or "Execute assigned security test",
        tools=tools,
        context_data=config.context_data or "",
        system_prompt=config.system_prompt,
        model_name="gpt-4o-mini",
        temperature=0.7,
        max_iterations=10,
        token_budget=2048,  # Half of total budget for safety
    )

    # Update state with results
    state = update_state_with_subagent_results(state, config.name, result)

    # Clear current subagent config
    state["current_subagent_config"] = None

    return state


def should_continue(state: SecurityAssessmentState) -> Literal["subagent", "end"]:
    """
    Conditional edge function to determine next step.

    Args:
        state: Current assessment state

    Returns:
        Next node to execute
    """
    decision = state.get("supervisor_decision")

    if not decision:
        return "end"

    if decision.next_action == "finish":
        return "end"

    if decision.next_action == "create_subagent" and state.get("current_subagent_config"):
        return "subagent"

    # For update_plan, loop back to supervisor
    return "supervisor"


def create_assessment_graph() -> StateGraph:
    """
    Create the main assessment graph.

    Returns:
        Configured StateGraph
    """
    # Initialize the tool registry
    initialize_registry()

    # Create the graph
    graph = StateGraph(SecurityAssessmentState)

    # Add nodes
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("subagent", subagent_node)

    # Set entry point
    graph.set_entry_point("supervisor")

    # Add edges
    graph.add_conditional_edges(
        "supervisor",
        should_continue,
        {
            "subagent": "subagent",
            "end": END,
            "supervisor": "supervisor",
        }
    )

    # Loop back from subagent to supervisor
    graph.add_edge("subagent", "supervisor")

    return graph


def compile_graph(graph: StateGraph, use_checkpointer: bool = False):
    """
    Compile the graph with optional checkpointing.

    Args:
        graph: The StateGraph to compile
        use_checkpointer: Whether to use memory checkpointing

    Returns:
        Compiled graph
    """
    if use_checkpointer:
        checkpointer = MemorySaver()
        return graph.compile(checkpointer=checkpointer)
    else:
        return graph.compile()


def run_security_assessment(
    objective: str,
    max_iterations: int = 50,
    use_langfuse: bool = False,
) -> Dict[str, Any]:
    """
    Run a complete security assessment.

    Args:
        objective: The assessment objective
        max_iterations: Maximum iterations to run
        use_langfuse: Whether to enable Langfuse tracing

    Returns:
        Final assessment state
    """
    # Set up Langfuse if requested
    if use_langfuse:
        try:
            from langfuse.callback import CallbackHandler
            langfuse_handler = CallbackHandler()
            callbacks = [langfuse_handler]
        except ImportError:
            print("Langfuse not installed, continuing without tracing")
            callbacks = []
    else:
        callbacks = []

    # Create initial state
    initial_state = create_initial_state(objective, max_iterations)

    # Create and compile the graph
    graph = create_assessment_graph()
    app = compile_graph(graph, use_checkpointer=True)

    # Run the graph
    config = {"callbacks": callbacks} if callbacks else {}

    try:
        final_state = app.invoke(initial_state, config)
        return final_state
    except Exception as e:
        print(f"Error during assessment: {e}")
        return {
            **initial_state,
            "final_report": f"Assessment failed with error: {str(e)}",
        }


def create_simple_graph_visualization() -> str:
    """
    Create a simple text visualization of the graph structure.

    Returns:
        ASCII art representation of the graph
    """
    visualization = """
    Security Assessment Graph Structure
    ====================================

    ┌─────────────┐
    │    START    │
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐         ┌─────────────┐
    │ SUPERVISOR  │◄────────│  SUBAGENT   │
    │             │         │             │
    │ - Analyze   │         │ - Execute   │
    │ - Plan      │         │ - Test      │
    │ - Delegate  │────────▶│ - Report    │
    └─────┬───────┘         └─────────────┘
          │
          │ (finish)
          ▼
    ┌─────────────┐
    │     END     │
    │             │
    │ Final Report│
    └─────────────┘

    Edges:
    - START → SUPERVISOR
    - SUPERVISOR → SUBAGENT (create_subagent)
    - SUPERVISOR → END (finish)
    - SUBAGENT → SUPERVISOR (always)
    - SUPERVISOR → SUPERVISOR (update_plan)
    """
    return visualization