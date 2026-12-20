import loginFlow
import json

def getTime(location, username, password):
    baseURL = f"http://{location}/cm?cmnd=Time" 
    r = loginFlow(baseURL, "http", username, password)
    if not isinstance(r, str):
        r = r.json()["Time"]
        return time
    else:
        return ""

def getTimers(location, username, password):
    baseURL = f"http://{location}/cm?cmnd=Timers" 
    timers = loginFlow(baseURL, "http", username, password)
    if not isinstance(timers, str):
        return timers.json()
        
    else:
        return {}

def modifyTimer(location, username, password, index, param = ""):
    try:
        if param:
            json.loads(param)
    except json.decoder.JSONDecodeError as e:
        print("Invalid JSON given as parameter", e)
        param = ""
    baseURL = f"http://{location}/cm?cmnd=Timer{index} {param}" 
    r = loginFlow(baseURL, "http", username, password)
    if not isinstance(r, str):
        return r.json()
    else:
        return {}

# Mode 1, sunrise, Mode 2 sunset, configure timezone and location!
# Time acts as an offset when [1,2] set
# Enable, toggle time on
# Days
# Repeat, run once
# Output will always be one for mine
# Action, 0 off, 1 ON, 2 toggle, 3 RULE
# Window [0,15], randomize
# Days, anything other than 0 or - is ON
