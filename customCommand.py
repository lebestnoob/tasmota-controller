import loginFlow

def customCommand(location, username, password, command=None):
    baseURL = f"http://{location}/cm?cmnd={command}" 
    r = loginFlow(baseURL, "http", username, password)
    if not isinstance(r, str):
        r = r.json()
        return r
    else:
        return ""