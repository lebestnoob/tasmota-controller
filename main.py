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

def delete():
    con = sqlite3.connect("devices.db")
    cur = con.cursor()

    print("Which device would you like to delete?")
    for idx, row in enumerate(cur.execute("SELECT * FROM device")):
        print(f"Device {idx+1} @ {row[0]}")
    
    selection = input(f"Possible options, [1-{idx+1}], [B] Back: " ).strip()

    if selection.casefold() == "b":
        print('\x1b[2J')
        return main()
    elif (selection.isdigit() and int(selection)) and int(selection) <= idx+1:
        selection = int(selection)

    print(f"Are you sure you want to delete Device {selection}?")
    for idx, row in enumerate(cur.execute("SELECT * FROM device")):
        if idx != selection-1:
            continue
        if idx == selection-1:
            print(row[0])
            print("[N] No, [Y] Yes")
            sel = input().strip()
            if sel.casefold() == "n":
                print('\x1b[2J')
                return main()
            if sel.casefold() == "y":
                print(row[0])
                cur.execute("DELETE FROM device WHERE location=?",(row[0],))
                print('\x1b[2J')
                con.commit()
                con.close()
                return main()
            break

    con.close()
    print('\x1b[2J')
    return main()

def main():
    con = sqlite3.connect("devices.db")
    cur = con.cursor()

    print("Which device would you like to manage?")
    for idx, row in enumerate(cur.execute("SELECT * FROM device")):
        print(f"Device {idx+1} @ {row[0]}")
    
    selection = input(f"Possible options, [1-{idx+1}], [A] Add, [D] Delete, [Q] Quit: " ).strip()

    if selection.casefold() == "a":
        return init("add")
    elif selection.casefold() == "q":
        return exit()
    elif selection.casefold() == "d":
        con.close()
        return delete() 
    elif (selection.isdigit() and int(selection)) and int(selection) <= idx+1:
        selection = int(selection)
    else:
        print('\x1b[2J')
        print("Invalid option: ", selection)
        return main();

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
                print('\x1b[2J')
                return main()
            if sel.casefold() == "b":
                print('\x1b[2J')
                return main()
            break
init()
