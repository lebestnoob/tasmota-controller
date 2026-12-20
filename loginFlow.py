import sys, os
import requests
from urllib.parse import urlsplit
from cryptography.fernet import Fernet
from config import CRYPTO_KEY

cipher = CRYPTO_KEY or os.getenv('CRYPTO_KEY') 
fernet = Fernet(cipher.encode())

def makeRequest(location, method, username, password):
    url = urlsplit(location)

    try:
        r = requests.get(location, timeout=3)
    except requests.exceptions.ConnectionError as e:
        if "RemoteDisconnected" in str(e) and method == "http":
            print(f"Device {url.hostname} refused the connection. It is possible that the HTTP API is disabled")
            r = "HTTP_API_DISABLED"
        elif "No route to host" in str(e):
            print(f"Device {url.hostname} is unreachable")
            r = "NO_ROUTE"
        else:
            print(f"Network error while reaching {url.hostname}: ", e)
            r = "NET_ERROR"
    except requests.exceptions.RequestException as e:
        print(f"Request error while reaching {url.hostname}: ", e)
        r = "REQUEST_ERROR"
    return r

def loginFlow(location, method, username, passw):
    url = urlsplit(location)
    password = fernet.decrypt(passw).decode()
    r = makeRequest(location, method, username, password)

    if isinstance(r, str):
        return r
    
    if not password and r.status_code == 401:
        print("Authentication is required!")

    if password or r.status_code == 401:
        if method == "web":
            location = f'http://{username}:{password}@{url.hostname}{url.path}?{url.query}'
        elif method == "http":
            location = f'http://{url.netloc}{url.path}?{url.query}&user={username}&password={password}'
        r = makeRequest(location, method, username, password)

    if r and (r.status_code != requests.codes.ok):
        r.status_code == 401
        print("Invalid credentials were provided") 
        return print("Error:", r.status_code)

    return r

sys.modules[__name__] = loginFlow