import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.animation as animation
from datetime import datetime
import json
from typing import List, Dict
import threading
import queue

class LiveDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Keylogger Shield Dashboard")
        self.root.geometry("800x600")
        
        # Data structures
        self.threat_data = []
        self.process_queue = queue.Queue()
        self.max_data_points = 100
        
        # Create main frame
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Create threat level graph
        self.create_threat_graph()
        
        # Create process list
        self.create_process_list()
        
        # Create status bar
        self.create_status_bar()
        
        # Start animation
        self.ani = animation.FuncAnimation(
            self.fig, self.update_graph, interval=1000, blit=False
        )

    def create_threat_graph(self):
        """Create the threat level graph."""
        self.fig, self.ax = plt.subplots(figsize=(8, 3))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.main_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        self.ax.set_title("Threat Level Over Time")
        self.ax.set_ylim(0, 10)
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Threat Level")
        self.line, = self.ax.plot([], [], 'r-')

    def create_process_list(self):
        """Create the process list view."""
        # Create Treeview
        self.process_tree = ttk.Treeview(
            self.main_frame,
            columns=("PID", "Process", "Score", "Status"),
            show="headings",
            height=10
        )
        
        # Configure columns
        self.process_tree.heading("PID", text="PID")
        self.process_tree.heading("Process", text="Process")
        self.process_tree.heading("Score", text="Threat Score")
        self.process_tree.heading("Status", text="Status")
        
        self.process_tree.column("PID", width=80)
        self.process_tree.column("Process", width=200)
        self.process_tree.column("Score", width=100)
        self.process_tree.column("Status", width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(
            self.main_frame,
            orient="vertical",
            command=self.process_tree.yview
        )
        self.process_tree.configure(yscrollcommand=scrollbar.set)
        
        # Grid layout
        self.process_tree.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=1, column=1, sticky=(tk.N, tk.S))

    def create_status_bar(self):
        """Create the status bar."""
        self.status_var = tk.StringVar(value="System Status: Monitoring")
        status_bar = ttk.Label(
            self.main_frame,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            padding=(5, 2)
        )
        status_bar.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))

    def update_graph(self, frame):
        """Update the threat level graph."""
        while not self.process_queue.empty():
            try:
                data = self.process_queue.get_nowait()
                self.threat_data.append(data)
                if len(self.threat_data) > self.max_data_points:
                    self.threat_data.pop(0)
            except queue.Empty:
                break
        
        if self.threat_data:
            times = [d['timestamp'] for d in self.threat_data]
            scores = [d['score'] for d in self.threat_data]
            
            self.line.set_data(times, scores)
            self.ax.relim()
            self.ax.autoscale_view()
            
        return self.line,

    def add_process(self, process_data: Dict):
        """Add a process to the list."""
        # Update threat data
        self.process_queue.put(process_data)
        
        # Update process list
        pid = process_data['pid']
        name = process_data['process']
        score = process_data['score']
        status = "Suspicious" if score >= 7.0 else "Monitoring"
        
        # Check if process already exists
        for item in self.process_tree.get_children():
            if self.process_tree.item(item)['values'][0] == pid:
                self.process_tree.delete(item)
                break
        
        # Add new process
        self.process_tree.insert("", tk.END, values=(pid, name, f"{score:.1f}", status))
        
        # Update status bar
        if score >= 7.0:
            self.status_var.set(f"⚠️ High threat detected: {name} (Score: {score:.1f})")
        else:
            self.status_var.set("System Status: Monitoring")

    def save_dashboard_data(self, filename: str = "dashboard_data.json"):
        """Save dashboard data to a file."""
        try:
            data = {
                "threat_data": self.threat_data,
                "timestamp": datetime.now().isoformat()
            }
            with open(filename, 'w') as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Error saving dashboard data: {e}")

    def clear_data(self):
        """Clear all dashboard data."""
        self.threat_data.clear()
        for item in self.process_tree.get_children():
            self.process_tree.delete(item)
        self.status_var.set("System Status: Monitoring") 