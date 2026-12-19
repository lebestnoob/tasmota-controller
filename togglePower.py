import loginFlow
from deviceClass import Switch
from getDeviceStats import WebUIParser, getDeviceStats


def togglePower(location, username, password):
    print("Toggling power")
    baseURL = f'http://{location}/cm?cmnd=power toggle'
    r = loginFlow(baseURL, "http", username, password)
    
    if r == "HTTP_API_DISABLED":
        print("Retrying power action with WebUI")
        baseURL = f'http://{location}/?m=1&o=1'
        r = loginFlow(baseURL, "web", username, password)
        return WebUIParser(r) # Fallback to WebUI parser
    elif isinstance(r, str):
        raise ValueError("Expected 'request', returned a 'str'")
    else:
        # There is a delay between the statistics being updated and the power action so there is no need to update everything immediately
        Switch().State = r.json()["POWER"]
        return Switch()

def changeState(location, username, password, state):
    baseURL = f'http://{location}/cm?cmnd=power {state}'
    r = loginFlow(baseURL, "http", username, password)
    if isinstance(r, str):
        # raise ValueError("Expected 'request', returned a 'str'")
        return Switch()
    Switch().State = r.json()["POWER"]
    return Switch()