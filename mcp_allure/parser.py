import json
import os
import re
import base64
from typing import Dict, List, Any
from bs4 import BeautifulSoup

class AllureSuiteParser:
    def __init__(self, allure_report_path: str, testcase_status=None):
        """Initialize parser with allure report directory or HTML file path"""
        self.report_path = allure_report_path
        self.testcase_status = testcase_status

        # Check if it's an HTML file or directory
        if allure_report_path.endswith('.html'):
            self.is_html_report = True
            self.html_file = allure_report_path
            if not os.path.exists(allure_report_path):
                raise FileNotFoundError(f"HTML report file not found: {allure_report_path}")
        else:
            self.is_html_report = False
            self.data_dir = os.path.join(allure_report_path, 'data')
            self.suites_file = os.path.join(self.data_dir, 'suites.json')
            self.test_cases_dir = os.path.join(self.data_dir, 'test-cases')

            if not os.path.exists(self.suites_file):
                raise FileNotFoundError(f"Suites file not found: {self.suites_file}")

    def parse(self) -> Dict[str, Any]:
        """Parse suites.json and test cases OR HTML file to return formatted data"""
        if self.is_html_report:
            return self._parse_html_report()
        else:
            with open(self.suites_file, 'r', encoding='utf-8') as f:
                suites_data = json.load(f)

            result = {
                "test-suites": self._parse_suites(suites_data.get('children', []))
            }

            return result

    def _parse_suites(self, suites: List) -> List[Dict[str, Any]]:
        """Parse test suites information"""
        parsed_suites = []

        for suite in suites:
            # Extract suite information
            suite_info = {
                "name": suite.get('name', ''),
                "description": "",  # No description in suites.json
                "status": "passed",  # Default status
                "start": "",  # Will be updated from test cases
                "stop": "",  # Will be updated from test cases
                "test-cases": []
            }

            # Process test cases in this suite
            if 'children' in suite:
                for child in suite['children']:
                    if 'children' in child:
                        # This is a sub-suite
                        sub_suites = self._parse_suites([child])
                        if sub_suites:
                            parsed_suites.extend(sub_suites)
                    else:
                        # This is a test case
                        test_case = self._parse_test_case(child)
                        if test_case:
                            suite_info['test-cases'].append(test_case)

                            # Update suite timestamps
                            if test_case['start'] and (not suite_info['start'] or int(test_case['start']) < int(suite_info['start'])):
                                suite_info['start'] = test_case['start']
                            if test_case['stop'] and (not suite_info['stop'] or int(test_case['stop']) > int(suite_info['stop'])):
                                suite_info['stop'] = test_case['stop']

            if suite_info['test-cases']:
                parsed_suites.append(suite_info)

        return parsed_suites

    def _parse_test_case(self, case: Dict) -> Dict[str, Any]:
        """Parse test case information - only essential fields"""
        case_uid = case.get('uid', '')
        if not case_uid:
            return None

        case_file = os.path.join(self.test_cases_dir, f"{case_uid}.json")
        if not os.path.exists(case_file):
            return None

        with open(case_file, 'r', encoding='utf-8') as f:
            case_data = json.load(f)

        # Build minimal test case with only essential fields
        test_case = {
            "name": case_data.get('fullName', ''),
            "title": case_data.get('name', ''),  # Use 'name' field for title
            "description": case_data.get('description', ''),
            "severity": self._get_severity(case_data.get('labels', [])),
            "status": case_data.get('status', ''),
            "start": str(case_data.get('time', {}).get('start', '')),
            "stop": str(case_data.get('time', {}).get('stop', '')),
            "steps": self._parse_steps_minimal(case_data.get('testStage', {}).get('steps', []))
        }

        # Add status message and trace only if test failed/broken
        status = case_data.get('status', '')
        if status in ['failed', 'broken']:
            status_message = case_data.get('statusMessage', '')
            status_trace = case_data.get('statusTrace', '')
            if status_message:
                test_case['statusMessage'] = status_message
            if status_trace:
                test_case['statusTrace'] = status_trace

        return test_case

    def _get_severity(self, labels: List) -> str:
        """Extract severity from labels"""
        for label in labels:
            if label.get('name') == 'severity':
                return label.get('value', 'normal')
        return 'normal'

    def _parse_steps_minimal(self, steps: List) -> List[Dict[str, Any]]:
        """Parse test steps information - minimal version"""
        parsed_steps = []

        for step in steps:
            step_info = {
                "name": step.get('name', ''),
                "title": step.get('title', ''),
                "status": step.get('status', '')
            }

            # Only include timing if available
            start_time = step.get('time', {}).get('start', '')
            stop_time = step.get('time', {}).get('stop', '')
            if start_time:
                step_info['start'] = str(start_time)
            if stop_time:
                step_info['stop'] = str(stop_time)

            # Recursively parse nested steps (minimal)
            nested_steps = step.get('steps', [])
            if nested_steps:
                step_info['steps'] = self._parse_steps_minimal(nested_steps)

            parsed_steps.append(step_info)

        return parsed_steps

    def _parse_html_report(self) -> Dict[str, Any]:
        """Parse HTML Allure report and extract embedded JSON data"""
        with open(self.html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # Extract embedded Allure data from d() function calls
        try:
            suites_data, test_cases_data = self._extract_embedded_allure_data(html_content)

            if suites_data and test_cases_data:
                # Parse using the embedded JSON data (same as directory format)
                return {
                    "test-suites": self._parse_suites_from_embedded_data(suites_data, test_cases_data)
                }
        except Exception as e:
            print(f"Error extracting embedded data: {e}")

        # Fallback to basic parsing if embedded data extraction fails
        return self._parse_html_basic(html_content)

    def _extract_embedded_allure_data(self, html_content: str):
        """Extract embedded Allure JSON data from HTML - optimized for large files"""
        suites_data = None
        test_cases_data = {}

        # Find suites.json first (most important)
        suites_pattern = r'd\([\'"]data/suites\.json[\'"],[\s]*[\'"]([^\'"]*)[\'"]'
        suites_match = re.search(suites_pattern, html_content)

        if suites_match:
            try:
                encoded_data = suites_match.group(1)
                decoded_data = base64.b64decode(encoded_data + '==')
                decoded_str = decoded_data.decode('utf-8', errors='ignore')
                if decoded_str.strip().startswith('{'):
                    suites_data = json.loads(decoded_str)
            except Exception:
                pass

        # Extract test cases more efficiently
        test_case_pattern = r'd\([\'"]data/test-cases/([^\'"]*)\.json[\'"],[\s]*[\'"]([^\'"]*)[\'"]'

        # Process in chunks to avoid memory issues
        chunk_size = 1000000  # 1MB chunks
        for i in range(0, len(html_content), chunk_size):
            chunk = html_content[i:i + chunk_size + 1000]  # Overlap to avoid cutting patterns
            matches = re.finditer(test_case_pattern, chunk)

            for match in matches:
                test_case_uid = match.group(1)
                encoded_data = match.group(2)

                # Skip if we already have this test case
                if test_case_uid in test_cases_data:
                    continue

                try:
                    decoded_data = base64.b64decode(encoded_data + '==')
                    decoded_str = decoded_data.decode('utf-8', errors='ignore')
                    if decoded_str.strip().startswith('{'):
                        test_cases_data[test_case_uid] = json.loads(decoded_str)
                except Exception:
                    continue

        return suites_data, test_cases_data

    def _parse_suites_from_embedded_data(self, suites_data: Dict, test_cases_data: Dict) -> List[Dict[str, Any]]:
        """Parse suites using embedded JSON data"""
        parsed_suites = []

        # Process the root suite and its children
        if 'children' in suites_data:
            for child in suites_data['children']:
                if 'uid' in child:
                    # This is a test case
                    test_case = self._parse_embedded_test_case(child, test_cases_data)
                    if test_case:
                        # Create a suite for this test case or group them logically
                        suite_name = self._extract_suite_name_from_test(test_case)
                        existing_suite = None

                        # Find existing suite with same name
                        for suite in parsed_suites:
                            if suite['name'] == suite_name:
                                existing_suite = suite
                                break

                        if existing_suite:
                            existing_suite['test-cases'].append(test_case)
                            self._update_suite_times(existing_suite, test_case)
                        else:
                            # Create new suite
                            new_suite = {
                                "name": suite_name,
                                "description": f"Test suite: {suite_name}",
                                "status": "passed",  # Will be updated based on test results
                                "start": test_case.get('start', ''),
                                "stop": test_case.get('stop', ''),
                                "test-cases": [test_case]
                            }
                            parsed_suites.append(new_suite)

        # Update suite statuses based on test case results
        for suite in parsed_suites:
            self._update_suite_status(suite)

        return parsed_suites

    def _parse_embedded_test_case(self, suite_child: Dict, test_cases_data: Dict) -> Dict[str, Any]:
        """Parse a test case from embedded data - only essential fields"""
        test_uid = suite_child.get('uid')
        if not test_uid or test_uid not in test_cases_data:
            return None

        # Get detailed test case data
        test_data = test_cases_data[test_uid]

        # Build minimal test case with only essential fields
        test_case = {
            "name": test_data.get('fullName', test_data.get('name', '')),
            "title": test_data.get('name', ''),
            "description": test_data.get('description', ''),
            "severity": self._get_severity(test_data.get('labels', [])),
            "status": test_data.get('status', ''),
            "start": str(test_data.get('time', {}).get('start', '')),
            "stop": str(test_data.get('time', {}).get('stop', '')),
            "steps": self._parse_steps_minimal(test_data.get('testStage', {}).get('steps', []))
        }

        # Add status message and trace only if test failed/broken
        status = test_data.get('status', '')
        if status in ['failed', 'broken']:
            status_message = test_data.get('statusMessage', '')
            status_trace = test_data.get('statusTrace', '')
            if status_message:
                test_case['statusMessage'] = status_message
            if status_trace:
                test_case['statusTrace'] = status_trace

        return test_case

    def _extract_suite_name_from_test(self, test_case: Dict) -> str:
        """Extract suite name from test case"""
        # Look for suite information in test name
        full_name = test_case.get('name', '')
        if ':' in full_name:
            return full_name.split(':')[0].strip()

        return 'Test Suite'

    def _update_suite_times(self, suite: Dict, test_case: Dict):
        """Update suite start/stop times based on test case"""
        test_start = test_case.get('start', '')
        test_stop = test_case.get('stop', '')

        if test_start:
            if not suite['start'] or (suite['start'] and int(test_start) < int(suite['start'])):
                suite['start'] = test_start

        if test_stop:
            if not suite['stop'] or (suite['stop'] and int(test_stop) > int(suite['stop'])):
                suite['stop'] = test_stop

    def _update_suite_status(self, suite: Dict):
        """Update suite status based on test case results"""
        test_cases = suite.get('test-cases', [])
        if not test_cases:
            return

        statuses = [tc.get('status', '') for tc in test_cases]

        if 'failed' in statuses:
            suite['status'] = 'failed'
        elif 'broken' in statuses:
            suite['status'] = 'broken'
        elif 'skipped' in statuses:
            suite['status'] = 'skipped'
        elif all(status == 'passed' for status in statuses):
            suite['status'] = 'passed'
        else:
            suite['status'] = 'unknown'

    def _parse_html_basic(self, html_content: str) -> Dict[str, Any]:
        """Fallback basic HTML parsing when embedded data extraction fails"""
        filename = os.path.basename(self.html_file)
        suite_name = filename.replace('.html', '').replace('_', ' ').title()

        test_cases = [self._create_placeholder_test_case(filename)]

        suite = {
            "name": suite_name,
            "description": f"Test suite extracted from {filename} (basic parsing)",
            "status": "unknown",
            "start": "",
            "stop": "",
            "test-cases": test_cases
        }

        return {
            "test-suites": [suite]
        }

    def _create_placeholder_test_case(self, filename: str) -> Dict[str, Any]:
        """Create a minimal placeholder test case when no data can be extracted"""
        return {
            "name": f"Test from {filename}",
            "title": f"Allure Report: {filename}",
            "description": f"HTML Allure report file: {filename}. Unable to extract detailed test information.",
            "severity": "normal",
            "status": "unknown",
            "start": "",
            "stop": "",
            "steps": []
        }

def parse_allure_suite(report_path: str) -> Dict[str, Any]:
    """Main function to parse allure suite results from directory or HTML file"""
    parser = AllureSuiteParser(report_path)
    return parser.parse()