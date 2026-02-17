"""Tool registry for managing and categorizing security testing tools."""

from typing import Dict, List, Any, Optional
from langchain_core.tools import BaseTool


class ToolRegistry:
    """Registry for managing security testing tools."""

    def __init__(self):
        """Initialize the tool registry."""
        self.tools: Dict[str, BaseTool] = {}
        self.categories: Dict[str, List[str]] = {
            "recon": [],
            "web_testing": [],
            "file_ops": [],
            "network": [],
            "exploitation": [],
            "reporting": [],
        }

    def register_tool(self, tool: BaseTool, categories: List[str]) -> None:
        """
        Register a tool with the registry.

        Args:
            tool: The tool to register
            categories: List of categories this tool belongs to
        """
        tool_name = tool.name
        self.tools[tool_name] = tool

        for category in categories:
            if category in self.categories:
                if tool_name not in self.categories[category]:
                    self.categories[category].append(tool_name)
            else:
                self.categories[category] = [tool_name]

    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """
        Get a specific tool by name.

        Args:
            tool_name: Name of the tool

        Returns:
            The tool if found, None otherwise
        """
        return self.tools.get(tool_name)

    def get_tools_by_category(self, category: str) -> List[BaseTool]:
        """
        Get all tools in a specific category.

        Args:
            category: The category name

        Returns:
            List of tools in that category
        """
        if category not in self.categories:
            return []

        tool_names = self.categories[category]
        return [self.tools[name] for name in tool_names if name in self.tools]

    def get_tools_for_agent(self, skill_list: List[str]) -> List[BaseTool]:
        """
        Get tools based on a list of skills/categories or specific tool names.

        Args:
            skill_list: List of skills, categories, or specific tool names

        Returns:
            List of tools matching the criteria
        """
        selected_tools = []
        selected_names = set()

        for skill in skill_list:
            # Check if it's a category
            if skill in self.categories:
                for tool in self.get_tools_by_category(skill):
                    if tool.name not in selected_names:
                        selected_tools.append(tool)
                        selected_names.add(tool.name)
            # Check if it's a specific tool name
            elif skill in self.tools:
                if skill not in selected_names:
                    selected_tools.append(self.tools[skill])
                    selected_names.add(skill)

        return selected_tools

    def list_all_tools(self) -> Dict[str, str]:
        """
        List all registered tools with their descriptions.

        Returns:
            Dictionary mapping tool names to descriptions
        """
        return {name: tool.description for name, tool in self.tools.items()}

    def list_categories(self) -> Dict[str, List[str]]:
        """
        List all categories and their tools.

        Returns:
            Dictionary mapping categories to tool names
        """
        return {cat: tools for cat, tools in self.categories.items() if tools}


# Global registry instance
tool_registry = ToolRegistry()


def initialize_registry():
    """Initialize the registry with all available tools."""
    from . import file_tools, mock_security_tools

    # Register file operation tools
    tool_registry.register_tool(file_tools.read_file, ["file_ops"])
    tool_registry.register_tool(file_tools.write_file, ["file_ops"])
    tool_registry.register_tool(file_tools.edit_file, ["file_ops"])
    tool_registry.register_tool(file_tools.list_files, ["file_ops"])

    # Register mock security tools
    tool_registry.register_tool(
        mock_security_tools.subdomain_enumerate, ["recon", "network"]
    )
    tool_registry.register_tool(
        mock_security_tools.http_request, ["web_testing", "recon"]
    )
    tool_registry.register_tool(mock_security_tools.scan_port, ["network", "recon"])
    tool_registry.register_tool(
        mock_security_tools.check_sqli, ["web_testing", "exploitation"]
    )
    tool_registry.register_tool(
        mock_security_tools.check_xss, ["web_testing", "exploitation"]
    )
    tool_registry.register_tool(
        mock_security_tools.check_directory_traversal, ["web_testing", "exploitation"]
    )
    tool_registry.register_tool(
        mock_security_tools.analyze_headers, ["web_testing", "recon"]
    )
    tool_registry.register_tool(
        mock_security_tools.fuzz_parameter, ["web_testing", "exploitation"]
    )