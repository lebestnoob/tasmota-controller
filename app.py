import os
from flask import Flask, render_template, request, flash, redirect, url_for, jsonify
from flask_apscheduler import APScheduler
from getDeviceStats import getDeviceStats
from togglePower import togglePower, changeState
from timerControl import getTimers, modifyTimer
from getWeather import getWeather
from customCommand import customCommand
from db import get_db, scheduled_db
import urllib.parse, requests, sqlite3
from cryptography.fernet import Fernet
import json

class Config:
    SCHEDULER_API_ENABLED = True

app = Flask(__name__)

app.config.from_object(Config())
app.config.from_pyfile('config.py') 
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
cipher = app.config['CRYPTO_KEY'] or os.getenv('CRYPTO_KEY')

if not app.secret_key:
    raise ValueError("No SECRET_KEY has been set! Run 'flask secret-key' to generate one.")

if not cipher:
    raise ValueError("No CRYPTO_KEY has been set! Run 'flask crypto-key' to generate one.")

scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()
# Check the weather every three hours, if there is precipitation, 
# open the DB,
# find devices that have precipitation set to true,
# find it's location, turn off!

# FOR THE FUTURE:
# enable a timer on the device to turn off 15 minutes before the forecasted time if any timer exists within that period
@scheduler.task('interval', id='check_weather', hours=3, misfire_grace_time=900)
def weather():
    con = scheduled_db()
    row = con.execute("SELECT * FROM scheduledTasks where precipitation=?", ("1",)).fetchone()
    con.close()
    if not row:
        return
    
    con = scheduled_db()
    rows = con.execute("SELECT location, precipitation, timezone, timer FROM scheduledTasks").fetchall()
    con.close()

    timezone = rows[0]["timezone"]

    weather = getWeather(timezone=timezone)
    # Don't run if there's no weather event
    if all(value == 0.0 for value in weather["minutely_15"]["precipitation"]):
        return
    else:
        for row in rows:
            con = get_db()
            row2 = con.execute("SELECT location, username, password FROM device where location=?", (row["location"],)).fetchone()
            con.close()
            
            modifyTimer(row["location"], row2["username"], row2["password"], row["timer"][5:], '{ "Enable": 0 }')
            changeState(row["location"], row2["username"], row2["password"], "OFF")
            print('Weather event detected today!')

@app.cli.command("secret-key")
def secretkey():
    import secrets
    print(secrets.token_hex())

@app.cli.command("crypto-key")
def cryptokey():
    print(Fernet.generate_key().decode())

@app.route("/")
def index():
    con = get_db()
    rows = con.execute("SELECT location, username, password FROM device").fetchall()
    con.close()
    devices = []

    for row in rows:
        tupple = (row["location"], row["username"] or "", row["password"] or "")
        try:
            stat = getDeviceStats(*tupple)
            devices.append({
                "power": stat.Power,
                "voltage": stat.Voltage,
                "current": stat.Current,
                "state": stat.State,
                "location": row["location"],
                "encodedURI": urllib.parse.quote(row["location"])
            })
        except Exception as e:
            devices.append({
                "power": "N/A",
                "voltage": "N/A",
                "current": "N/A",
                "state": "Unavailable",
                "location": row["location"],
                "encodedURI": urllib.parse.quote(row["location"])
            })

    return render_template('stats.html', devices=devices)

@app.route("/devices/toggle", methods=["POST"])
def toggle_device():
    location = (request.form.get("location", "") or "").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device where location=?", (location,)).fetchone()
    con.close()

    if not row:
        flash(f"Device {location} was not found.", "error")
        return redirect(url_for("index"))
    
    try:
        togglePower(row["location"], row["username"] or "", row["password"] or "")
        flash(f"Toggled power on {row['location']}.", "success")    
    except Exception as e:
        flash(f"Unable to toggle power on {row['location']}.", "error")    

    return redirect(url_for("index"))

@app.route("/devices")
def devices():
    con = get_db()
    rows = con.execute("SELECT location, username, password FROM device").fetchall()
    con.close()
    devices = []

    for row in rows:
        devices.append({
            "location": row["location"],
            "encodedURI": urllib.parse.quote(row["location"])
        })

    return render_template('devices.html', devices=devices)

@app.route("/devices/timers")
def timer_device():
    location = (request.args.get("location") or "").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device where location=?", (location,)).fetchone()
    con.close()

    if not row:
        flash(f"Device {location} was not found.", "error")
        return redirect(url_for("devices"))

    timers = getTimers(row["location"], row["username"] or "", row["password"] or "")
    if not timers:
        flash(f"Device {location} was not found.", "error")
        return redirect(url_for("devices"))

    state = timers.pop("Timers", None)
    if state == "OFF":
        toggle = "ON"
    else:
        toggle = "OFF"

    return render_template('timers.html', state=state, toggle=toggle, timers=timers, location=location)

