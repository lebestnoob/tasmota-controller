from getDeviceStats import getDeviceStats
from togglePower import togglePower
from deviceClass import Switch
import sqlite3, time, curses
import loginFlow
import requests
   
def init(add = None):
    con = sqlite3.connect("devices.db")
    cur = con.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS device(location PRIMARY KEY UNIQUE, username, password)")
    con.commit()


    setup = cur.execute("SELECT count(*) FROM (select 1 from device limit 1)").fetchone()
    if not add and setup[0] > 0:
        con.close()
        return main() 

    username = ""
    password = ""
    location = input("Enter network location of the device, IP:PORT: ").strip()
    print("Checking access")
    r = requests.get(f"http://{location}")
    if r.status_code == 401:
        print("Authentication is required, please enter credentials.")
        username = input("Enter username, admin (default): ").strip() or "admin"
        password = input("Enter password: ").strip()
        loginFlow(f"http://{location}", "web", username, password)

    try:
        cur.execute("INSERT INTO device VALUES(?, ?, ?)", (location, username, password))
    except sqlite3.IntegrityError as e:
        print("The current entry already exists. Do you want to replace it?")
        replace = input("[Y]/[N], [N] (Default): ") or "n"
        if replace.casefold() == "y":
            cur.execute("INSERT OR REPLACE INTO device VALUES(?, ?, ?)", (location, username, password))

    con.commit()
    con.close()
    main()


def main():

    con = sqlite3.connect("devices.db")
    cur = con.cursor()

    print("Which device would you like to manage?")
    for idx, row in enumerate(cur.execute("SELECT * FROM device")):
        print(f"Device {idx+1} @ {row[0]}")
    
    selection = input(f"Possible options, [1-{idx+1}], Add [A]: " ).strip()

    if selection.casefold() != "a":
        selection = int(selection)
    elif selection.casefold() == "a":
        return init("add")

    # There has to be a better way to do this haha
    print(f"Device {selection}: ")
    for idx, row in enumerate(cur.execute("SELECT * FROM device")):
        if idx != selection-1:
            continue
        if idx == selection-1:
            stat = getDeviceStats(*row)
            print(f"{stat.Power}W, {stat.Current}A, {stat.Voltage}V, {stat.State}")
            print("[B] Back, [P] Toggle Power")
            sel = input().strip()
            if sel.casefold() == "p":
                togglePower(*row)
                main()
            if sel.casefold() == "b":
                main()
            break
init()
