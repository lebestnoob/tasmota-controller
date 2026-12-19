import requests

header = {"User-Agent": "TasmotaController/1.0.0 (+https://github.com/lebestnoob/tasmota-controller)"}

def getWeather(location = None, timezone = "CET"):
    if location:
        data = getGeoCode(location)
    else:
        data = getNetworkGeoCode()
    return fetchWeather(data, timezone)

# Tasmota timezone default is CET
def fetchWeather(data, timezone = "CET"):
    latitude = data["lat"]
    longitude = data["lon"]

    API = "https://api.open-meteo.com/v1/forecast"
    
    r = requests.get(f"{API}?hourly=precipitation,temperature_2m,wind_speed_10m&current=temperature_2m,precipitation&minutely_15=precipitation,temperature_2m,wind_speed_10m&timezone={timezone}&forecast_days=1&latitude={latitude}&longitude={longitude}", headers=header)
    if r.status_code != requests.codes.ok:
        return print("There was an error retrieving location data.")

    return r.json()

def getGeoCode(location):
    API = "https://nominatim.openstreetmap.org/search?format=json"
    r = requests.get(f"{API}&q={location}", headers=header)
    
    data = []

    if r.status_code != requests.codes.ok:
        print("There was an error retrieving location data.")
        return data.append({
            lat: 0,
            lon: 0
        })

    data = r.json()

    return data[0]

def getNetworkGeoCode():
    API = "http://ipwho.is"

    r = requests.get(API, headers=header)

    data = []

    if r.status_code != requests.codes.ok:
        print("There was an error retrieving location data.")
        return data.append({
            lat: 0,
            lon: 0
        })

    data = r.json()

    data["lat"] = data["latitude"]
    data["lon"] = data["longitude"]

    return data