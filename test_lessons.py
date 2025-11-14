import requests

# Test the lessons page
url = "http://localhost:5000/lessons/"
try:
    response = requests.get(url)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        print("Page loaded successfully!")
        # Check for Jinja2 errors
        if "UndefinedError" in response.text:
            print("ERROR: Jinja2 UndefinedError found in response")
        else:
            print("No Jinja2 UndefinedError detected")
        # Check for table
        if "<table" in response.text:
            print("Table found in response")
        else:
            print("No table found in response")
        # Check for macros (look for some ui macro usage)
        if "ui-" in response.text or "macro" in response.text:
            print("Macros appear to be rendered")
        else:
            print("Macros may not be rendered properly")
    else:
        print(f"Error: {response.status_code}")
        print(response.text[:500])
except Exception as e:
    print(f"Failed to connect: {e}")