@app.get("/devices/modify_timer")
def modify_timer_prev():
    location = (request.args.get("location") or "").strip()
    timer = (request.args.get("timer") or "").strip()
    
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device WHERE location=?", (location,)).fetchone()
    con.close()

    if not location or not timer:
        return redirect(url_for("timer_device")) 

    selection = modifyTimer(row["location"], row["username"] or "", row["password"] or "", timer[5:])
    
    data = selection[timer]

    return render_template('timer.html', selection=timer,timers=data, location=location)

@app.post("/devices/modify_timer")
def modify_timer():
    location = (request.form.get("location", "") or "").strip()
    timer = (request.form.get("selection", "") or "").strip()
    globalTimer = (request.form.get("globalTimer", "") or "").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device WHERE location=?", (location,)).fetchone()
    con.close()

    if timer:
        data = request.form.to_dict()

        precipitation = data.pop("precipitation", None) or ""
        timezone = data.pop("TZ", None) or ""

        if precipitation or timezone:
            con = scheduled_db()
            con.execute("INSERT OR REPLACE INTO scheduledTasks VALUES(?, ?, ?, ?)", (location, precipitation, timezone, timer))
            flash(f"Saved scheduled information for {location}.", "success")
            con.commit()
            con.close()

        del data["location"]
        del data["selection"]

        selection = modifyTimer(row["location"], row["username"] or "", row["password"] or "", timer[5:], json.dumps(data))
    elif globalTimer:
        r = customCommand(row["location"], row["username"], row["password"], "Timers " + globalTimer)

    return redirect(url_for("timer_device") + "?location="+location)

@app.route("/devices/cmnd", methods=["POST"])
def custom_cmnd():
    location = (request.form.get("location", "") or "").strip()
    cmnd = (request.form.get("cmnd", "") or "").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device WHERE location=?", (location,)).fetchone()
    con.close()

    r = customCommand(row["location"], row["username"], row["password"], cmnd)

    return jsonify(r)

@app.route("/devices/add", methods=["POST"])
def add_device():
    location = (request.form.get("location", "") or "").strip()
    username = (request.form.get("username", "") or "").strip()
    passw = (request.form.get("password", "") or "").strip()
    replace = request.form.get("replace") == "on"
    
    fernet = Fernet(cipher.encode())
    password = fernet.encrypt(passw.encode())

    if not location:
        flash("Please enter a valid location.", "error")
        return redirect(url_for("devices"))
    
    try:
        r = requests.get(f"http://{location}", timeout=3)
        if r.status_code == 401 and not passw:
            flash("Authentication is required, please enter credentials.")
            return redirect(url_for("devices"))
        r = requests.get(f"http://{username}:{passw}@{location}", timeout=3)
        if r.status_code == 401 and passw:
            flash("Invalid credentials were provided.")
        # Enable HTTP API
        r = requests.get(f"http://{username}:{passw}@{location}/cs?c2=0&c1=SO128%201", timeout=3, headers={'Referer': f"http://{location}/cs?"})
    except requests.exceptions.ConnectionError as e:
        flash(f"Could not reach http://{location}: {e}", "error")

    con = get_db()
    if replace:
        con.execute("INSERT OR REPLACE INTO device VALUES(?, ?, ?)", (location, username, password))
        flash(f"Updated device {location}.", "success")
    else:
        try:
            con.execute("INSERT INTO device VALUES(?, ?, ?)", (location, username, password))
            flash(f"Added device {location}.", "success")
        except sqlite3.IntegrityError as e:
            flash(f"Device {location} already exists. Check 'Replace if exists' to update.", "error")

    con.commit()
    con.close()

    return redirect(url_for("devices"))

@app.route("/devices/delete", methods=["POST"])
def delete_device():
    location = (request.form.get("location", "") or "").strip()
    con = get_db()
    row = con.execute("DELETE FROM device WHERE location=?", (location,))
    row2 = con.execute("DELETE FROM scheduledTasks WHERE location=?", (location,))
    con.commit()
    con.close()

    if row.rowcount:
        flash(f"Deleted {location} from the list", "success")    
    else:
        flash(f"Device {location} was not found.", "error")    

    if not row:
        flash(f"Device {location} was not found.", "error")
        return redirect(url_for("index"))

    return redirect(url_for("index"))

@app.route("/api/stats")
def api_stats():
    con = get_db()
    rows = con.execute("SELECT location, username, password FROM device").fetchall()
    con.close()
    devices = []

    for row in rows:
        tupple = (row["location"], row["username"] or "", row["password"] or "")
        try:
            stat = getDeviceStats(*tupple)
            devices.append({
                "power": stat.Power,
                "voltage": stat.Voltage,
                "current": stat.Current,
                "state": stat.State,
                "location": row["location"],
                "encodedURI": urllib.parse.quote(row["location"])
            })
        except Exception as e:
            devices.append({
                "power": "N/A",
                "voltage": "N/A",
                "current": "N/A",
                "state": "Unavailable",
                "location": row["location"],
                "encodedURI": urllib.parse.quote(row["location"])
            })

    return jsonify({"devices": devices})

if __name__ == '__main__':
    app.run()