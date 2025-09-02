import psutil
from monitor.heuristic_rules import is_suspicious

def scan_processes():
    suspicious = []
    for proc in psutil.process_iter(['pid', 'name', 'exe']):
        try:
            if is_suspicious(proc):
                suspicious.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return suspicious
