# RFLoadLibrary

**Browser-Based Load Testing Library for Robot Framework**

RFLoadLibrary is a Robot Framework library designed to execute browser-based load tests using Selenium. It allows you to simulate multiple virtual users, define progressive load plans, and monitor test execution through an interactive real-time dashboard.

## Features

- Browser-based load testing with Selenium.
- Multiple concurrent virtual users.
- Progressive load testing plans.
- Configurable execution rate.
- Interactive real-time dashboard.
- Live execution monitoring and statistics.
- Test success and failure tracking.
- Configurable maximum error rate.
- Headless and headed browser execution.
- Customizable dashboard language.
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

Verify the installation:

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

Create a file named `load.robot`:

```robot
*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
My Journey Load Test
    Run Load Test
    ...    test=main.robot
```

### 3. Run the load test

Execute the test with:

```bash
python -m robot load.robot
```

RFLoadLibrary will execute the workload and provide an interactive dashboard.

Open the dashboard in your browser:

```text
http://localhost:8089
```

## Run Load Test - Keyword Documentation

The `Run Load Test` keyword is the main entry point of RFLoadLibrary.

It executes a Robot Framework test in parallel using multiple browser instances while providing a live dashboard to monitor the execution.

### Syntax

```robot
Run Load Test
...    test=<test_file>
...    users=<number_of_users>
...    duration=<duration_in_minutes>
...    plan=<load_plan>
...    rate=<execution_rate>
...    port=<dashboard_port>
...    open_browser=<True|False>
...    max_error_rate=<percentage>
...    autostart=<True|False>
...    headless=<True|False>
...    language=<language_code>
```

### Arguments

| Argument | Type | Default | Description |
|---|---|---|---|
| `test` | String | Required | Robot Framework test file to execute as the workload. |
| `users` | Integer | `1` | Number of virtual users to simulate concurrently. |
| `duration` | Float | `1` | Test duration in minutes. |
| `plan` | String | `""` | Progressive load plan. Defines multiple user/duration stages. When specified, it replaces `users` and `duration`. |
| `rate` | Float | `1` | Configures the execution rate of the load test. |
| `port` | Integer | `8089` | Port used by the monitoring dashboard. |
| `open_browser` | Boolean | `True` | Automatically opens the dashboard in the default browser. |
| `max_error_rate` | Float | `0` | Maximum allowed error rate in percentage. The execution fails if the error rate exceeds this threshold. |
| `autostart` | Boolean | `False` | Automatically starts the load test. When disabled, the load stages remain editable until Start is clicked in the dashboard. |
| `headless` | Boolean | `True` | Runs browser instances without displaying their graphical interfaces. |
| `language` | String | `"en"` | Sets the dashboard language. |

### Argument Details

#### `test`

Specifies the Robot Framework file containing the test scenario to execute.

```robot
test=main.robot
```

#### `users`

Defines the number of concurrent virtual users.

```robot
users=10
```

#### `duration`

Defines the execution duration in minutes.

```robot
duration=60
```

For example, `duration=60` means the load test is configured for 60 minutes.

#### `plan`

Defines a progressive load test using the following format:

```text
users:minutes,users:minutes,...
```

Example:

```robot
plan=5:2,10:5,20:10,30:5
```

This defines four load stages:

| Stage | Virtual Users | Duration |
|---|---:|---:|
| 1 | 5 | 2 minutes |
| 2 | 10 | 5 minutes |
| 3 | 20 | 10 minutes |
| 4 | 30 | 5 minutes |

When `plan` is provided, the `users` and `duration` arguments are ignored.

#### `rate`

Configures the execution rate.

```robot
rate=1
```

#### `port`

Defines the local port used by the dashboard.

```robot
port=8089
```

Dashboard URL:

```text
http://localhost:8089
```

#### `open_browser`

Controls whether the dashboard is automatically opened in the default browser.

```robot
open_browser=True
```

Set to `False` to prevent automatic browser opening.

#### `max_error_rate`

Defines the maximum acceptable error rate as a percentage.

```robot
max_error_rate=5
```

For example, with `max_error_rate=5`, the test fails if the measured error rate exceeds 5%.

#### `autostart`

Controls how the load test starts.

```robot
autostart=False
```

When set to `False`:

- The dashboard starts without automatically executing the load test.
- Load stages remain editable.
- Click **Start** to begin the execution.
- Click **Quit** to terminate the keyword.

When set to `True`, the load test starts automatically.

#### `headless`

Controls browser visibility during execution.

```robot
headless=True
```

- `True`: Runs browsers in headless mode.
- `False`: Displays browser windows during execution.

#### `language`

Defines the dashboard interface language.

```robot
language=en
```

The default language is English.

## Progressive Load Testing

You can define a progressive load plan to increase the number of virtual users over time.

Example:

```robot
*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
MainJourney.ProgressiveLoadTest
    Run Load Test
    ...    test=main.robot
    ...    plan=5:2,10:5,20:10,30:5
    ...    rate=1
    ...    port=8089
    ...    autostart=True
```

This allows you to observe how your application behaves as the number of concurrent browser users increases.

## Manual Load Test Execution

RFLoadLibrary also supports manual load test execution through the dashboard.

Example:

```robot
*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
MainJourney.ManualLoadTest
    Run Load Test
    ...    test=main.robot
    ...    users=10
    ...    duration=30
    ...    port=8089
    ...    autostart=False
```

With manual execution enabled, you can:

1. Open the dashboard.
2. Configure the load stages.
3. Click **Start** to launch the test.
4. Monitor execution metrics in real time.
5. Click **Quit** to stop the execution.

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
├── main.robot
├── load.robot
└── README.md
```

## License

RFLoadLibrary is proprietary software.

All rights are reserved by the copyright holder. Usage, modification, and redistribution require prior written authorization.

See [LICENSE.txt](LICENSE.txt) for details.

## Author

**echberaal**

GitHub: https://github.com/echberaal/RFLoadLibrary