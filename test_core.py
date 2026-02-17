#!/usr/bin/env python3
"""Core component tests that don't require external dependencies."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_state_models():
    """Test state models without external dependencies."""
    print("Testing state models...")

    try:
        from src.agent.state import (
            TaskStatus,
            Severity,
            TodoItem,
            Vulnerability,
            SubagentConfig,
            SupervisorDecision,
            create_initial_state,
        )

        # Test enums
        assert TaskStatus.PENDING.value == "pending"
        assert Severity.HIGH.value == "High"
        print("✓ Enums working correctly")

        # Test TodoItem
        todo = TodoItem(
            id="test-1",
            task="Test security scan",
            status=TaskStatus.PENDING,
            assigned_agent_name="scanner"
        )
        assert todo.id == "test-1"
        assert todo.task == "Test security scan"
        assert todo.status == TaskStatus.PENDING
        assert todo.assigned_agent_name == "scanner"
        print("✓ TodoItem model working")

        # Test Vulnerability
        vuln = Vulnerability(
            name="SQL Injection",
            severity=Severity.CRITICAL,
            description="SQL injection vulnerability found in login form",
            evidence_path="/scan/results/sqli.txt"
        )
        assert vuln.name == "SQL Injection"
        assert vuln.severity == Severity.CRITICAL
        assert "login form" in vuln.description
        print("✓ Vulnerability model working")

        # Test SubagentConfig
        config = SubagentConfig(
            name="web_scanner",
            system_prompt="You are a web vulnerability scanner",
            tools_required=["http_request", "check_sqli"],
            context_data="Focus on the login endpoint"
        )
        assert config.name == "web_scanner"
        assert len(config.tools_required) == 2
        print("✓ SubagentConfig model working")

        # Test SupervisorDecision
        decision = SupervisorDecision(
            next_action="create_subagent",
            reasoning="Need to scan for vulnerabilities",
            subagent_config=config
        )
        assert decision.next_action == "create_subagent"
        assert decision.subagent_config is not None
        print("✓ SupervisorDecision model working")

        # Test create_initial_state
        state = create_initial_state("Test the application at http://example.com", max_iterations=25)
        assert state["objective"] == "Test the application at http://example.com"
        assert state["max_iterations"] == 25
        assert state["iteration_count"] == 0
        assert len(state["todo_list"]) == 0
        assert len(state["vulnerabilities"]) == 0
        assert state["token_usage"]["total"] == 0
        print("✓ Initial state creation working")

        return True

    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_file_structure():
    """Test that all required files exist."""
    print("\nTesting file structure...")

    required_files = [
        "main.py",
        "pyproject.toml",
        ".env.example",
        "README.md",
        "requirements.txt",
        "src/__init__.py",
        "src/agent/__init__.py",
        "src/agent/state.py",
        "src/agent/supervisor.py",
        "src/agent/subagent.py",
        "src/agent/graph.py",
        "src/tools/__init__.py",
        "src/tools/file_tools.py",
        "src/tools/registry.py",
        "src/tools/mock_security_tools.py",
        "src/context/__init__.py",
        "src/context/manager.py",
        "src/utils/__init__.py",
        "src/utils/logging.py",
    ]

    base_dir = Path(__file__).parent
    missing = []

    for file_path in required_files:
        full_path = base_dir / file_path
        if not full_path.exists():
            missing.append(file_path)
            print(f"  ✗ Missing: {file_path}")
        else:
            print(f"  ✓ Found: {file_path}")

    if missing:
        print(f"\n✗ Missing {len(missing)} files")
        return False
    else:
        print(f"\n✓ All {len(required_files)} required files exist")
        return True


def test_config_files():
    """Test configuration files."""
    print("\nTesting configuration files...")

    try:
        # Test pyproject.toml
        import toml
        with open("pyproject.toml", "r") as f:
            config = toml.load(f)

        assert "project" in config
        assert config["project"]["name"] == "cyber-ai-supervisor"
        assert "langgraph" in str(config["project"]["dependencies"])
        print("✓ pyproject.toml is valid and contains required dependencies")

    except ImportError:
        # toml not installed, just check file exists
        with open("pyproject.toml", "r") as f:
            content = f.read()
            assert "langgraph" in content
            assert "langchain" in content
            print("✓ pyproject.toml exists and mentions required packages")
    except Exception as e:
        print(f"✗ Error reading pyproject.toml: {e}")
        return False

    # Test .env.example
    try:
        with open(".env.example", "r") as f:
            env_content = f.read()

        required_vars = [
            "OPENAI_API_KEY",
            "MODEL_NAME",
            "MAX_ITERATIONS",
            "TOKEN_BUDGET"
        ]

        for var in required_vars:
            assert var in env_content, f"Missing {var} in .env.example"

        print("✓ .env.example contains all required environment variables")
        return True

    except Exception as e:
        print(f"✗ Error reading .env.example: {e}")
        return False


def test_virtual_file_system_logic():
    """Test virtual file system logic without langchain decorators."""
    print("\nTesting virtual file system logic...")

    try:
        # Import just the VirtualFileSystem class
        from src.tools.file_tools import VirtualFileSystem

        # Create an in-memory file system
        vfs = VirtualFileSystem(use_temp_dir=False)

        # Test write
        result = vfs.write("test.txt", "Hello, World!")
        assert "written" in result.lower()
        print("✓ Virtual file write working")

        # Test read
        content = vfs.read("test.txt")
        assert content == "Hello, World!"
        print("✓ Virtual file read working")

        # Test edit
        result = vfs.edit("test.txt", "World", "Security Testing")
        assert "edited" in result.lower()
        content = vfs.read("test.txt")
        assert content == "Hello, Security Testing!"
        print("✓ Virtual file edit working")

        # Test list
        files = vfs.list_files()
        assert "test.txt" in files
        print("✓ Virtual file listing working")

        # Test file not found
        try:
            vfs.read("nonexistent.txt")
            assert False, "Should have raised FileNotFoundError"
        except FileNotFoundError:
            print("✓ File not found error working")

        return True

    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_readme_content():
    """Test that README contains essential information."""
    print("\nTesting README content...")

    try:
        with open("README.md", "r") as f:
            readme = f.read()

        essential_sections = [
            "# Cybersecurity AI Supervisor",
            "Architecture",
            "Installation",
            "Usage",
            "Project Structure",
            "Token Budget",
            "Supervisor",
            "Subagent",
            "LangGraph",
        ]

        missing = []
        for section in essential_sections:
            if section not in readme:
                missing.append(section)

        if missing:
            print(f"✗ README missing sections: {missing}")
            return False
        else:
            print(f"✓ README contains all {len(essential_sections)} essential sections")
            return True

    except Exception as e:
        print(f"✗ Error reading README: {e}")
        return False


def test_main_script():
    """Test that main.py can be imported and has required functions."""
    print("\nTesting main.py structure...")

    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("main", "main.py")
        main_module = importlib.util.module_from_spec(spec)

        # Check for required functions
        required_functions = [
            "parse_arguments",
            "load_environment",
            "run_demo_assessment",
            "main"
        ]

        # Don't execute, just check structure
        with open("main.py", "r") as f:
            main_content = f.read()

        for func_name in required_functions:
            if f"def {func_name}" not in main_content:
                print(f"✗ Missing function: {func_name}")
                return False

        print(f"✓ main.py contains all {len(required_functions)} required functions")

        # Check for argparse setup
        assert "argparse" in main_content
        assert "--target" in main_content
        assert "--max-iterations" in main_content
        assert "--demo" in main_content
        print("✓ Command-line argument parsing configured")

        return True

    except Exception as e:
        print(f"✗ Error checking main.py: {e}")
        return False


def main():
    """Run all core tests."""
    print("=" * 60)
    print("CORE COMPONENT TESTS")
    print("=" * 60)
    print("Testing components that don't require external dependencies\n")

    tests = [
        ("File Structure", test_file_structure),
        ("State Models", test_state_models),
        ("Configuration Files", test_config_files),
        ("Virtual File System", test_virtual_file_system_logic),
        ("README Content", test_readme_content),
        ("Main Script", test_main_script),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*40}")
        print(f"Running: {test_name}")
        print('='*40)
        result = test_func()
        results.append((test_name, result))

    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✅ All core component tests passed!")
        print("\nNote: Full integration tests require installing dependencies:")
        print("  pip install -r requirements.txt")
        return 0
    else:
        print(f"\n❌ {total - passed} tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())