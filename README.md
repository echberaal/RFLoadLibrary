# RFLoadLibrary

**Browser Load Testing Library for Robot Framework**

RFLoadLibrary is a Robot Framework library designed to execute browser-based load tests using Selenium. It allows you to simulate multiple virtual users, define progressive load plans, and monitor test execution through a live dashboard.

## Features

- Browser-based load testing with Selenium.
- Multiple virtual users.
- Progressive load testing plans.
- Configurable execution rate.
- Live monitoring dashboard.
- Execution metrics and reports.
- Integration with Robot Framework.

## Requirements

- Python 3.9 or newer
- Robot Framework 5.0 or newer
- SeleniumLibrary 6.0 or newer
- A supported browser and its WebDriver

## Installation

Install RFLoadLibrary using pip:

```bash
pip install robotframework-rfload
```

Check that the library is installed:

```bash
python -c "import RFLoadLibrary; print('RFLoadLibrary installed successfully')"
```

## Getting Started

### 1. Create a Robot Framework test

Create a file named `main.robot`:

```robot
*** Settings ***
Library    SeleniumLibrary

*** Test Cases ***
Homepage Test
    Open Browser    https://example.com    chrome
    Title Should Be    Example Domain
    Sleep    2s
    Close Browser
```

This test will be used as the workload executed by the virtual users.

### 2. Create your load test

Create another file named `load.robot`:

```robot
*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
Run Browser Load Test
    Run Load Test
    ...    test=main.robot
    ...    users=10
    ...    duration=60
    ...    rate=1
    ...    port=8089
    ...    open_browser=True
```

### 3. Run the load test

Execute the test with:

```bash
python -m robot load.robot
```

RFLoadLibrary will start the load test and provide a live dashboard.

Open the dashboard in your browser:

```text
http://localhost:8089
```

## Progressive Load Testing

You can define a progressive load plan to increase the number of virtual users over time.

Example:

```robot
*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
Progressive Load Test
    Run Load Test
    ...    test=load.robot
    ...    plan=2:5,5:5,10:5
    ...    rate=1
    ...    port=8089
```

The example plan defines three load stages:

| Stage | Virtual users | Duration |
|---|---:|---:|
| 1 | 2 | 5 seconds |
| 2 | 5 | 5 seconds |
| 3 | 10 | 5 seconds |

This allows you to observe how your application behaves as the number of concurrent browser users increases.

## Configuration

The `Run Load Test` keyword supports the following arguments:

| Argument | Description | Default |
|---|---|---|
| `test` | Robot Framework test file to execute | Required |
| `users` | Number of virtual users | `1` |
| `duration` | Test duration | `1` |
| `plan` | Progressive load plan | Empty |
| `rate` | Execution rate | `1` |
| `port` | Dashboard port | `8089` |
| `open_browser` | Automatically open the dashboard | `True` |
| `max_error_rate` | Maximum allowed error rate | `0` |

## Command Line Usage

RFLoadLibrary also provides a command-line interface.

Display available options:

```bash
rfload --help
```

## Project Structure

A typical project structure:

```text
my-load-test/
│
├── load.robot
├── load_test.robot
└── README.md
```

## License

RFLoadLibrary is proprietary software.

All rights are reserved by the copyright holder. Usage, modification, and redistribution require prior written authorization.

See [LICENSE.txt](LICENSE.txt) for details.

## Author

**echberaal**

GitHub: https://github.com/echberaal/RFLoadLibrary

