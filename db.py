import sqlite3

def get_db():
    con = sqlite3.connect("devices.db")
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS device(location PRIMARY KEY UNIQUE, username, password)")
    con.commit()
    return con

def scheduled_db():
    con = sqlite3.connect("devices.db")
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS scheduledTasks(location PRIMARY KEY UNIQUE, precipitation, timezone, timer)")
    con.commit()
    return con