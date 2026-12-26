*** Settings ***
Library    RFLoadLibrary

*** Test Cases ***
My Journey Load Test
    Run Load Test    
    ...    test=main.robot    
    ...    users=10
    ...    duration=60
    ...    rate=1
    ...    port=8089