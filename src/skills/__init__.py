"""Skill templates for specialized agents.

Skills define the capabilities and behavior patterns for different agent types.
They include prompts, tool preferences, and success criteria.
"""

from typing import Dict, List, Any


class SkillLoader:
    """Load and manage agent skills."""

    @staticmethod
    def load_skill(skill_name: str) -> Dict[str, Any]:
        """Load a skill template by name."""
        skills = {
            "sql_injection_expert": {
                "prompt": """You are an SQL injection specialist. Your expertise includes:
                - Time-based blind SQLi
                - Error-based SQLi
                - Union-based SQLi
                - Boolean-based blind SQLi
                Test thoroughly but safely.""",
                "required_tools": ["http_request", "check_sqli", "write_file"],
                "success_criteria": "Identify all SQL injection points with proof of concept",
                "constraints": "Do not extract sensitive data, only prove vulnerability"
            },
            "reconnaissance_specialist": {
                "prompt": """You are a reconnaissance specialist focused on information gathering:
                - Enumerate all subdomains
                - Identify technologies in use
                - Map the attack surface
                - Discover hidden endpoints
                Document everything you find.""",
                "required_tools": ["subdomain_enumerate", "scan_port", "http_request", "write_file"],
                "success_criteria": "Complete attack surface mapping with technology stack identified",
                "constraints": "Passive reconnaissance only, no aggressive scanning"
            },
            "authentication_tester": {
                "prompt": """You are an authentication and session management expert:
                - Test login mechanisms for weaknesses
                - Analyze password policies
                - Check for session fixation
                - Test multi-factor authentication
                Focus on logic flaws and misconfigurations.""",
                "required_tools": ["http_request", "analyze_headers", "write_file"],
                "success_criteria": "Complete authentication assessment with bypass attempts",
                "constraints": "Do not perform brute force attacks"
            },
            "vulnerability_validator": {
                "prompt": """You are a vulnerability validation specialist:
                - Independently verify reported vulnerabilities
                - Develop proof-of-concept exploits
                - Assess real-world impact
                - Eliminate false positives
                Provide evidence for all confirmed findings.""",
                "required_tools": ["http_request", "execute_verification", "write_file"],
                "success_criteria": "Validate or refute vulnerability with concrete evidence",
                "constraints": "Minimize impact on target system"
            }
        }
        return skills.get(skill_name, {})