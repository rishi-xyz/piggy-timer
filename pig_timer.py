#!/usr/bin/env python3

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
import subprocess
import sys
import os
import pickle
import signal
from datetime import datetime
import uuid

class MultiTaskPiggyTimer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🐷 Multi-Task Piggy Timer")
        self.root.geometry("600x500")
        self.root.minsize(550, 450)

        self.tasks = []
        self.current_task_index = 0
        self.timer_running = False
        self.remaining_time = 0
        self.start_time = None
        self.timer_thread = None
        self.default_time = 20  # Default 20 minutes
        self.loop_running = False
        self._memory_backup = None  # Fallback storage

        self.state_file, self.pid_file = self.get_state_file_paths()

        self.create_widgets()
        self.setup_window_behavior()
        self.load_tasks()
        self.check_background_timer()

        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)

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

        subtitle_label = ttk.Label(main_frame, text="Looping task timer with reminders", font=("Arial", 9))
        subtitle_label.grid(row=1, column=0, pady=(0, 15))

        # Task Management Section
        task_frame = ttk.LabelFrame(main_frame, text="Task Management", padding="10")
        task_frame.grid(row=2, column=0, sticky="nsew", pady=5)
        task_frame.columnconfigure(0, weight=1)
        task_frame.rowconfigure(1, weight=1)

        # Default time setting
        default_frame = ttk.Frame(task_frame)
        default_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ttk.Label(default_frame, text="Default task time (minutes):").pack(side="left")
        self.default_time_var = tk.StringVar(value=str(self.default_time))
        default_spinbox = ttk.Spinbox(default_frame, from_=1, to=180, textvariable=self.default_time_var, width=8)
        default_spinbox.pack(side="left", padx=5)
        ttk.Button(default_frame, text="Update Default", command=self.update_default_time).pack(side="left", padx=5)
        ttk.Button(default_frame, text="➕ Add Task", command=self.add_task).pack(side="right")

        # Task list
        list_frame = ttk.Frame(task_frame)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        # Treeview for tasks
        columns = ("Name", "Time (min)", "Status")
        self.task_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        
        for col in columns:
            self.task_tree.heading(col, text=col)
            self.task_tree.column(col, width=150)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.task_tree.yview)
        self.task_tree.configure(yscrollcommand=scrollbar.set)

        self.task_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Task control buttons
        task_buttons = ttk.Frame(task_frame)
        task_buttons.grid(row=2, column=0, pady=10)

        ttk.Button(task_buttons, text="✏️ Edit Task", command=self.edit_task).pack(side="left", padx=5)
        ttk.Button(task_buttons, text="🗑️ Delete Task", command=self.delete_task).pack(side="left", padx=5)
        ttk.Button(task_buttons, text="⬆️ Move Up", command=self.move_task_up).pack(side="left", padx=5)
        ttk.Button(task_buttons, text="⬇️ Move Down", command=self.move_task_down).pack(side="left", padx=5)

        # Timer Control Section
        control_frame = ttk.LabelFrame(main_frame, text="Timer Control", padding="10")
        control_frame.grid(row=3, column=0, sticky="ew", pady=5)

        self.status_label = ttk.Label(control_frame, text="Ready to start timer loop", font=("Arial", 12, "bold"))
        self.status_label.pack(pady=5)

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(control_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", pady=5)

        button_frame = ttk.Frame(control_frame)
        button_frame.pack(pady=10)

        self.start_button = ttk.Button(button_frame, text="▶ Start Loop", command=self.start_timer_loop)
        self.start_button.pack(side="left", padx=5)

        self.stop_button = ttk.Button(button_frame, text="⏹ Stop Loop", command=self.stop_timer_loop, state="disabled")
        self.stop_button.pack(side="left", padx=5)

        self.hide_button = ttk.Button(button_frame, text="📦 Hide", command=self.hide_to_background)
        self.hide_button.pack(side="left", padx=5)

        ttk.Button(button_frame, text="❌ Quit App", command=self.quit_app).pack(side="right", padx=5)

        ttk.Label(control_frame, text="💡 Timer continues looping even if hidden!", foreground="blue").pack(pady=5)

        # Debug info label
        debug_info = f"📁 Files: {os.path.basename(self.state_file)}, {os.path.basename(self.pid_file)}"
        ttk.Label(control_frame, text=debug_info, font=("Arial", 8), foreground="gray").pack()

    def get_state_file_paths(self):
        """Try to find a writable location for state files"""
        # For Arch Linux, prioritize XDG directories and user home
        possible_locations = [
            # XDG config directory (preferred on Linux)
            os.path.expanduser("~/.config/piggytimer"),
            # XDG data directory
            os.path.expanduser("~/.local/share/piggytimer"),
            # User's home directory
            os.path.expanduser("~"),
            # Current script directory
            os.path.dirname(os.path.abspath(__file__)),
            # Current working directory
            os.getcwd(),
            # Temp directory as last resort
            "/tmp"
        ]
        
        for location in possible_locations:
            try:
                # Ensure directory exists
                if not os.path.exists(location):
                    os.makedirs(location, mode=0o755, exist_ok=True)
                
                # Test if we can write to this location
                test_file = os.path.join(location, "piggy_timer_test.tmp")
                with open(test_file, "w") as f:
                    f.write("test")
                os.remove(test_file)
                
                # If we get here, the location is writable
                state_file = os.path.join(location, "piggy_timer_tasks_state.pkl")
                pid_file = os.path.join(location, "piggy_timer_pid.txt")
                
                print(f"✅ Using writable directory: {location}")
                return state_file, pid_file
                
            except Exception as e:
                print(f"❌ Cannot write to {location}: {e}")
                continue
        
        # If all locations fail, use temp directory without testing
        print("⚠️ Using /tmp as fallback (data may not persist after reboot)")
        return "/tmp/piggy_timer_tasks_state.pkl", "/tmp/piggy_timer_pid.txt"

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

    def update_default_time(self):
        try:
            new_default = int(self.default_time_var.get())
            if 1 <= new_default <= 300:
                self.default_time = new_default
                self.save_tasks()  # Save the updated default time
                messagebox.showinfo("Success", f"Default time updated to {self.default_time} minutes")
            else:
                messagebox.showerror("Error", "Time must be between 1 and 300 minutes!")
                self.default_time_var.set(str(self.default_time))
        except ValueError:
            messagebox.showerror("Error", "Invalid time value!")
            self.default_time_var.set(str(self.default_time))

    def add_task(self):
        name = simpledialog.askstring("Add Task", "Enter task name:", initialvalue=f"Task {len(self.tasks) + 1}")
        if name and name.strip():
            task = {
                "id": str(uuid.uuid4()),
                "name": name.strip(),
                "time_minutes": self.default_time
            }
            self.tasks.append(task)
            self.refresh_task_list()
            self.save_tasks()
            print(f"Added task: {task['name']} ({task['time_minutes']} min)")

    def edit_task(self):
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to edit")
            return

        item = selection[0]
        task_index = self.task_tree.index(item)

        if task_index >= len(self.tasks):
            messagebox.showerror("Error", "Invalid task selection")
            return

        task = self.tasks[task_index]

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

        # Main frame for better padding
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
                    # Update the task
                    old_name = task["name"]
                    task["name"] = new_name
                    task["time_minutes"] = new_time
                    
                    # Refresh the display
                    self.refresh_task_list()
                    
                    # Reselect the edited item
                    items = self.task_tree.get_children()
                    if task_index < len(items):
                        self.task_tree.selection_set(items[task_index])
                        self.task_tree.focus(items[task_index])
                    
                    # Save to file
                    if self.save_tasks():
                        print(f"✅ Updated task: '{old_name}' -> '{new_name}' ({new_time} min)")
                        edit_window.destroy()
                    else:
                        messagebox.showerror("Save Error", "Could not save changes. Check file permissions.")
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

        # Keyboard shortcuts
        edit_window.bind('<Return>', lambda e: save_changes())
        edit_window.bind('<Escape>', lambda e: cancel_edit())

    def delete_task(self):
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to delete")
            return

        item = selection[0]
        task_index = self.task_tree.index(item)
        
        if 0 <= task_index < len(self.tasks):
            task_name = self.tasks[task_index]["name"]
            
            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{task_name}'?"):
                # If we're deleting the current task and timer is running, stop it
                if task_index == self.current_task_index and self.timer_running:
                    self.stop_timer_loop()
                
                # Remove the task
                self.tasks.pop(task_index)
                print(f"Deleted task: {task_name}")
                
                # Adjust current_task_index if necessary
                if task_index < self.current_task_index:
                    self.current_task_index -= 1
                elif task_index == self.current_task_index and self.current_task_index >= len(self.tasks):
                    self.current_task_index = 0 if self.tasks else 0
                
                self.refresh_task_list()
                self.save_tasks()
                
                if not self.tasks and self.timer_running:
                    self.stop_timer_loop()
                    messagebox.showinfo("Info", "All tasks deleted. Timer stopped.")

    def move_task_up(self):
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to move")
            return

        index = self.task_tree.index(selection[0])
        if index > 0:
            # Swap tasks
            self.tasks[index], self.tasks[index-1] = self.tasks[index-1], self.tasks[index]
            
            # Adjust current_task_index if necessary
            if self.current_task_index == index:
                self.current_task_index = index - 1
            elif self.current_task_index == index - 1:
                self.current_task_index = index
                
            self.refresh_task_list()
            self.save_tasks()
            
            # Reselect the moved item
            new_items = self.task_tree.get_children()
            if index - 1 < len(new_items):
                self.task_tree.selection_set(new_items[index - 1])

    def move_task_down(self):
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to move")
            return

        index = self.task_tree.index(selection[0])
        if index < len(self.tasks) - 1:
            # Swap tasks
            self.tasks[index], self.tasks[index+1] = self.tasks[index+1], self.tasks[index]
            
            # Adjust current_task_index if necessary  
            if self.current_task_index == index:
                self.current_task_index = index + 1
            elif self.current_task_index == index + 1:
                self.current_task_index = index
                
            self.refresh_task_list()
            self.save_tasks()
            
            # Reselect the moved item
            new_items = self.task_tree.get_children()
            if index + 1 < len(new_items):
                self.task_tree.selection_set(new_items[index + 1])

    def refresh_task_list(self):
        # Clear existing items
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)

        # Add tasks to the tree
        for i, task in enumerate(self.tasks):
            status = "🔄 Current" if i == self.current_task_index and self.timer_running else "⏸️ Waiting"
            self.task_tree.insert("", "end", values=(task["name"], task["time_minutes"], status))

    def start_timer_loop(self):
        if not self.tasks:
            messagebox.showwarning("Warning", "Please add at least one task before starting!")
            return

        self.loop_running = True
        self.timer_running = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        
        self.start_current_task()

    def start_current_task(self):
        if not self.tasks or not self.loop_running:
            return

        current_task = self.tasks[self.current_task_index]
        self.remaining_time = current_task["time_minutes"] * 60
        self.start_time = datetime.now()
        
        self.refresh_task_list()
        self.save_tasks()

        self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
        self.timer_thread.start()

    def stop_timer_loop(self):
        self.loop_running = False
        self.timer_running = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Timer loop stopped")
        self.progress_var.set(0)
        self.refresh_task_list()
        self.save_tasks()  # Save the stopped state

    def run_timer(self):
        total_time = self.tasks[self.current_task_index]["time_minutes"] * 60
        
        while self.timer_running and self.remaining_time > 0 and self.loop_running:
            mins, secs = divmod(self.remaining_time, 60)
            hrs, mins = divmod(mins, 60)
            progress = ((total_time - self.remaining_time) / total_time) * 100
            
            current_task_name = self.tasks[self.current_task_index]["name"]

            self.safe_ui(lambda: [
                self.status_label.config(text=f"⏰ {current_task_name}: {hrs:02d}:{mins:02d}:{secs:02d}"),
                self.progress_var.set(progress)
            ])

            self.save_tasks()
            time.sleep(1)
            self.remaining_time -= 1

        if self.loop_running and self.timer_running:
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
            subprocess.run(['notify-send', '🐷 Piggy Timer', 'Task completed!'], capture_output=True)
        except: 
            pass

    def hide_to_background(self):
        self.root.withdraw()
        try:
            subprocess.run(['notify-send', '🐷 Piggy Timer', 'Running in background'], capture_output=True)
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

    def save_tasks(self):
        """Save tasks with improved error handling and return success status"""
        state = {
            "tasks": self.tasks,
            "current_task_index": self.current_task_index,
            "loop_running": self.loop_running,
            "timer_running": self.timer_running,
            "default_time": self.default_time,
            "remaining_time": self.remaining_time,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "pid": os.getpid()
        }
        
        # Store in memory backup first
        self._memory_backup = state.copy()
        
        # Try to save to file with better error handling
        for attempt in range(2):
            try:
                # Ensure directory exists
                directory = os.path.dirname(self.state_file)
                if directory and not os.path.exists(directory):
                    os.makedirs(directory, mode=0o755, exist_ok=True)
                
                # Create a temporary file first, then move it (atomic operation)
                temp_file = self.state_file + ".tmp"
                
                with open(temp_file, "wb") as f:
                    pickle.dump(state, f, protocol=pickle.HIGHEST_PROTOCOL)
                
                # Atomic move
                os.rename(temp_file, self.state_file)
                
                # Save PID file
                with open(self.pid_file, "w") as f:
                    f.write(str(os.getpid()))
                
                # Set proper permissions
                try:
                    os.chmod(self.state_file, 0o644)
                    os.chmod(self.pid_file, 0o644)
                except:
                    pass  # Permissions might not be changeable, but that's ok
                
                print(f"✅ Saved state with {len(self.tasks)} tasks to {self.state_file}")
                return True
                
            except Exception as e:
                print(f"❌ Error saving state (attempt {attempt + 1}): {e}")
                
                # On first failure, try alternative location
                if attempt == 0:
                    fallback_dir = os.path.expanduser("~/.local/share")
                    if not os.path.exists(fallback_dir):
                        os.makedirs(fallback_dir, mode=0o755, exist_ok=True)
                    self.state_file = os.path.join(fallback_dir, "piggy_timer_tasks_state.pkl")
                    self.pid_file = os.path.join(fallback_dir, "piggy_timer_pid.txt")
                    continue
        
        print("❌ Failed to save state to file, but kept in memory backup")
        return False

    def load_tasks(self):
        """Load tasks with improved error handling"""
        print(f"🔍 Looking for state file: {self.state_file}")
        
        # Check if we have a memory backup first
        if hasattr(self, '_memory_backup') and self._memory_backup:
            print("💾 Using memory backup...")
            try:
                state = self._memory_backup
                self.tasks = state.get("tasks", [])
                self.current_task_index = state.get("current_task_index", 0)
                self.default_time = state.get("default_time", 20)
                self.default_time_var.set(str(self.default_time))
                self.refresh_task_list()
                print(f"✅ Loaded {len(self.tasks)} tasks from memory backup")
                return
            except Exception as e:
                print(f"❌ Error loading from memory backup: {e}")
        
        # List of possible locations to check
        possible_files = [
            self.state_file,
            os.path.join(os.path.expanduser("~/.config/pigggytimer"), "piggy_timer_tasks_state.pkl"),
            os.path.join(os.path.expanduser("~/.local/share/piggy_timer"), "piggy_timer_tasks_state.pkl"),
            os.path.join(os.path.expanduser("~"), "piggy_timer_tasks_state.pkl"),
            os.path.join("/tmp", "piggy_timer_tasks_state.pkl")
        ]
        
        state_file_found = None
        for possible_file in possible_files:
            if os.path.exists(possible_file):
                try:
                    # Test if file is readable and valid
                    with open(possible_file, "rb") as f:
                        test_state = pickle.load(f)
                    if isinstance(test_state, dict) and "tasks" in test_state:
                        state_file_found = possible_file
                        print(f"📂 Found valid state file at: {possible_file}")
                        break
                except Exception as e:
                    print(f"❌ Invalid state file at {possible_file}: {e}")
                    continue
        
        if state_file_found:
            try:
                with open(state_file_found, "rb") as f:
                    state = pickle.load(f)
                
                # Update our state file path to the found location
                self.state_file = state_file_found
                self.pid_file = state_file_found.replace("_state.pkl", "_pid.txt")
                
                # Load tasks and settings with validation
                self.tasks = state.get("tasks", [])
                self.current_task_index = max(0, min(state.get("current_task_index", 0), len(self.tasks) - 1)) if self.tasks else 0
                self.default_time = state.get("default_time", 20)
                self.default_time_var.set(str(self.default_time))
                
                # Ensure all tasks have required fields
                for task in self.tasks:
                    if "id" not in task:
                        task["id"] = str(uuid.uuid4())
                    if "name" not in task:
                        task["name"] = "Unknown Task"
                    if "time_minutes" not in task:
                        task["time_minutes"] = self.default_time
                
                # Only resume timer if we have tasks and it was actually running
                if self.tasks and state.get("timer_running") and state.get("start_time"):
                    print("⏰ Resuming timer...")
                    try:
                        start_time = datetime.fromisoformat(state["start_time"])
                        elapsed = (datetime.now() - start_time).total_seconds()
                        total_task_time = self.tasks[self.current_task_index]["time_minutes"] * 60
                        remaining = total_task_time - elapsed
                        
                        if remaining > 0:
                            self.remaining_time = int(remaining)
                            self.start_time = start_time
                            self.timer_running = True
                            self.loop_running = state.get("loop_running", False)
                            
                            self.start_button.config(state="disabled")
                            self.stop_button.config(state="normal")
                            self.status_label.config(text="⏰ Resumed background timer")
                            
                            self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
                            self.timer_thread.start()
                        else:
                            # Task should have finished, trigger completion
                            if state.get("loop_running"):
                                self.loop_running = True
                                self.task_finished()
                    except Exception as e:
                        print(f"❌ Error resuming timer: {e}")
                
                self.refresh_task_list()
                print(f"✅ Loaded {len(self.tasks)} tasks from state file")
                
            except Exception as e:
                print(f"❌ Error loading state: {e}")
                print("📝 Creating default tasks...")
                self.create_default_tasks()
        else:
            print("📝 No valid state file found, creating default tasks...")
            self.create_default_tasks()

    def create_default_tasks(self):
        """Create default tasks only when no saved tasks exist"""
        self.tasks = [
            {"id": str(uuid.uuid4()), "name": "Work Session", "time_minutes": 25},
            {"id": str(uuid.uuid4()), "name": "Short Break", "time_minutes": 5},
            {"id": str(uuid.uuid4()), "name": "Deep Work", "time_minutes": 45}
        ]
        self.refresh_task_list()
        self.save_tasks()
        print("✅ Created default tasks")

    def clear_state(self):
        """Clear state files on exit"""
        files_to_remove = [self.state_file, self.pid_file]
        
        # Also check for files in other locations
        for location in [os.path.expanduser("~/.config/piggytimer"), os.path.expanduser("~/.local/share/piggytimer"), "/tmp"]:
            files_to_remove.extend([
                os.path.join(location, "piggy_timer_tasks_state.pkl"),
                os.path.join(location, "piggy_timer_pid.txt")
            ])
        
        for f in files_to_remove:
            try:
                if os.path.exists(f):
                    os.remove(f)
                    print(f"🗑️ Removed {f}")
            except Exception as e:
                print(f"❌ Error removing {f}: {e}")

    def check_background_timer(self):
        """Check for background timer updates less frequently to avoid conflicts"""
        # Only reload if timer is not currently running and no UI operations are in progress
        if not self.timer_running and not hasattr(self, '_editing_task'):
            try:
                # Check if state file was modified by another instance
                if os.path.exists(self.state_file):
                    current_mtime = os.path.getmtime(self.state_file)
                    if not hasattr(self, '_last_mtime'):
                        self._last_mtime = current_mtime
                    elif current_mtime > self._last_mtime:
                        print("🔄 State file changed, reloading...")
                        self.load_tasks()
                        self._last_mtime = current_mtime
            except Exception as e:
                print(f"❌ Error checking background timer: {e}")
        
        # Check less frequently to reduce I/O
        self.root.after(10000, self.check_background_timer)

    def signal_handler(self, signum, frame):
        print(f"📡 Received signal {signum}, cleaning up...")
        self.loop_running = False
        self.timer_running = False
        self.save_tasks()  # Save current state before exit
        self.clear_state()
        sys.exit(0)

    def quit_app(self):
        print("👋 Quitting application...")
        self.loop_running = False
        self.timer_running = False
        
        # Save current state before quitting
        self.save_tasks()
        
        # Small delay to ensure save completes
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
            print("🚀 Starting Piggy Timer...")
            self.root.mainloop()
        except KeyboardInterrupt:
            print("\n⌨️ Keyboard interrupt received")
            self.quit_app()
        finally:
            # Ensure cleanup happens
            self.save_tasks()

if __name__ == "__main__":
    print("🐷 Multi-Task Piggy Timer Starting...")
    print(f"📁 Script location: {os.path.dirname(os.path.abspath(__file__))}")
    print(f"💻 System: {sys.platform}")
    print(f"🏠 Home directory: {os.path.expanduser('~')}")
    print(f"📝 Current working directory: {os.getcwd()}")
    
    # Check write permissions for common directories on Arch Linux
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