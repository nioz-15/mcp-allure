"""
MCP-Allure: MCP server that reads Allure reports and returns them in LLM-friendly formats.
"""

__version__ = "1.0.0"
__author__ = "MCP-Allure Contributors"
__description__ = "MCP server that reads Allure reports and returns them in LLM-friendly formats"

from .parser import AllureSuiteParser, parse_allure_suite

__all__ = ["AllureSuiteParser", "parse_allure_suite"]