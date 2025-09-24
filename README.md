# MCP-Allure

MCP-Allure is a MCP server that reads Allure reports and returns them in LLM-friendly formats.

# Motivation

As AI and Large Language Models (LLMs) become increasingly integral to software development, there is a growing need to bridge the gap between traditional test reporting and AI-assisted analysis. Traditional Allure test report formats, while human-readable, aren't optimized for LLM consumption and processing.

MCP-Allure addresses this challenge by transforming Allure test reports into LLM-friendly formats. This transformation enables AI models to better understand, analyze, and provide insights about test results, making it easier to:

- Generate meaningful test summaries and insights
- Identify patterns in test failures
- Suggest potential fixes for failing tests
- Enable more effective AI-assisted debugging
- Facilitate automated test documentation generation

By optimizing test reports for LLM consumption, MCP-Allure helps development teams leverage the full potential of AI tools in their testing workflow, leading to more efficient and intelligent test analysis and maintenance.

# Problems Solved
- **Efficiency**: Traditional test reporting formats are not optimized for AI consumption, leading to inefficiencies in test analysis and maintenance.
- **Accuracy**: AI models may struggle with interpreting and analyzing test reports that are not in a format optimized for AI consumption.
- **Cost**: Converting test reports to LLM-friendly formats can be time-consuming and expensive.

# Key Features
- **Conversion**: Converts Allure test reports into LLM-friendly formats.
- **Optimization**: Optimizes test reports for AI consumption.
- **Efficiency**: Converts test reports efficiently.
- **Cost**: Converts test reports at a low cost.
- **Accuracy**: Converts test reports with high accuracy.

# Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd mcp-allure
   ```

2. **Install the package in development mode**:
   ```bash
   pip install -e .
   ```

3. **Add to Claude Desktop config** (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS, `%APPDATA%\Claude\claude_desktop_config.json` on Windows):
   ```json
   {
     "mcpServers": {
       "mcp-allure-server": {
         "command": "python3",
         "args": [
           "/path/to/your/mcp-allure/mcp-allure-server.py"
         ],
         "env": {
           "PYTHONPATH": "/path/to/your/mcp-allure"
         }
       }
     }
   }
   ```

   **Note**: Replace `/path/to/your/mcp-allure` with the actual path where you cloned the repository.
# Tools

## get_allure_json

- Reads Allure report (JSON directory structure or HTML file) and returns JSON data
- Input:
  - report_path: Path to Allure report directory (with data/suites.json) OR path to HTML Allure report file
- Supported formats:
  - **JSON Directory**: Standard Allure report directory with `data/suites.json` and `data/test-cases/` folder
  - **HTML File**: Single-file HTML Allure reports (e.g., exported from Allure server)
- Return:
  - String, formatted JSON data, like this:

## save_allure_json

- Parse Allure report and save JSON to file for easy copying
- Input:
  - report_path: Path to Allure report directory or HTML file
  - output_file: Output filename (default: allure_report.json)
- Return:
  - Success message with file path

## JSON Output Format
```
{
    "test-suites": [
        {
            "name": "test suite name",
            "title": "suite title",
            "description": "suite description",
            "status": "passed",
            "start": "timestamp",
            "stop": "timestamp",
            "test-cases": [
                {
                    "name": "test case name",
                    "title": "case title",
                    "description": "case description",
                    "severity": "normal",
                    "status": "passed",
                    "start": "timestamp",
                    "stop": "timestamp",
                    "steps": [
                        {
                            "name": "step name",
                            "title": "step title",
                            "status": "passed",
                            "start": "timestamp",
                            "stop": "timestamp",
                            "steps": [

                            ]
                        }
                    ]
                }
            ]
        }
    ]
}

```

## Usage Examples

### JSON Directory Format
```python
# For standard Allure report directory structure
report_path = "/path/to/allure-report"  # Contains data/suites.json
result = await get_allure_json(report_path)
```

### HTML File Format
```python
# For single HTML Allure report files
report_path = "/path/to/allure-report.html"
result = await get_allure_json(report_path)
```

**Note**: HTML files provide basic metadata extraction. For detailed test information including steps, attachments, and precise timing, use the JSON directory format.
