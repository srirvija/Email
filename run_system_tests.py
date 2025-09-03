import os
import sys
import subprocess
import json
import logging

# Ensure log directory exists
LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, 'system_tests.log')),
        logging.StreamHandler(sys.stdout)
    ]
)

def run_system_tests():
    """
    Run comprehensive system requirements tests
    """
    logging.info("Starting SMTP Checker System Requirements Tests")

    # Ensure test dependencies are installed
    subprocess.run([sys.executable, '-m', 'pip', 'install', 
                    'pytest', 'requests', 'pytest-json-report', 
                    'gunicorn', 'gevent'], check=True)

    # Run tests
    try:
        # Run pytest with detailed output
        result = subprocess.run([
            'pytest', 
            'tests/system_requirements_test.py', 
            '-v', 
            '--json-report', 
            '--json-report-file', 
            os.path.join(LOG_DIR, 'test_report.json')
        ], capture_output=True, text=True)

        # Log test output
        logging.info("Test Standard Output:\n%s", result.stdout)
        
        if result.stderr:
            logging.error("Test Standard Error:\n%s", result.stderr)

        # Read and log JSON report
        report_path = os.path.join(LOG_DIR, 'test_report.json')
        if os.path.exists(report_path):
            with open(report_path, 'r') as f:
                report = json.load(f)
                logging.info("Test Report Summary:")
                logging.info("Total Tests: %d", report['summary']['total'])
                logging.info("Passed Tests: %d", report['summary']['passed'])
                logging.info("Failed Tests: %d", report['summary']['failed'])
                logging.info("Skipped Tests: %d", report['summary']['skipped'])
        else:
            logging.error("Test report file not found")

        # Check test result
        if result.returncode != 0:
            logging.error("System Requirements Tests FAILED")
            sys.exit(1)
        else:
            logging.info("System Requirements Tests PASSED")

    except Exception as e:
        logging.error("Test execution failed: %s", str(e))
        sys.exit(1)

if __name__ == '__main__':
    run_system_tests()
