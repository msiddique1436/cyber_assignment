"""Mock security tools that return simulated data for safe testing."""

import random
from typing import List, Dict, Any
from langchain_core.tools import tool


@tool
def subdomain_enumerate(target: str) -> List[str]:
    """
    Enumerate subdomains for a target domain (simulated).

    Args:
        target: The target domain to enumerate

    Returns:
        List of discovered subdomains
    """
    # Simulate subdomain discovery
    common_subdomains = [
        "www", "api", "auth", "admin", "dev", "staging",
        "test", "beta", "mail", "ftp", "vpn", "portal",
        "app", "dashboard", "secure", "login", "cdn"
    ]

    # Randomly select some subdomains to "discover"
    discovered = random.sample(
        common_subdomains, min(random.randint(3, 8), len(common_subdomains))
    )

    return [f"{sub}.{target}" for sub in discovered]


@tool
def http_request(url: str) -> Dict[str, Any]:
    """
    Make an HTTP request to a URL (simulated).

    Args:
        url: The URL to request

    Returns:
        Dictionary with status code, headers, and body
    """
    # Simulate different responses based on URL patterns
    response = {
        "status_code": 200,
        "headers": {
            "Server": "nginx/1.18.0",
            "Content-Type": "text/html; charset=UTF-8",
            "X-Powered-By": "PHP/7.4.3",
        },
        "body": "",
    }

    if "admin" in url or "login" in url:
        response["body"] = """
        <html>
        <head><title>Login Page</title></head>
        <body>
            <form method="POST" action="/login">
                <input type="text" name="username" />
                <input type="password" name="password" />
                <input type="submit" value="Login" />
            </form>
        </body>
        </html>
        """
    elif "api" in url:
        response["headers"]["Content-Type"] = "application/json"
        response["body"] = '{"version": "1.0", "endpoints": ["/users", "/posts", "/comments"]}'
    else:
        response["body"] = """
        <html>
        <head><title>Test Application</title></head>
        <body>
            <h1>Welcome to Test Application</h1>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </body>
        </html>
        """

    # Randomly add some security headers (or lack thereof)
    if random.random() > 0.5:
        response["headers"]["X-Frame-Options"] = "SAMEORIGIN"
    if random.random() > 0.7:
        response["headers"]["X-XSS-Protection"] = "1; mode=block"

    return response


@tool
def scan_port(ip: str) -> List[Dict[str, Any]]:
    """
    Scan ports on a target IP (simulated).

    Args:
        ip: The IP address to scan

    Returns:
        List of open ports with service information
    """
    # Common ports and services
    common_ports = [
        {"port": 22, "service": "SSH", "version": "OpenSSH 7.4"},
        {"port": 80, "service": "HTTP", "version": "nginx 1.18.0"},
        {"port": 443, "service": "HTTPS", "version": "nginx 1.18.0"},
        {"port": 3306, "service": "MySQL", "version": "MySQL 5.7.31"},
        {"port": 5432, "service": "PostgreSQL", "version": "PostgreSQL 12.3"},
        {"port": 6379, "service": "Redis", "version": "Redis 5.0.9"},
        {"port": 8080, "service": "HTTP-Alt", "version": "Apache Tomcat 9.0.37"},
        {"port": 27017, "service": "MongoDB", "version": "MongoDB 4.2.8"},
    ]

    # Randomly select some ports to be "open"
    num_open = random.randint(2, 5)
    open_ports = random.sample(common_ports, num_open)

    return sorted(open_ports, key=lambda x: x["port"])


@tool
def check_sqli(url: str) -> Dict[str, Any]:
    """
    Check for SQL injection vulnerabilities (simulated).

    Args:
        url: The URL to test

    Returns:
        Dictionary with vulnerability information
    """
    result = {
        "vulnerable": False,
        "type": None,
        "payload": None,
        "evidence": None,
    }

    # Simulate finding SQLi in certain URL patterns
    if ("id=" in url or "user=" in url or "product=" in url) and random.random() > 0.6:
        result["vulnerable"] = True
        result["type"] = "Error-based SQL Injection"
        result["payload"] = "' OR '1'='1"
        result["evidence"] = "MySQL error: You have an error in your SQL syntax near..."

    return result


@tool
def check_xss(url: str) -> Dict[str, Any]:
    """
    Check for Cross-Site Scripting vulnerabilities (simulated).

    Args:
        url: The URL to test

    Returns:
        Dictionary with vulnerability information
    """
    result = {
        "vulnerable": False,
        "type": None,
        "payload": None,
        "location": None,
    }

    # Simulate finding XSS in certain URL patterns
    if ("search=" in url or "q=" in url or "name=" in url) and random.random() > 0.7:
        result["vulnerable"] = True
        result["type"] = "Reflected XSS"
        result["payload"] = "<script>alert('XSS')</script>"
        result["location"] = "Search parameter reflected without encoding"

    return result


@tool
def check_directory_traversal(url: str) -> Dict[str, Any]:
    """
    Check for directory traversal vulnerabilities (simulated).

    Args:
        url: The URL to test

    Returns:
        Dictionary with vulnerability information
    """
    result = {
        "vulnerable": False,
        "payload": None,
        "accessible_file": None,
    }

    # Simulate finding directory traversal in file parameters
    if ("file=" in url or "path=" in url or "doc=" in url) and random.random() > 0.5:
        result["vulnerable"] = True
        result["payload"] = "../../../etc/passwd"
        result["accessible_file"] = "/etc/passwd contents (simulated)"

    return result


@tool
def analyze_headers(url: str) -> Dict[str, Any]:
    """
    Analyze HTTP security headers (simulated).

    Args:
        url: The URL to analyze

    Returns:
        Dictionary with header analysis
    """
    # Simulate security header analysis
    headers_present = []
    headers_missing = []
    recommendations = []

    # Randomly determine which headers are present
    security_headers = {
        "X-Frame-Options": "Prevents clickjacking attacks",
        "X-Content-Type-Options": "Prevents MIME-sniffing",
        "X-XSS-Protection": "Enables XSS filter in browsers",
        "Strict-Transport-Security": "Enforces HTTPS connections",
        "Content-Security-Policy": "Controls resource loading",
    }

    for header, description in security_headers.items():
        if random.random() > 0.6:
            headers_present.append(header)
        else:
            headers_missing.append(header)
            recommendations.append(f"Add {header}: {description}")

    return {
        "headers_present": headers_present,
        "headers_missing": headers_missing,
        "recommendations": recommendations,
        "risk_level": "High" if len(headers_missing) > 3 else "Medium" if len(headers_missing) > 1 else "Low",
    }


@tool
def fuzz_parameter(url: str, parameter: str) -> List[Dict[str, Any]]:
    """
    Fuzz a parameter with various payloads (simulated).

    Args:
        url: The target URL
        parameter: The parameter to fuzz

    Returns:
        List of interesting responses
    """
    payloads = [
        {"payload": "'", "response": "SQL error", "interesting": True},
        {"payload": "<script>", "response": "Reflected in response", "interesting": True},
        {"payload": "../", "response": "Normal response", "interesting": False},
        {"payload": "{{7*7}}", "response": "49 in response", "interesting": True},
        {"payload": "${7*7}", "response": "Normal response", "interesting": False},
    ]

    # Randomly select some results
    num_results = random.randint(2, 4)
    results = random.sample(payloads, num_results)

    return [
        {
            "parameter": parameter,
            "payload": r["payload"],
            "response_snippet": r["response"],
            "interesting": r["interesting"],
        }
        for r in results
    ]