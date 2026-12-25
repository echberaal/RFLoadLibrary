*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
Test de charge
    Run Load Test
    ...    test=Tests/main.robot
    ...    plan=2:10,5:10,10:10
    ...    rate=1
    ...    max_error_rate=5
