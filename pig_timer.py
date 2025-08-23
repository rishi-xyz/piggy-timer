#!/usr/bin/env python3

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
import subprocess
import sys
import os
import signal
from datetime import datetime
import uuid
import json

class MultiTaskPiggyTimer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🐷 Multi-Task Piggy Timer with Tabs")
        self.root.geometry("700x600")
        self.root.minsize(650, 550)

        # Task lists management
        self.task_lists = {}
        self.current_list_name = "Default"
        self.current_task_index = 0
        self.timer_running = False
        self.timer_paused = False
        self.remaining_time = 0
        self.start_time = None
        self.pause_time = None
        self.timer_thread = None
        self.default_time = 20  # Default 20 minutes
        self.loop_running = False

        self.tasks_file, self.state_file, self.pid_file = self.get_file_paths()

        self.create_widgets()
        self.setup_window_behavior()
        self.load_task_lists()
        self.load_state()
        self.check_background_timer()

        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)

    @property
    def tasks(self):
        """Get current task list"""
        return self.task_lists.get(self.current_list_name, [])

    @tasks.setter
    def tasks(self, value):
        """Set current task list"""
        self.task_lists[self.current_list_name] = value

    def create_widgets(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", padding=6, relief="flat", font=("Arial", 10))
        style.configure("TLabel", font=("Arial", 10))
        style.configure("TLabelFrame.Label", font=("Arial", 11, "bold"))
        style.configure("TProgressbar", thickness=15)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(sticky="nsew")
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="🐷 MULTI-TASK PIGGY TIMER", font=("Arial", 18, "bold"))
        title_label.grid(row=0, column=0, pady=(0, 5))

        subtitle_label = ttk.Label(main_frame, text="Looping task timer with tabs & reminders", font=("Arial", 9))
        subtitle_label.grid(row=1, column=0, pady=(0, 15))

        # Task Lists Notebook (Tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=2, column=0, sticky="nsew", pady=5)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        # Task Management Section (will be created in create_task_tab)
        self.create_task_tab("Default")

        # Tab management buttons
        tab_buttons = ttk.Frame(main_frame)
        tab_buttons.grid(row=3, column=0, sticky="ew", pady=(5, 0))

        ttk.Button(tab_buttons, text="➕ New List", command=self.add_task_list).pack(side="left", padx=5)
        ttk.Button(tab_buttons, text="📝 Rename List", command=self.rename_task_list).pack(side="left", padx=5)
        ttk.Button(tab_buttons, text="🗑️ Delete List", command=self.delete_task_list).pack(side="left", padx=5)

        # Timer Control Section
        control_frame = ttk.LabelFrame(main_frame, text="Timer Control", padding="10")
        control_frame.grid(row=4, column=0, sticky="ew", pady=5)

        self.status_label = ttk.Label(control_frame, text="Ready to start timer loop", font=("Arial", 12, "bold"))
        self.status_label.pack(pady=5)

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(control_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", pady=5)

        button_frame = ttk.Frame(control_frame)
        button_frame.pack(pady=10)

        self.start_button = ttk.Button(button_frame, text="▶ Start Loop", command=self.start_timer_loop)
        self.start_button.pack(side="left", padx=5)

        self.pause_button = ttk.Button(button_frame, text="⏸ Pause", command=self.pause_timer, state="disabled")
        self.pause_button.pack(side="left", padx=5)

        self.next_button = ttk.Button(button_frame, text="⏭ Next Task", command=self.skip_to_next_task, state="disabled")
        self.next_button.pack(side="left", padx=5)

        self.stop_button = ttk.Button(button_frame, text="⏹ Stop Loop", command=self.stop_timer_loop, state="disabled")
        self.stop_button.pack(side="left", padx=5)

        self.hide_button = ttk.Button(button_frame, text="📦 Hide", command=self.hide_to_background)
        self.hide_button.pack(side="left", padx=5)

        ttk.Button(button_frame, text="❌ Quit App", command=self.quit_app).pack(side="right", padx=5)

        ttk.Label(control_frame, text="💡 Timer continues looping even if hidden!", foreground="blue").pack(pady=5)

        # Debug info label
        debug_info = f"📁 Tasks: {os.path.basename(self.tasks_file)}"
        ttk.Label(control_frame, text=debug_info, font=("Arial", 8), foreground="gray").pack()

    def create_task_tab(self, list_name):
        """Create a new tab for a task list"""
        # Create tab frame
        tab_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(tab_frame, text=list_name)
        
        tab_frame.columnconfigure(0, weight=1)
        tab_frame.rowconfigure(1, weight=1)

        # Default time setting
        default_frame = ttk.Frame(tab_frame)
        default_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ttk.Label(default_frame, text="Default task time (minutes):").pack(side="left")
        default_time_var = tk.StringVar(value=str(self.default_time))
        default_spinbox = ttk.Spinbox(default_frame, from_=1, to=180, textvariable=default_time_var, width=8)
        default_spinbox.pack(side="left", padx=5)
        ttk.Button(default_frame, text="Update Default", command=lambda: self.update_default_time(default_time_var)).pack(side="left", padx=5)
        ttk.Button(default_frame, text="➕ Add Task", command=lambda: self.add_task(list_name)).pack(side="right")

        # Task list
        list_frame = ttk.Frame(tab_frame)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        # Treeview for tasks
        columns = ("Name", "Time (min)", "Status")
        task_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        
        for col in columns:
            task_tree.heading(col, text=col)
            task_tree.column(col, width=150)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=task_tree.yview)
        task_tree.configure(yscrollcommand=scrollbar.set)

        task_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Store references
        setattr(self, f"default_time_var_{list_name}", default_time_var)
        setattr(self, f"task_tree_{list_name}", task_tree)

        # Task control buttons
        task_buttons = ttk.Frame(tab_frame)
        task_buttons.grid(row=2, column=0, pady=10)

        ttk.Button(task_buttons, text="✏️ Edit Task", command=lambda: self.edit_task(list_name)).pack(side="left", padx=5)
        ttk.Button(task_buttons, text="🗑️ Delete Task", command=lambda: self.delete_task(list_name)).pack(side="left", padx=5)
        ttk.Button(task_buttons, text="⬆️ Move Up", command=lambda: self.move_task_up(list_name)).pack(side="left", padx=5)
        ttk.Button(task_buttons, text="⬇️ Move Down", command=lambda: self.move_task_down(list_name)).pack(side="left", padx=5)

        # Initialize empty task list if it doesn't exist
        if list_name not in self.task_lists:
            self.task_lists[list_name] = []

    def on_tab_changed(self, event):
        """Handle tab change"""
        selected_tab = self.notebook.select()
        if selected_tab:
            tab_text = self.notebook.tab(selected_tab, "text")
            if tab_text != self.current_list_name:
                # Stop timer if running when switching tabs
                if self.timer_running:
                    result = messagebox.askyesno("Switch Task List", 
                                               f"Timer is running on '{self.current_list_name}'. Stop and switch to '{tab_text}'?")
                    if not result:
                        # Switch back to previous tab
                        for i, tab_id in enumerate(self.notebook.tabs()):
                            if self.notebook.tab(tab_id, "text") == self.current_list_name:
                                self.notebook.select(i)
                                return
                    else:
                        self.stop_timer_loop()
                
                self.current_list_name = tab_text
                self.current_task_index = 0
                self.refresh_task_list()
                self.save_task_lists()
                self.save_state()

    def add_task_list(self):
        """Add a new task list tab"""
        name = simpledialog.askstring("New Task List", "Enter task list name:", 
                                     initialvalue=f"List {len(self.task_lists) + 1}")
        if name and name.strip():
            name = name.strip()
            if name not in self.task_lists:
                self.create_task_tab(name)
                self.task_lists[name] = []
                # Switch to the new tab
                for i, tab_id in enumerate(self.notebook.tabs()):
                    if self.notebook.tab(tab_id, "text") == name:
                        self.notebook.select(i)
                        break
                self.save_task_lists()
                print(f"Added task list: {name}")
            else:
                messagebox.showerror("Error", f"Task list '{name}' already exists!")

    def rename_task_list(self):
        """Rename current task list"""
        if self.current_list_name == "Default" and len(self.task_lists) == 1:
            messagebox.showwarning("Warning", "Cannot rename the only task list!")
            return
        
        new_name = simpledialog.askstring("Rename Task List", 
                                         f"Enter new name for '{self.current_list_name}':", 
                                         initialvalue=self.current_list_name)
        if new_name and new_name.strip():
            new_name = new_name.strip()
            if new_name not in self.task_lists:
                # Update task_lists dictionary
                self.task_lists[new_name] = self.task_lists.pop(self.current_list_name)
                
                # Update notebook tab
                current_tab = self.notebook.select()
                self.notebook.tab(current_tab, text=new_name)
                
                # Update current list name
                old_name = self.current_list_name
                self.current_list_name = new_name
                
                # Update widget references
                if hasattr(self, f"default_time_var_{old_name}"):
                    setattr(self, f"default_time_var_{new_name}", getattr(self, f"default_time_var_{old_name}"))
                    delattr(self, f"default_time_var_{old_name}")
                if hasattr(self, f"task_tree_{old_name}"):
                    setattr(self, f"task_tree_{new_name}", getattr(self, f"task_tree_{old_name}"))
                    delattr(self, f"task_tree_{old_name}")
                
                self.save_task_lists()
                print(f"Renamed task list: {old_name} -> {new_name}")
            else:
                messagebox.showerror("Error", f"Task list '{new_name}' already exists!")

    def delete_task_list(self):
        """Delete current task list"""
        if len(self.task_lists) <= 1:
            messagebox.showwarning("Warning", "Cannot delete the only task list!")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete task list '{self.current_list_name}'?"):
            if self.timer_running:
                self.stop_timer_loop()
            
            # Remove from task_lists
            del self.task_lists[self.current_list_name]
            
            # Remove tab
            current_tab = self.notebook.select()
            self.notebook.forget(current_tab)
            
            # Switch to first remaining tab
            if self.notebook.tabs():
                self.notebook.select(0)
                self.current_list_name = self.notebook.tab(self.notebook.select(), "text")
                self.current_task_index = 0
                self.refresh_task_list()
            
            self.save_task_lists()
            print(f"Deleted task list: {self.current_list_name}")

    def get_current_task_tree(self):
        """Get the task tree for current list"""
        return getattr(self, f"task_tree_{self.current_list_name}", None)

    def get_file_paths(self):
        """Get file paths for tasks, state, and PID files"""
        # Priority locations for file storage
        possible_locations = [
            os.path.expanduser("~/.config/piggytimer"),
            os.path.expanduser("~/.local/share/piggytimer"),
            os.path.expanduser("~"),
            os.path.dirname(os.path.abspath(__file__)),
            os.getcwd(),
            "/tmp"
        ]
        
        for location in possible_locations:
            try:
                if not os.path.exists(location):
                    os.makedirs(location, mode=0o755, exist_ok=True)
                
                test_file = os.path.join(location, "piggy_timer_test.tmp")
                with open(test_file, "w") as f:
                    f.write("test")
                os.remove(test_file)
                
                tasks_file = os.path.join(location, "piggy_timer_tasks.json")
                state_file = os.path.join(location, "piggy_timer_state.json")
                pid_file = os.path.join(location, "piggy_timer_pid.txt")
                
                print(f"✅ Using directory: {location}")
                return tasks_file, state_file, pid_file
                
            except Exception as e:
                print(f"❌ Cannot write to {location}: {e}")
                continue
        
        print("⚠️ Using /tmp as fallback")
        return "/tmp/piggy_timer_tasks.json", "/tmp/piggy_timer_state.json", "/tmp/piggy_timer_pid.txt"

    def setup_window_behavior(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.attributes("-topmost", True)
        self.root.after(3000, lambda: self.root.attributes("-topmost", False))
        self.center_window()

    def center_window(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def save_task_lists(self):
        """Save all task lists to JSON file"""
        try:
            directory = os.path.dirname(self.tasks_file)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, mode=0o755, exist_ok=True)
            
            data = {
                "default_time": self.default_time,
                "current_list": self.current_list_name,
                "task_lists": self.task_lists
            }
            
            with open(self.tasks_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"✅ Saved {sum(len(tasks) for tasks in self.task_lists.values())} tasks across {len(self.task_lists)} lists")
            return True
            
        except Exception as e:
            print(f"❌ Error saving task lists: {e}")
            return False

    def load_task_lists(self):
        """Load all task lists from JSON file"""
        if not os.path.exists(self.tasks_file):
            print("📝 No task file found, will create default tasks")
            self.create_default_tasks()
            return False
        
        try:
            with open(self.tasks_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.default_time = data.get("default_time", 20)
            self.task_lists = data.get("task_lists", {"Default": []})
            self.current_list_name = data.get("current_list", "Default")
            
            # Ensure current list exists
            if self.current_list_name not in self.task_lists:
                self.current_list_name = list(self.task_lists.keys())[0] if self.task_lists else "Default"
            
            # Clear existing tabs and create new ones
            for tab in self.notebook.tabs():
                self.notebook.forget(tab)
            
            for list_name in self.task_lists.keys():
                self.create_task_tab(list_name)
            
            # Select current list tab
            for i, tab_id in enumerate(self.notebook.tabs()):
                if self.notebook.tab(tab_id, "text") == self.current_list_name:
                    self.notebook.select(i)
                    break
            
            self.refresh_task_list()
            print(f"✅ Loaded {sum(len(tasks) for tasks in self.task_lists.values())} tasks across {len(self.task_lists)} lists")
            return True
            
        except Exception as e:
            print(f"❌ Error loading task lists: {e}")
            self.create_default_tasks()
            return False

    def save_state(self):
        """Save current timer state to JSON file"""
        try:
            state = {
                "current_list_name": self.current_list_name,
                "current_task_index": self.current_task_index,
                "loop_running": self.loop_running,
                "timer_running": self.timer_running,
                "timer_paused": self.timer_paused,
                "default_time": self.default_time,
                "remaining_time": self.remaining_time,
                "start_time": self.start_time.isoformat() if self.start_time else None,
                "pause_time": self.pause_time.isoformat() if self.pause_time else None,
                "pid": os.getpid(),
                "last_updated": datetime.now().isoformat()
            }
            
            directory = os.path.dirname(self.state_file)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, mode=0o755, exist_ok=True)
            
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2)
            
            # Save PID file
            with open(self.pid_file, "w") as f:
                f.write(str(os.getpid()))
            
            return True
            
        except Exception as e:
            print(f"❌ Error saving state: {e}")
            return False

    def load_state(self):
        """Load timer state from JSON file"""
        if not os.path.exists(self.state_file):
            return False
        
        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
            
            # Restore state
            self.current_list_name = state.get("current_list_name", "Default")
            if self.current_list_name not in self.task_lists:
                self.current_list_name = list(self.task_lists.keys())[0] if self.task_lists else "Default"
            
            self.current_task_index = max(0, min(state.get("current_task_index", 0), len(self.tasks) - 1)) if self.tasks else 0
            self.default_time = state.get("default_time", 20)
            
            # Update default time variable for current list
            if hasattr(self, f"default_time_var_{self.current_list_name}"):
                getattr(self, f"default_time_var_{self.current_list_name}").set(str(self.default_time))

            # Resume timer if it was running
            if self.tasks and state.get("timer_running") and state.get("start_time"):
                try:
                    start_time = datetime.fromisoformat(state["start_time"])
                    pause_time = datetime.fromisoformat(state["pause_time"]) if state.get("pause_time") else None
                    
                    if state.get("timer_paused") and pause_time:
                        # Timer was paused
                        elapsed = (pause_time - start_time).total_seconds()
                        total_task_time = self.tasks[self.current_task_index]["time_minutes"] * 60
                        self.remaining_time = max(0, int(total_task_time - elapsed))
                        self.start_time = start_time
                        self.pause_time = pause_time
                        self.timer_paused = True
                        self.timer_running = True
                        self.loop_running = state.get("loop_running", False)
                        
                        self.start_button.config(state="disabled")
                        self.pause_button.config(state="normal", text="▶ Resume")
                        self.next_button.config(state="normal")
                        self.stop_button.config(state="normal")
                        self.status_label.config(text="⏸ Timer paused")
                        
                    else:
                        # Timer was running
                        elapsed = (datetime.now() - start_time).total_seconds()
                        total_task_time = self.tasks[self.current_task_index]["time_minutes"] * 60
                        remaining = total_task_time - elapsed
                        
                        if remaining > 0:
                            self.remaining_time = int(remaining)
                            self.start_time = start_time
                            self.timer_running = True
                            self.loop_running = state.get("loop_running", False)
                            
                            self.start_button.config(state="disabled")
                            self.pause_button.config(state="normal")
                            self.next_button.config(state="normal")
                            self.stop_button.config(state="normal")
                            self.status_label.config(text="⏰ Resumed background timer")
                            
                            self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
                            self.timer_thread.start()
                        else:
                            # Task should have finished
                            if state.get("loop_running"):
                                self.loop_running = True
                                self.task_finished()
                                
                except Exception as e:
                    print(f"❌ Error resuming timer: {e}")
            
            print("✅ Loaded timer state")
            return True
            
        except Exception as e:
            print(f"❌ Error loading state: {e}")
            return False

    def update_default_time(self, time_var):
        try:
            new_default = int(time_var.get())
            if 1 <= new_default <= 300:
                self.default_time = new_default
                self.save_task_lists()
                self.save_state()
                messagebox.showinfo("Success", f"Default time updated to {self.default_time} minutes")
            else:
                messagebox.showerror("Error", "Time must be between 1 and 300 minutes!")
                time_var.set(str(self.default_time))
        except ValueError:
            messagebox.showerror("Error", "Invalid time value!")
            time_var.set(str(self.default_time))

    def add_task(self, list_name):
        name = simpledialog.askstring("Add Task", f"Enter task name for '{list_name}':", 
                                     initialvalue=f"Task {len(self.task_lists[list_name]) + 1}")
        if name and name.strip():
            task = {
                "id": str(uuid.uuid4()),
                "name": name.strip(),
                "time_minutes": self.default_time
            }
            self.task_lists[list_name].append(task)
            if list_name == self.current_list_name:
                self.refresh_task_list()
            self.save_task_lists()
            self.save_state()
            print(f"Added task to '{list_name}': {task['name']} ({task['time_minutes']} min)")

    def edit_task(self, list_name):
        task_tree = getattr(self, f"task_tree_{list_name}", None)
        if not task_tree:
            return
            
        selection = task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to edit")
            return

        item = selection[0]
        task_index = task_tree.index(item)
        tasks = self.task_lists[list_name]

        if task_index >= len(tasks):
            messagebox.showerror("Error", "Invalid task selection")
            return

        task = tasks[task_index]

        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Task")
        edit_window.geometry("400x250")
        edit_window.transient(self.root)
        edit_window.grab_set()
        edit_window.resizable(False, False)

        # Center the edit window
        edit_window.update_idletasks()
        x = (edit_window.winfo_screenwidth() // 2) - (edit_window.winfo_width() // 2)
        y = (edit_window.winfo_screenheight() // 2) - (edit_window.winfo_height() // 2)
        edit_window.geometry(f"+{x}+{y}")

        main_frame = ttk.Frame(edit_window, padding="20")
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Task Name:", font=("Arial", 11)).pack(pady=(0, 5))
        name_var = tk.StringVar(value=task["name"])
        name_entry = ttk.Entry(main_frame, textvariable=name_var, width=40, font=("Arial", 11))
        name_entry.pack(pady=(0, 15))
        name_entry.focus()
        name_entry.select_range(0, tk.END)

        ttk.Label(main_frame, text="Time (minutes):", font=("Arial", 11)).pack(pady=(0, 5))
        time_var = tk.StringVar(value=str(task["time_minutes"]))
        time_spinbox = ttk.Spinbox(main_frame, from_=1, to=300, textvariable=time_var, width=10, font=("Arial", 11))
        time_spinbox.pack(pady=(0, 20))

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=10)

        def save_changes():
            new_name = name_var.get().strip()
            try:
                new_time = int(time_var.get())
                if new_name and 1 <= new_time <= 300:
                    old_name = task["name"]
                    task["name"] = new_name
                    task["time_minutes"] = new_time
                    
                    if list_name == self.current_list_name:
                        self.refresh_task_list()
                        # Reselect the edited item
                        items = task_tree.get_children()
                        if task_index < len(items):
                            task_tree.selection_set(items[task_index])
                            task_tree.focus(items[task_index])
                    
                    if self.save_task_lists() and self.save_state():
                        print(f"✅ Updated task in '{list_name}': '{old_name}' -> '{new_name}' ({new_time} min)")
                        edit_window.destroy()
                    else:
                        messagebox.showerror("Save Error", "Could not save changes.")
                else:
                    messagebox.showerror("Error", "Please enter a valid name and time (1-300 minutes)")
            except ValueError:
                messagebox.showerror("Error", "Please enter a valid time in minutes")

        def cancel_edit():
            edit_window.destroy()

        save_btn = ttk.Button(button_frame, text="💾 Save", command=save_changes)
        save_btn.pack(side="left", padx=10)
        
        cancel_btn = ttk.Button(button_frame, text="❌ Cancel", command=cancel_edit)
        cancel_btn.pack(side="left", padx=10)

        edit_window.bind('<Return>', lambda e: save_changes())
        edit_window.bind('<Escape>', lambda e: cancel_edit())

    def delete_task(self, list_name):
        task_tree = getattr(self, f"task_tree_{list_name}", None)
        if not task_tree:
            return
            
        selection = task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to delete")
            return

        item = selection[0]
        task_index = task_tree.index(item)
        tasks = self.task_lists[list_name]
        
        if 0 <= task_index < len(tasks):
            task_name = tasks[task_index]["name"]
            
            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{task_name}' from '{list_name}'?"):
                if list_name == self.current_list_name and task_index == self.current_task_index and self.timer_running:
                    self.stop_timer_loop()
                
                tasks.pop(task_index)
                print(f"Deleted task from '{list_name}': {task_name}")
                
                if list_name == self.current_list_name:
                    if task_index < self.current_task_index:
                        self.current_task_index -= 1
                    elif task_index == self.current_task_index and self.current_task_index >= len(tasks):
                        self.current_task_index = 0 if tasks else 0
                    
                    self.refresh_task_list()
                
                self.save_task_lists()
                self.save_state()
                
                if not tasks and list_name == self.current_list_name and self.timer_running:
                    self.stop_timer_loop()
                    messagebox.showinfo("Info", "All tasks deleted. Timer stopped.")

    def move_task_up(self, list_name):
        task_tree = getattr(self, f"task_tree_{list_name}", None)
        if not task_tree:
            return
            
        selection = task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to move")
            return

        index = task_tree.index(selection[0])
        tasks = self.task_lists[list_name]
        
        if index > 0:
            tasks[index], tasks[index-1] = tasks[index-1], tasks[index]
            
            if list_name == self.current_list_name:
                if self.current_task_index == index:
                    self.current_task_index = index - 1
                elif self.current_task_index == index - 1:
                    self.current_task_index = index
                    
                self.refresh_task_list()
                
                new_items = task_tree.get_children()
                if index - 1 < len(new_items):
                    task_tree.selection_set(new_items[index - 1])
            
            self.save_task_lists()
            self.save_state()

    def move_task_down(self, list_name):
        task_tree = getattr(self, f"task_tree_{list_name}", None)
        if not task_tree:
            return
            
        selection = task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to move")
            return

        index = task_tree.index(selection[0])
        tasks = self.task_lists[list_name]
        
        if index < len(tasks) - 1:
            tasks[index], tasks[index+1] = tasks[index+1], tasks[index]
            
            if list_name == self.current_list_name:
                if self.current_task_index == index:
                    self.current_task_index = index + 1
                elif self.current_task_index == index + 1:
                    self.current_task_index = index
                    
                self.refresh_task_list()
                
                new_items = task_tree.get_children()
                if index + 1 < len(new_items):
                    task_tree.selection_set(new_items[index + 1])
            
            self.save_task_lists()
            self.save_state()

    def refresh_task_list(self):
        task_tree = self.get_current_task_tree()
        if not task_tree:
            return
            
        for item in task_tree.get_children():
            task_tree.delete(item)

        for i, task in enumerate(self.tasks):
            if i == self.current_task_index and self.timer_running:
                if self.timer_paused:
                    status = "⏸️ Paused"
                else:
                    status = "🔄 Current"
            else:
                status = "⏸️ Waiting"
            task_tree.insert("", "end", values=(task["name"], task["time_minutes"], status))

    def start_timer_loop(self):
        if not self.tasks:
            messagebox.showwarning("Warning", f"Please add at least one task to '{self.current_list_name}' before starting!")
            return

        self.loop_running = True
        self.timer_running = True
        self.timer_paused = False
        self.start_button.config(state="disabled")
        self.pause_button.config(state="normal", text="⏸ Pause")
        self.next_button.config(state="normal")
        self.stop_button.config(state="normal")
        
        self.start_current_task()

    def pause_timer(self):
        if self.timer_paused:
            # Resume timer
            if self.pause_time:
                # Calculate how long we were paused and adjust start time
                pause_duration = (datetime.now() - self.pause_time).total_seconds()
                self.start_time = datetime.fromtimestamp(self.start_time.timestamp() + pause_duration)
                self.pause_time = None
            
            self.timer_paused = False
            self.pause_button.config(text="⏸ Pause")
            
            # Restart timer thread
            if not self.timer_thread or not self.timer_thread.is_alive():
                self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
                self.timer_thread.start()
        else:
            # Pause timer
            self.timer_paused = True
            self.pause_time = datetime.now()
            self.pause_button.config(text="▶ Resume")
            self.status_label.config(text="⏸ Timer paused")
        
        self.refresh_task_list()
        self.save_state()

    def skip_to_next_task(self):
        """Skip current task and move to next one"""
        if not self.timer_running or not self.loop_running:
            return
            
        if messagebox.askyesno("Skip Task", f"Skip current task and move to next?"):
            # Force task completion
            self.task_finished()

    def start_current_task(self):
        if not self.tasks or not self.loop_running:
            return

        current_task = self.tasks[self.current_task_index]
        if not self.timer_paused:  # Only reset time if not resuming from pause
            self.remaining_time = current_task["time_minutes"] * 60
            self.start_time = datetime.now()
        
        self.refresh_task_list()
        self.save_state()

        if not self.timer_paused:
            self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
            self.timer_thread.start()

    def stop_timer_loop(self):
        self.loop_running = False
        self.timer_running = False
        self.timer_paused = False
        self.start_button.config(state="normal")
        self.pause_button.config(state="disabled", text="⏸ Pause")
        self.next_button.config(state="disabled")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Timer loop stopped")
        self.progress_var.set(0)
        self.refresh_task_list()
        self.save_state()

    def run_timer(self):
        total_time = self.tasks[self.current_task_index]["time_minutes"] * 60
        
        while self.timer_running and self.remaining_time > 0 and self.loop_running and not self.timer_paused:
            mins, secs = divmod(self.remaining_time, 60)
            hrs, mins = divmod(mins, 60)
            progress = ((total_time - self.remaining_time) / total_time) * 100
            
            current_task_name = self.tasks[self.current_task_index]["name"]

            self.safe_ui(lambda: [
                self.status_label.config(text=f"⏰ [{self.current_list_name}] {current_task_name}: {hrs:02d}:{mins:02d}:{secs:02d}"),
                self.progress_var.set(progress)
            ])

            self.save_state()
            time.sleep(1)
            self.remaining_time -= 1

        if self.loop_running and self.timer_running and not self.timer_paused:
            self.safe_ui(self.task_finished)

    def safe_ui(self, func):
        try:
            if callable(func): 
                self.root.after(0, func)
            else: 
                self.root.after(0, lambda: [f() for f in func])
        except: 
            pass

    def task_finished(self):
        if not self.loop_running:
            return

        current_task = self.tasks[self.current_task_index]
        next_task_index = (self.current_task_index + 1) % len(self.tasks)
        next_task = self.tasks[next_task_index]

        self.progress_var.set(100)
        self.show_task_completion_ui(current_task, next_task)
        self.play_alert_sound()
        self.show_window()

        # Move to next task
        self.current_task_index = next_task_index
        
        # Start next task after a brief pause
        self.root.after(2000, self.start_current_task)

    def show_task_completion_ui(self, completed_task, next_task):
        completion_win = tk.Toplevel(self.root)
        completion_win.title("🐷 TASK COMPLETED!")
        completion_win.attributes("-fullscreen", True)
        completion_win.attributes("-topmost", True)
        completion_win.configure(bg="#FFE4E1")

        center = tk.Frame(completion_win, bg="#FFE4E1")
        center.place(relx=0.5, rely=0.5, anchor="center")

        # Task list info
        list_label = tk.Label(center, text=f"📋 List: {self.current_list_name}", 
                             font=("Arial", 16, "bold"), fg="darkblue", bg="#FFE4E1")
        list_label.pack(pady=10)

        # Completed task info
        completed_label = tk.Label(center, text=f"✅ COMPLETED: {completed_task['name']}", 
                                  font=("Arial", 32, "bold"), fg="darkgreen", bg="#FFE4E1")
        completed_label.pack(pady=20)

        pig_art = tk.Label(center, text="🐽", font=("Arial", 80), fg="purple", bg="#FFE4E1")
        pig_art.pack(pady=10)

        # Next task info
        next_label = tk.Label(center, text=f"➡️ NEXT: {next_task['name']}", 
                             font=("Arial", 24, "bold"), fg="darkblue", bg="#FFE4E1")
        next_label.pack(pady=10)

        time_label = tk.Label(center, text=f"Duration: {next_task['time_minutes']} minutes", 
                             font=("Arial", 18), fg="black", bg="#FFE4E1")
        time_label.pack(pady=5)

        message = tk.Label(center, text="Take a break! 🐷", font=("Arial", 20, "italic"), 
                          fg="darkred", bg="#FFE4E1")
        message.pack(pady=15)

        button_frame = tk.Frame(center, bg="#FFE4E1")
        button_frame.pack(pady=20)

        dismiss_btn = tk.Button(button_frame, text="✅ Continue Loop", font=("Arial", 16), 
                               command=completion_win.destroy, bg="#90EE90", fg="black", 
                               relief="raised", bd=3, padx=20, pady=10)
        dismiss_btn.pack(side="left", padx=10)

        stop_btn = tk.Button(button_frame, text="❌ Stop & Quit", font=("Arial", 16), 
                            command=lambda: [self.stop_timer_loop(), completion_win.destroy(), self.quit_app()],
                            bg="#FFB6C1", fg="black", relief="raised", bd=3, padx=20, pady=10)
        stop_btn.pack(side="left", padx=10)

        self.flash_bg(completion_win, center, 0)

        completion_win.grab_set()
        completion_win.focus_force()
        completion_win.bell()

    def flash_bg(self, win, frame, count):
        if count < 6:
            color = "#FFFFE0" if frame["bg"] == "#FFE4E1" else "#FFE4E1"
            frame.configure(bg=color)
            for w in frame.winfo_children():
                if isinstance(w, (tk.Label, tk.Frame)):
                    w.configure(bg=color)
            win.after(500, lambda: self.flash_bg(win, frame, count + 1))

    def play_alert_sound(self):
        try:
            subprocess.run(['notify-send', f'🐷 Piggy Timer - {self.current_list_name}', 'Task completed!'], capture_output=True)
        except: 
            pass

    def hide_to_background(self):
        self.root.withdraw()
        try:
            subprocess.run(['notify-send', '🐷 Piggy Timer', f'Running {self.current_list_name} in background'], capture_output=True)
        except: 
            pass

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(100, lambda: self.root.attributes("-topmost", False))

    def on_closing(self):
        if self.timer_running:
            result = messagebox.askyesnocancel("Piggy Timer", "Timer is running. Hide to background?")
            if result is True:
                self.hide_to_background()
            elif result is False:
                self.stop_timer_loop()
                self.quit_app()
        else:
            self.quit_app()

    def create_default_tasks(self):
        """Create default tasks when no saved tasks exist"""
        self.task_lists = {
            "Default": [
                {"id": str(uuid.uuid4()), "name": "Work Session", "time_minutes": 25},
                {"id": str(uuid.uuid4()), "name": "Short Break", "time_minutes": 5},
                {"id": str(uuid.uuid4()), "name": "Deep Work", "time_minutes": 45}
            ],
            "Study": [
                {"id": str(uuid.uuid4()), "name": "Reading", "time_minutes": 30},
                {"id": str(uuid.uuid4()), "name": "Break", "time_minutes": 10},
                {"id": str(uuid.uuid4()), "name": "Practice", "time_minutes": 40}
            ]
        }
        
        # Clear existing tabs and create new ones
        for tab in self.notebook.tabs():
            self.notebook.forget(tab)
        
        for list_name in self.task_lists.keys():
            self.create_task_tab(list_name)
        
        self.current_list_name = "Default"
        self.notebook.select(0)  # Select first tab
        
        self.refresh_task_list()
        self.save_task_lists()
        print("✅ Created default task lists")

    def clear_state(self):
        """Clear state files on exit"""
        files_to_remove = [self.state_file, self.pid_file]
        
        for f in files_to_remove:
            try:
                if os.path.exists(f):
                    os.remove(f)
                    print(f"🗑️ Removed {f}")
            except Exception as e:
                print(f"❌ Error removing {f}: {e}")

    def check_background_timer(self):
        """Check for file changes and update accordingly"""
        if not self.timer_running:
            try:
                # Check if tasks file was modified
                if os.path.exists(self.tasks_file):
                    current_mtime = os.path.getmtime(self.tasks_file)
                    if not hasattr(self, '_last_tasks_mtime'):
                        self._last_tasks_mtime = current_mtime
                    elif current_mtime > self._last_tasks_mtime:
                        print("🔄 Tasks file changed, reloading...")
                        if self.load_task_lists():
                            self.refresh_task_list()
                        self._last_tasks_mtime = current_mtime
                
                # Check state file
                if os.path.exists(self.state_file):
                    current_mtime = os.path.getmtime(self.state_file)
                    if not hasattr(self, '_last_state_mtime'):
                        self._last_state_mtime = current_mtime
                    elif current_mtime > self._last_state_mtime:
                        print("🔄 State file changed, reloading...")
                        self.load_state()
                        self._last_state_mtime = current_mtime
                        
            except Exception as e:
                print(f"❌ Error checking background changes: {e}")
        
        self.root.after(5000, self.check_background_timer)

    def signal_handler(self, signum, frame):
        print(f"📡 Received signal {signum}, cleaning up...")
        self.loop_running = False
        self.timer_running = False
        self.save_state()
        self.clear_state()
        sys.exit(0)

    def quit_app(self):
        print("👋 Quitting application...")
        self.loop_running = False
        self.timer_running = False
        
        self.save_state()
        self.root.after(100, self._final_quit)

    def _final_quit(self):
        """Final quit after ensuring save is complete"""
        self.clear_state()
        try:
            self.root.quit()
            self.root.destroy()
        except:
            pass

    def run(self):
        try:
            print("🚀 Starting Enhanced Piggy Timer...")
            self.root.mainloop()
        except KeyboardInterrupt:
            print("\n⌨️ Keyboard interrupt received")
            self.quit_app()
        finally:
            self.save_state()

if __name__ == "__main__":
    print("🐷 Enhanced Multi-Task Piggy Timer Starting...")
    print(f"📁 Script location: {os.path.dirname(os.path.abspath(__file__))}")
    print(f"💻 System: {sys.platform}")
    print(f"🏠 Home directory: {os.path.expanduser('~')}")
    print(f"📝 Current working directory: {os.getcwd()}")
    
    # Check write permissions for common directories
    test_dirs = [
        os.path.expanduser("~/.config/piggytimer"),
        os.path.expanduser("~/.local/share/piggytimer"),
        os.path.expanduser("~"),
        os.getcwd(),
        "/tmp"
    ]
    
    for test_dir in test_dirs:
        try:
            if not os.path.exists(test_dir):
                os.makedirs(test_dir, mode=0o755, exist_ok=True)
            test_file = os.path.join(test_dir, "write_test.tmp")
            with open(test_file, "w") as f:
                f.write("test")
            os.remove(test_file)
            print(f"✅ {test_dir} - Writable")
        except Exception as e:
            print(f"❌ {test_dir} - Not writable: {e}")
    
    if sys.platform != "linux":
        print("⚠️ This app is designed for Linux systems.")
        print("📱 Some features (like notifications) may not work on other platforms.")
    
    try:
        app = MultiTaskPiggyTimer()
        app.run()
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()