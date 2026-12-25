*** Settings ***
Library    SeleniumLibrary

*** Test Cases ***
Homepage Test
    Open Browser    https://google.com    chrome
    Title Should Be    Google
    Sleep    2s
    Close Browser