#!/usr/bin/env python3
"""Basic test script to verify the system components."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")

    try:
        # Test state imports
        from src.agent.state import (
            SecurityAssessmentState,
            TodoItem,
            Vulnerability,
            TaskStatus,
            Severity,
        )
        print("✓ State models imported successfully")

        # Test tools imports
        from src.tools import (
            read_file,
            write_file,
            tool_registry,
            subdomain_enumerate,
        )
        print("✓ Tools imported successfully")

        # Test context imports
        from src.context import ContextManager
        print("✓ Context manager imported successfully")

        # Test agent imports
        from src.agent import (
            supervisor_node,
            run_subagent,
            create_assessment_graph,
        )
        print("✓ Agent components imported successfully")

        # Test utils imports
        from src.utils import AssessmentLogger
        print("✓ Utils imported successfully")

        return True

    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def test_state_creation():
    """Test state creation and models."""
    print("\nTesting state creation...")

    try:
        from src.agent.state import (
            create_initial_state,
            TodoItem,
            Vulnerability,
            TaskStatus,
            Severity,
        )

        # Create initial state
        state = create_initial_state("Test objective", max_iterations=10)
        assert state["objective"] == "Test objective"
        assert state["max_iterations"] == 10
        assert len(state["todo_list"]) == 0
        print("✓ Initial state created successfully")

        # Create a TODO item
        todo = TodoItem(
            id="test-1",
            task="Test task",
            status=TaskStatus.PENDING,
        )
        assert todo.id == "test-1"
        assert todo.status == TaskStatus.PENDING
        print("✓ TodoItem created successfully")

        # Create a vulnerability
        vuln = Vulnerability(
            name="Test Vulnerability",
            severity=Severity.HIGH,
            description="Test description",
        )
        assert vuln.severity == Severity.HIGH
        print("✓ Vulnerability created successfully")

        return True

    except Exception as e:
        print(f"✗ State creation error: {e}")
        return False


def test_tool_registry():
    """Test the tool registry system."""
    print("\nTesting tool registry...")

    try:
        from src.tools import tool_registry, initialize_registry

        # Initialize registry
        initialize_registry()

        # Check that tools are registered
        all_tools = tool_registry.list_all_tools()
        assert len(all_tools) > 0
        print(f"✓ Registry initialized with {len(all_tools)} tools")

        # Test getting tools by category
        recon_tools = tool_registry.get_tools_by_category("recon")
        assert len(recon_tools) > 0
        print(f"✓ Found {len(recon_tools)} recon tools")

        # Test getting tools for agent
        agent_tools = tool_registry.get_tools_for_agent(["recon", "web_testing"])
        assert len(agent_tools) > 0
        print(f"✓ Retrieved {len(agent_tools)} tools for agent")

        return True

    except Exception as e:
        print(f"✗ Tool registry error: {e}")
        return False


def test_mock_tools():
    """Test that mock security tools work."""
    print("\nTesting mock security tools...")

    try:
        from src.tools.mock_security_tools import (
            subdomain_enumerate,
            http_request,
            scan_port,
        )

        # Test subdomain enumeration
        subdomains = subdomain_enumerate.invoke({"target": "example.com"})
        assert isinstance(subdomains, list)
        assert len(subdomains) > 0
        print(f"✓ Subdomain enumeration returned {len(subdomains)} subdomains")

        # Test HTTP request
        response = http_request.invoke({"url": "http://example.com"})
        assert "status_code" in response
        assert response["status_code"] == 200
        print("✓ HTTP request tool working")

        # Test port scanning
        ports = scan_port.invoke({"ip": "192.168.1.1"})
        assert isinstance(ports, list)
        assert len(ports) > 0
        print(f"✓ Port scan returned {len(ports)} open ports")

        return True

    except Exception as e:
        print(f"✗ Mock tools error: {e}")
        return False


def test_context_manager():
    """Test the context manager for token counting."""
    print("\nTesting context manager...")

    try:
        from src.context import ContextManager
        from langchain_core.messages import HumanMessage, SystemMessage

        # Create context manager
        cm = ContextManager(model_name="gpt-4", max_tokens=1000)

        # Test token counting
        text = "This is a test message for token counting."
        tokens = cm.count_tokens(text)
        assert tokens > 0
        print(f"✓ Token counting working ({tokens} tokens)")

        # Test message token counting
        messages = [
            SystemMessage(content="You are a test assistant."),
            HumanMessage(content="Hello, how are you?"),
        ]
        total_tokens = cm.count_messages_tokens(messages)
        assert total_tokens > 0
        print(f"✓ Message token counting working ({total_tokens} tokens)")

        # Test budget checking
        within_budget, current, max_tok = cm.check_budget(messages, 1000)
        assert within_budget
        print(f"✓ Budget checking working ({current}/{max_tok} tokens)")

        return True

    except Exception as e:
        print(f"✗ Context manager error: {e}")
        return False


def test_graph_creation():
    """Test that the graph can be created."""
    print("\nTesting graph creation...")

    try:
        from src.agent.graph import create_assessment_graph

        # Create the graph
        graph = create_assessment_graph()
        assert graph is not None
        print("✓ Assessment graph created successfully")

        # Compile the graph
        from src.agent.graph import compile_graph
        app = compile_graph(graph, use_checkpointer=False)
        assert app is not None
        print("✓ Graph compiled successfully")

        return True

    except Exception as e:
        print(f"✗ Graph creation error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("BASIC SYSTEM TEST")
    print("=" * 60)

    tests = [
        test_imports,
        test_state_creation,
        test_tool_registry,
        test_mock_tools,
        test_context_manager,
        test_graph_creation,
    ]

    results = []
    for test in tests:
        result = test()
        results.append(result)

    print("\n" + "=" * 60)
    print("TEST RESULTS")
    print("=" * 60)

    passed = sum(results)
    total = len(results)

    print(f"\nPassed: {passed}/{total} tests")

    if passed == total:
        print("✓ All tests passed!")
        return 0
    else:
        print("✗ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())