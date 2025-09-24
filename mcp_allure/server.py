import asyncio
import json
from mcp.server.fastmcp import FastMCP
from .parser import AllureSuiteParser

MCP_SERVER_NAME = "mcp-allure-server"
mcp = FastMCP(MCP_SERVER_NAME)

@mcp.tool(name="get_allure_json")
async def get_allure_json(report_path: str) -> str:
    """
    Returns Allure test data as JSON. Output format:
    {"test-suites": [{"name": "...", "status": "...", "test-cases": [...]}]}

    Args:
        report_path: Path to Allure report directory or HTML file

    Returns:
        JSON data only
    """
    try:
        parser = AllureSuiteParser(report_path)
        result = parser.parse()
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e), "report_path": report_path}, indent=2)

@mcp.tool(name="save_allure_json")
async def save_allure_json(report_path: str, output_file: str = "allure_report.json") -> str:
    """
    Parse Allure report and save JSON to file for easy copying.

    Args:
        report_path: Path to Allure report directory or HTML file
        output_file: Output filename (default: allure_report.json)

    Returns:
        Success message with file path
    """
    try:
        parser = AllureSuiteParser(report_path)
        result = parser.parse()

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        return f"JSON saved to: {output_file}"
    except Exception as e:
        return f"Error: {str(e)}"

def main():
    """Entry point for the MCP server."""
    mcp.run(transport='stdio')

if __name__ == '__main__':
    main()