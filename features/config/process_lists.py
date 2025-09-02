import json
import os
from typing import Set, Dict, List
from datetime import datetime

class ProcessLists:
    def __init__(self):
        self.whitelist: Set[str] = set()
        self.blacklist: Set[str] = set()
        self.config_file = "process_lists.json"
        self.load_lists()

    def load_lists(self):
        """Load whitelist and blacklist from config file."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                    self.whitelist = set(data.get('whitelist', []))
                    self.blacklist = set(data.get('blacklist', []))
            except Exception as e:
                print(f"Error loading process lists: {e}")
                self._create_default_lists()
        else:
            self._create_default_lists()

    def _create_default_lists(self):
        """Create default whitelist and blacklist."""
        # Default whitelist - common safe processes
        self.whitelist = {
            'chrome.exe', 'firefox.exe', 'msedge.exe', 'code.exe',
            'explorer.exe', 'svchost.exe', 'python.exe', 'cmd.exe',
            'powershell.exe', 'notepad.exe', 'winlogon.exe',
            'csrss.exe', 'wininit.exe', 'services.exe'
        }
        
        # Default blacklist - known keyloggers
        self.blacklist = {
            'keylogger.exe', 'kl.exe', 'logger.exe', 'spy.exe',
            'track.exe', 'monitor.exe', 'capture.exe'
        }
        
        self.save_lists()

    def save_lists(self):
        """Save whitelist and blacklist to config file."""
        try:
            data = {
                'whitelist': list(self.whitelist),
                'blacklist': list(self.blacklist),
                'last_updated': datetime.now().isoformat()
            }
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"Error saving process lists: {e}")

    def add_to_whitelist(self, process_name: str):
        """Add a process to the whitelist."""
        self.whitelist.add(process_name.lower())
        self.save_lists()

    def add_to_blacklist(self, process_name: str):
        """Add a process to the blacklist."""
        self.blacklist.add(process_name.lower())
        self.save_lists()

    def remove_from_whitelist(self, process_name: str):
        """Remove a process from the whitelist."""
        self.whitelist.discard(process_name.lower())
        self.save_lists()

    def remove_from_blacklist(self, process_name: str):
        """Remove a process from the blacklist."""
        self.blacklist.discard(process_name.lower())
        self.save_lists()

    def is_whitelisted(self, process_name: str) -> bool:
        """Check if a process is whitelisted."""
        return process_name.lower() in self.whitelist

    def is_blacklisted(self, process_name: str) -> bool:
        """Check if a process is blacklisted."""
        return process_name.lower() in self.blacklist

    def get_whitelist(self) -> List[str]:
        """Get the current whitelist."""
        return sorted(list(self.whitelist))

    def get_blacklist(self) -> List[str]:
        """Get the current blacklist."""
        return sorted(list(self.blacklist))

    def export_lists(self, filename: str = "process_lists_export.json"):
        """Export whitelist and blacklist to a file."""
        try:
            data = {
                'whitelist': self.get_whitelist(),
                'blacklist': self.get_blacklist(),
                'export_date': datetime.now().isoformat()
            }
            with open(filename, 'w') as f:
                json.dump(data, f, indent=4)
            return True
        except Exception as e:
            print(f"Error exporting process lists: {e}")
            return False

    def import_lists(self, filename: str) -> bool:
        """Import whitelist and blacklist from a file."""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                self.whitelist = set(data.get('whitelist', []))
                self.blacklist = set(data.get('blacklist', []))
            self.save_lists()
            return True
        except Exception as e:
            print(f"Error importing process lists: {e}")
            return False 