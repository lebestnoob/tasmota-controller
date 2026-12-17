import sys
import requests
from urllib.parse import urlsplit

def loginFlow(location, type, username, password):
    url = urlsplit(location)
    try:
        r = requests.get(location)
    except requests.exceptions.ConnectionError as e:
        print(e)
        if type == "http":
            print("The connection was refused. It is possible that the HTTP API is disabled.")
        return

    if password or r.status_code == 401:
        if not password and r.status_code == 401:
            print("Authentication is required!")
        if type == "web":
            location = f'http://{username}:{password}@{url.netloc}{url.path}?{url.query}'
        elif type == "http":
            location = f'http://{url.netloc}{url.path}?{url.query}&user={username}&password={password}'
        if not password and r.status_code == 401:
            print("Retrying")
        r = requests.get(location)

    if r.status_code != requests.codes.ok:
        r.status_code == 401
        print("Invalid credentials were provided.") 
        return print("Error:", r.status_code)

    return r

sys.modules[__name__] = loginFlow