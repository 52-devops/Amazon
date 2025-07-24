"""
Simple login tool for Amazon automation using LangGraph.
"""

import os
import json
from typing import Dict, Any
from langchain_core.tools import tool
from playwright_utils import AmazonAutomation


@tool
def check_login_status() -> str:
    """Check if user is currently logged in to Amazon.
    
    Returns:
        String describing the current login status.
    """
    try:
        automation = AmazonAutomation()
        result = automation.validate_session_simple()
        
        if result["valid"]:
            return f"✓ Logged in as: {result['account_name']}"
        else:
            return f"✗ Not logged in: {result['error']}"
    except Exception as e:
        return f"✗ Error checking login: {str(e)}"


@tool
def start_login_process() -> str:
    """Start interactive login process for Amazon.
    
    Returns:
        String describing the login process result.
    """
    try:
        automation = AmazonAutomation()
        success = automation.create_interactive_session(headless=False)
        
        if success:
            # Verify the login worked
            result = automation.validate_session_simple()
            if result["valid"]:
                return f"✓ Login successful! Logged in as: {result['account_name']}"
            else:
                return "✗ Login session created but validation failed"
        else:
            return "✗ Login process failed"
    except Exception as e:
        return f"✗ Login error: {str(e)}"


@tool
def logout() -> str:
    """Clear the current Amazon session (logout).
    
    Returns:
        String describing the logout result.
    """
    try:
        session_dir = "./browser_session"
        cookie_file = os.path.join(session_dir, "cookies.json")
        metadata_file = os.path.join(session_dir, "metadata.json")
        
        files_removed = []
        
        if os.path.exists(cookie_file):
            os.remove(cookie_file)
            files_removed.append("cookies.json")
        
        if os.path.exists(metadata_file):
            os.remove(metadata_file)
            files_removed.append("metadata.json")
        
        if files_removed:
            return f"✓ Logged out successfully (removed {', '.join(files_removed)})"
        else:
            return "✓ No active session to logout from"
    except Exception as e:
        return f"✗ Logout error: {str(e)}"


# List of all login tools for the agent
LOGIN_TOOLS = [
    check_login_status,
    start_login_process,
    logout
]


if __name__ == "__main__":
    # Simple test
    print("=== Simple Login Tools Test ===")
    print(f"Status: {check_login_status.invoke({})}")
    print("\nAvailable tools:")
    for tool in LOGIN_TOOLS:
        print(f"  - {tool.name}: {tool.description}") 