import psutil
import time
from datetime import datetime
import win32api
import win32con
import win32process
import win32gui
import json
from typing import Dict, List, Optional

class SuspicionScorer:
    def __init__(self):
        self.process_history: Dict[int, Dict] = {}
        self.keyboard_access_count: Dict[int, int] = {}
        self.last_check_time = time.time()
        self.suspicion_threshold = 7.0  # Score above which process is considered suspicious

    def get_process_score(self, proc: psutil.Process) -> Dict:
        """Calculate a suspicion score for a process based on various factors."""
        score = 0.0
        reasons = []

        try:
            # Check process uptime
            uptime = time.time() - proc.create_time()
            if uptime > 3600:  # More than 1 hour
                score += 2.0
                reasons.append("Long running process")

            # Check if process is running in background
            try:
                if not self._is_visible_window(proc.pid):
                    score += 1.5
                    reasons.append("Running in background")
            except Exception:
                # If we can't check window visibility, assume it's in background
                score += 1.5
                reasons.append("Running in background")

            # Check keyboard access frequency
            keyboard_access = self._check_keyboard_access(proc.pid)
            if keyboard_access > 100:  # High keyboard access
                score += 3.0
                reasons.append("High keyboard access frequency")
            elif keyboard_access > 50:
                score += 1.5
                reasons.append("Moderate keyboard access")

            # Check if process is known
            if not self._is_known_process(proc.name()):
                score += 2.0
                reasons.append("Unknown process")

            # Check for suspicious command line arguments
            try:
                cmdline = ' '.join(proc.cmdline()).lower()
                suspicious_args = ['keylog', 'hook', 'intercept', 'spy', 'logger', 'pynput', 'keyboard']
                for arg in suspicious_args:
                    if arg in cmdline:
                        score += 2.5
                        reasons.append(f"Suspicious command line argument: {arg}")
                        break
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass

            # Check for keyboard hooks
            try:
                if self._has_keyboard_hooks(proc):
                    score += 3.0
                    reasons.append("Has keyboard hooks installed")
            except Exception:
                pass

            # Check process memory usage
            try:
                memory_info = proc.memory_info()
                if memory_info.rss > 100 * 1024 * 1024:  # More than 100MB
                    score += 1.0
                    reasons.append("High memory usage")
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass

            # Check process CPU usage
            try:
                cpu_percent = proc.cpu_percent(interval=0.1)
                if cpu_percent > 50:  # More than 50% CPU
                    score += 1.0
                    reasons.append("High CPU usage")
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass

            # Check for suspicious file operations
            try:
                open_files = proc.open_files()
                for file in open_files:
                    if any(ext in file.path.lower() for ext in ['.log', '.txt', '.dat']):
                        score += 1.5
                        reasons.append("Writing to log files")
                        break
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass

            # Normalize score to 0-10 range
            score = min(10.0, score)

            return {
                'process': proc.name(),
                'pid': proc.pid,
                'score': score,
                'reasons': reasons,
                'timestamp': time.time()
            }

        except (psutil.AccessDenied, psutil.NoSuchProcess):
            return {
                'process': proc.name() if hasattr(proc, 'name') else 'Unknown',
                'pid': proc.pid if hasattr(proc, 'pid') else -1,
                'score': 0.0,
                'reasons': ['Access denied'],
                'timestamp': time.time()
            }

    def _is_visible_window(self, pid: int) -> bool:
        """Check if process has visible windows."""
        def callback(hwnd, pid):
            try:
                if win32gui.IsWindowVisible(hwnd):
                    _, process_id = win32process.GetWindowThreadProcessId(hwnd)
                    if process_id == pid:
                        return True
            except Exception:
                pass
            return False

        try:
            return win32gui.EnumWindows(callback, pid)
        except Exception:
            return False

    def _check_keyboard_access(self, pid: int) -> int:
        """Check how frequently the process accesses keyboard input."""
        current_time = time.time()
        time_diff = current_time - self.last_check_time

        # Get keyboard access count for this process
        access_count = self.keyboard_access_count.get(pid, 0)
        
        # Reset counter for next check
        self.keyboard_access_count[pid] = 0
        self.last_check_time = current_time

        # Return access rate (accesses per second)
        return int(access_count / time_diff) if time_diff > 0 else 0

    def _is_known_process(self, process_name: str) -> bool:
        """Check if process is in the known processes list."""
        known_processes = {
            'chrome.exe', 'firefox.exe', 'msedge.exe', 'code.exe', 
            'explorer.exe', 'svchost.exe', 'python.exe', 'cmd.exe',
            'powershell.exe', 'notepad.exe', 'winlogon.exe',
            'csrss.exe', 'wininit.exe', 'services.exe'
        }
        return process_name.lower() in known_processes

    def update_keyboard_access(self, pid: int):
        """Update keyboard access count for a process."""
        self.keyboard_access_count[pid] = self.keyboard_access_count.get(pid, 0) + 1

    def is_suspicious(self, score: float) -> bool:
        """Check if a score indicates suspicious behavior."""
        return score >= self.suspicion_threshold

    def save_suspicion_log(self, score_data: Dict, filename: str = "suspicion_log.json"):
        """Save suspicion score data to a JSON file."""
        try:
            with open(filename, 'a') as f:
                json.dump(score_data, f)
                f.write('\n')
        except Exception as e:
            print(f"Error saving suspicion log: {e}")

    def _has_keyboard_hooks(self, proc):
        """Check if a process has keyboard hooks installed."""
        try:
            # Get process handles
            handles = win32gui.GetWindowThreadProcessId(proc.pid)
            if handles:
                # Check for keyboard hooks
                return win32gui.GetWindowLong(handles[0], win32con.GWL_HOOK) != 0
        except Exception:
            pass
        return False 