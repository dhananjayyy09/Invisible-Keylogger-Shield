from flask import Flask, render_template
from flask_socketio import SocketIO
import psutil
import time
import threading
import json
import subprocess
import sys
import os
from plyer import notification

app = Flask(__name__)
socketio = SocketIO(app)

KEYLOGGER_KEYWORDS = ['keylogger', 'pynput', 'keyboard', 'logger']

class KeyloggerMonitor:
    def __init__(self):
        self.monitoring = False
        self.demo_mode = False
        self.keylogger_process = None

    def start_monitoring(self):
        self.monitoring = True
        threading.Thread(target=self._monitor_loop, daemon=True).start()
        self.show_notification("Monitoring Started", "Keylogger Shield is now active")

    def stop_monitoring(self):
        self.monitoring = False
        self.show_notification("Monitoring Stopped", "Keylogger Shield has been deactivated")
        if self.demo_mode:
            self.stop_demo_mode()

    def start_demo_mode(self):
        self.demo_mode = True
        try:
            with open(os.devnull, 'w') as devnull:
                self.keylogger_process = subprocess.Popen(
                    [sys.executable, 'keylogger.py'],
                    stdout=devnull,
                    stderr=devnull,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            self.show_notification("Demo Mode", "Keylogger simulation started")
            socketio.emit('demo_status', {'status': 'started'})
        except Exception as e:
            print(f"❌ Failed to start keylogger simulation: {e}")
            socketio.emit('error', {'message': 'Failed to start demo mode'})

    def stop_demo_mode(self):
        self.demo_mode = False
        if self.keylogger_process:
            try:
                self.keylogger_process.terminate()
                try:
                    self.keylogger_process.wait(timeout=3)
                except:
                    self.keylogger_process.kill()
                    self.keylogger_process.wait(timeout=3)
                
                if self.keylogger_process.poll() is None:
                    subprocess.run(['taskkill', '/F', '/PID', str(self.keylogger_process.pid)], 
                                 stdout=subprocess.DEVNULL, 
                                 stderr=subprocess.DEVNULL)
                
                self.keylogger_process = None
                self.show_notification("Demo Mode", "Keylogger simulation stopped")
                socketio.emit('demo_status', {'status': 'stopped'})
            except Exception as e:
                print(f"❌ Failed to stop keylogger simulation: {e}")
                try:
                    subprocess.run(['taskkill', '/F', '/IM', 'python.exe', '/FI', 'WINDOWTITLE eq keylogger*'],
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
                except:
                    pass

    def _monitor_loop(self):
        while self.monitoring:
            try:
                # Check for suspicious processes
                suspicious_proc = self.check_for_keylogger()
                if suspicious_proc:
                    socketio.emit('keylogger_detected', {
                        'pid': suspicious_proc.info['pid'],
                        'name': suspicious_proc.info['name'],
                        'status': 'detected'
                    })
                else:
                    socketio.emit('status_update', {'status': 'safe'})
                
                # Emit detailed process information
                self.emit_processes()
                
                # Add a small delay to prevent high CPU usage
                time.sleep(1)  # Reduced from 2 to 1 second for more frequent updates
                
                # Emit monitoring status
                socketio.emit('monitoring_status', {
                    'active': True,
                    'timestamp': time.time()
                })
            except Exception as e:
                socketio.emit('error', {'message': str(e)})
                time.sleep(5)

    def check_for_keylogger(self):
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'exe']):
            try:
                name = proc.info['name'].lower() if proc.info['name'] else ''
                cmdline = ' '.join(proc.info['cmdline']).lower() if proc.info['cmdline'] else ''
                exe = proc.info['exe'].lower() if proc.info['exe'] else ''

                for keyword in KEYLOGGER_KEYWORDS:
                    if (keyword in name or 
                        keyword in cmdline or 
                        keyword in exe or
                        'pynput' in cmdline or
                        'keyboard' in cmdline):
                        return proc
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
        return None

    def emit_processes(self):
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cpu_percent', 'memory_percent']):
            try:
                proc_info = proc.as_dict(attrs=['pid', 'name', 'cmdline', 'cpu_percent', 'memory_percent'])
                name = proc_info['name'].lower() if proc_info['name'] else ''
                cmdline = ' '.join(proc_info['cmdline']).lower() if proc_info['cmdline'] else ''
                
                # Calculate threat score
                score = 0.0
                if any(keyword in name or keyword in cmdline for keyword in KEYLOGGER_KEYWORDS):
                    score = 8.0
                elif 'python' in name and ('pynput' in cmdline or 'keyboard' in cmdline):
                    score = 7.0
                
                # Add process details
                processes.append({
                    'pid': proc_info['pid'],
                    'name': proc_info['name'],
                    'score': score,
                    'cpu_percent': proc_info.get('cpu_percent', 0),
                    'memory_percent': proc_info.get('memory_percent', 0),
                    'timestamp': time.time()
                })
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
        
        socketio.emit('processes_update', {'processes': processes})

    def show_notification(self, title, message):
        try:
            notification.notify(
                title=title,
                message=message,
                timeout=5
            )
        except Exception as e:
            print(f"❌ Notification error: {e}")

monitor = KeyloggerMonitor()

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('start_monitoring')
def handle_start_monitoring():
    monitor.start_monitoring()
    return {'status': 'started'}

@socketio.on('stop_monitoring')
def handle_stop_monitoring():
    monitor.stop_monitoring()
    return {'status': 'stopped'}

@socketio.on('start_demo')
def handle_start_demo():
    monitor.start_demo_mode()
    return {'status': 'demo_started'}

@socketio.on('stop_demo')
def handle_stop_demo():
    monitor.stop_demo_mode()
    return {'status': 'demo_stopped'}

@socketio.on('terminate_process')
def handle_terminate_process(data):
    try:
        pid = data['pid']
        proc = psutil.Process(pid)
        proc.terminate()
        return {'status': 'success', 'message': f'Process {pid} terminated'}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

if __name__ == '__main__':
    socketio.run(app, debug=True) 