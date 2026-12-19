from html.parser import HTMLParser
from bs4 import BeautifulSoup
import re
import loginFlow
from deviceClass import Switch

def getDeviceStats(location, username, password):
    stats = Switch()
    baseURL = f'http://{location}/cm?cmnd=STATUS+0'
    r = loginFlow(baseURL, "http", username, password)
    
    if r == "HTTP_API_DISABLED":
        print("Retrying with WebUI")
        baseURL = f'http://{location}/?m=1'
        r = loginFlow(baseURL, "web", username, password)
        stats = WebUIParser(r)  # Fallback to WebUI parser
    
    elif isinstance(r, str):
        raise ValueError("Expected 'request', returned a 'str'")
        return
    else:
        stats =  HTTPParser(r)
    
    return stats

def WebUIParser(data):
    soup = BeautifulSoup(data.text, 'html.parser')
    energyData = soup.find_all("td", string=[re.compile("Voltage"), re.compile("Current"), re.compile("Active Power")])
    powerStatus = soup.find_all("td")

    stats = Switch()
    stats.Voltage = energyData[0].next_sibling.string
    stats.Current = energyData[1].next_sibling.string
    stats.Power = energyData[2].next_sibling.string
    stats.State = powerStatus[-1].string

    return stats

def HTTPParser(data):
    data = data.json()
    
    stats = Switch()

    stats.Voltage = data["StatusSNS"]["ENERGY"]["Voltage"]
    stats.Current = data["StatusSNS"]["ENERGY"]["Current"]
    stats.Power = data["StatusSNS"]["ENERGY"]["Power"]
    stats.State = data["StatusSTS"]["POWER"]

    return stats