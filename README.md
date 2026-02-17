# Cybersecurity AI Supervisor with LangGraph

An automated penetration testing system built using LangGraph for orchestration and LangChain for agent management. This system implements a supervisor-style architecture where a lead AI agent delegates security testing tasks to specialized subagents.

## Architecture Overview

### Supervisor → Subagent → Tool Pattern

The system follows a hierarchical architecture:

1. **Supervisor Node (Planner)**: Analyzes the current state, manages the TODO list, and delegates tasks
2. **Task Execution Node (Subagent)**: Receives specific tasks and toolsets, executes security tests
3. **Tool Node**: Provides simulated security testing capabilities (safe mock tools)

```
    ┌─────────────┐
    │ SUPERVISOR  │◄────────┐
    │             │         │
    │ - Analyze   │         │
    │ - Plan      │         │
    │ - Delegate  │         │
    └─────┬───────┘         │
          │                 │
          ▼                 │
    ┌─────────────┐         │
    │  SUBAGENT   │─────────┘
    │             │
    │ - Execute   │
    │ - Test      │
    │ - Report    │
    └─────────────┘
```

## Key Features

### Dynamic Subagent Generation
- The Supervisor dynamically generates prompts and assigns specific toolsets to subagents at runtime
- Each subagent receives a tailored system prompt and context data
- Tools are allocated based on the specific task requirements

### Token Budget Management
- Implements a 4096 token budget system for subagents
- Uses `tiktoken` for accurate token counting
- Provides history trimming and summarization to stay within budget
- Tracks token usage per agent and globally

### Simulated Security Tools
- All security tools return mock data for safety
- Includes tools for:
  - Reconnaissance (subdomain enumeration, port scanning)
  - Web testing (HTTP requests, header analysis)
  - Vulnerability detection (SQLi, XSS, directory traversal)
  - File operations (virtual file system)

### Observability
- Optional Langfuse integration for tracing
- Comprehensive logging system
- Detailed execution reports
- Token usage tracking

## Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -e .
# or
pip install langgraph langchain langchain-openai langfuse pydantic tiktoken python-dotenv
```

3. Create a `.env` file from the example:
```bash
cp .env.example .env
```

4. Add your OpenAI API key to the `.env` file:
```
OPENAI_API_KEY=your-api-key-here
```

## Usage

### Basic Usage

Run a demo assessment:
```bash
python main.py --demo
```

Run an assessment on a target:
```bash
python main.py --target http://example.com --max-iterations 30
```

### Command Line Options

- `--target`: Target URL or system to assess (default: http://localhost:3000)
- `--max-iterations`: Maximum iterations for the assessment (default: 20)
- `--token-budget`: Token budget for the assessment (default: 4096)
- `--model`: OpenAI model to use (default: gpt-4o-mini)
- `--log-level`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `--no-langfuse`: Disable Langfuse tracing
- `--show-graph`: Show the graph structure and exit
- `--demo`: Run a demo assessment with predefined target

### Example Commands

Show the graph structure:
```bash
python main.py --show-graph
```

Run with debug logging:
```bash
python main.py --target http://testsite.com --log-level DEBUG
```

Run with a different model:
```bash
python main.py --target http://api.example.com --model gpt-4
```

## Project Structure

```
├── src/
│   ├── agent/          # Core agent components
│   │   ├── state.py    # State management and models
│   │   ├── supervisor.py # Supervisor logic
│   │   ├── subagent.py # Subagent execution
│   │   └── graph.py    # LangGraph assembly
│   ├── tools/          # Security testing tools
│   │   ├── file_tools.py # Virtual file system
│   │   ├── registry.py # Tool registry system
│   │   └── mock_security_tools.py # Simulated tools
│   ├── context/        # Token management
│   │   └── manager.py  # Context and token budget
│   └── utils/          # Utilities
│       └── logging.py  # Logging system
└── main.py             # Entry point
```

## How It Works

### 1. Initialization
- The system starts with an objective (e.g., "Test http://example.com")
- An initial state is created with empty TODO list and vulnerability list

### 2. Supervisor Planning
- The Supervisor analyzes the current state
- Creates or updates the TODO list
- Decides whether to:
  - Create a subagent for a specific task
  - Update the plan
  - Finish the assessment

### 3. Subagent Execution
- When a subagent is created, it receives:
  - A specific task description
  - A tailored system prompt
  - Access to relevant tools
- The subagent executes using a ReAct-style approach
- Results are logged and vulnerabilities are extracted

### 4. State Updates
- Subagent results update the global state
- TODO items are marked as completed
- Vulnerabilities are added to the findings list
- Token usage is tracked

### 5. Iteration
- The system loops between Supervisor and Subagent nodes
- Continues until:
  - Maximum iterations reached
  - Token budget exhausted
  - Supervisor decides to finish

### 6. Final Report
- A comprehensive report is generated
- Includes all vulnerabilities found
- Provides remediation recommendations
- Shows execution statistics

## Token Budget Strategy

The system implements several strategies to manage token usage:

1. **Budget Allocation**: Each subagent gets a portion of the total budget (default: 2048 tokens)
2. **Message Trimming**: Older messages are summarized or dropped when approaching limits
3. **Context Compression**: Tool outputs are truncated if too long
4. **Usage Tracking**: Per-agent and total usage is monitored

## Security Considerations

- **Mock Tools Only**: All security tools return simulated data
- **Virtual File System**: File operations are isolated to a temporary directory
- **No Real Exploitation**: The system cannot perform actual attacks
- **Educational Purpose**: Designed for learning and demonstration

## Output

The system generates:
1. **Console Output**: Real-time progress and findings
2. **Assessment Report**: Saved as `assessment_[target].txt`
3. **Log Files**: Detailed logs in `logs/` directory
4. **Token Usage Report**: Breakdown of token consumption

## Extending the System

### Adding New Tools

1. Create tool functions in `src/tools/`:
```python
@tool
def my_new_tool(param: str) -> str:
    """Tool description."""
    return "result"
```

2. Register in `src/tools/registry.py`:
```python
tool_registry.register_tool(my_new_tool, ["category"])
```

### Custom Subagent Types

Modify `src/agent/supervisor.py` to create specialized subagent configurations:
```python
subagent_config = SubagentConfig(
    name="custom_agent",
    system_prompt="Specialized prompt",
    tools_required=["tool1", "tool2"],
    context_data="Additional context"
)
```

## Limitations

- Uses mock data - not suitable for real penetration testing
- Token budget may limit complex assessments
- Requires OpenAI API access
- Simulated vulnerabilities may not reflect real-world scenarios

## License

This project is for educational purposes. Use responsibly and ethically.

## Contributing

Contributions are welcome! Please ensure:
- Code follows the existing structure
- Mock tools remain safe (no real exploitation)
- Documentation is updated
- Tests are included where applicable