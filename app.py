from flask import Flask, render_template, request, flash, redirect, url_for, jsonify
from getDeviceStats import getDeviceStats
from togglePower import togglePower
from timerControl import getTimers, modifyTimer
from db import get_db
import urllib.parse, requests, sqlite3
import json

class Config:
    SCHEDULER_API_ENABLED = True

app = Flask(__name__)

app.secret_key = "change-this"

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
                "encodedURI": urllib.parse.urlencode(row["location"])
            })

    return render_template('stats.html', devices=devices)

@app.route("/devices/toggle", methods=["POST"])
def toggle_device():
    location = request.form.get("location", "").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device where location=?", (location,)).fetchone()
    con.close()

    if not row:
        flash(f"Device {location} was not found.", "error")
        return redirect(url_for("index"))
    
    
    togglePower(row["location"], row["username"] or "", row["password"] or "")
    flash(f"Toggled power on {row['location']}.", "success")    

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
    location = request.args.get("location").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device where location=?", (location,)).fetchone()
    con.close()
    timers = []

    if not row:
        flash(f"Device {location} was not found.", "error")
        return redirect(url_for("devices"))

    timers = getTimers(row["location"], row["username"] or "", row["password"] or "")

    return render_template('timers.html', timers=timers, location=location)

@app.get("/devices/modify_timer")
def modify_timer_prev():
    location = request.args.get("location").strip()
    timer = request.args.get("timer").strip()
    
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device WHERE location=?", (location,)).fetchone()
    con.commit()

    if not location or not timer:
        return redirect(url_for("timer_device")) 

    selection = modifyTimer(row["location"], row["username"] or "", row["password"] or "", timer[5:])
    
    data = selection[timer]

    return render_template('timer.html', selection=timer,timers=data, location=location)

@app.post("/devices/modify_timer")
def modify_timer():
    location = request.form.get("location", "").strip()
    timer = request.form.get("selection", "").strip()
    con = get_db()
    row = con.execute("SELECT location, username, password FROM device WHERE location=?", (location,)).fetchone()
    con.commit()

    data = request.form.to_dict()

    precipitation = data.pop("precipitation", None)
    timezone = data.pop("TZ", None)

    del data["location"]
    del data["selection"]

    print(data, precipitation, timezone)

    selection = modifyTimer(row["location"], row["username"] or "", row["password"] or "", timer[5:], json.dumps(data))


    # res = {key: value for key, value in request.form}
    # print(res) 

    return redirect(url_for("timer_device") + "?location="+location)

@app.route("/devices/add", methods=["POST"])
def add_device():
    location = request.form.get("location", "").strip()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    replace = request.form.get("replace") == "on"

    if not location:
        flash("Please enter a valid location.", "error")
        return redirect(url_for("devices"))
    
    try:
        r = requests.get(f"http://{location}")
        if r.status_code == 401 and not password:
            flash("Authentication is required, please enter credentials.")
            return redirect(url_for("devices"))
        r = requests.get(f"http://{username}:{password}@{location}")
        if r.status_code == 401 and password:
            flash("Invalid credentials were provided.")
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
    location = request.form.get("location", "").strip()
    con = get_db()
    row = con.execute("DELETE FROM device WHERE location=?", (location,))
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
                "encodedURI": urllib.parse.urlencode(row["location"])
            })

    return jsonify({"devices": devices})

if __name__ == '__main__':
    app.run()