from datetime import datetime

def log_event(message):
    with open("shield_log.txt", "a") as f:
        f.write(f"{datetime.now()} - {message}\n")
