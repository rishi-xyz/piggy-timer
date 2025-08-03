# pig_timer.py
#!/usr/bin/env python3

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import subprocess
import sys
import os
import pickle
import signal
from datetime import datetime

class PigTimer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🐷 Pig Timer")
        self.root.geometry("450x350")
        self.root.minsize(400, 300)

        self.timer_running = False
        self.remaining_time = 0
        self.total_time = 0
        self.start_time = None
        self.timer_thread = None

        self.state_file = os.path.expanduser("~/.pig_timer_state")
        self.pid_file = os.path.expanduser("~/.pig_timer_pid")

        self.create_widgets()
        self.setup_window_behavior()
        self.load_state()
        self.check_background_timer()

        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)

    def create_widgets(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", padding=6, relief="flat", font=("Arial", 11))
        style.configure("TLabel", font=("Arial", 11))
        style.configure("TLabelFrame.Label", font=("Arial", 12, "bold"))
        style.configure("TProgressbar", thickness=18)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(sticky="nsew")

        title_label = ttk.Label(main_frame, text="🐷 PIG TIMER", font=("Arial", 20, "bold"))
        title_label.pack(pady=(0, 4))

        subtitle_label = ttk.Label(main_frame, text="Time to change reminder", font=("Arial", 10))
        subtitle_label.pack(pady=(0, 15))

        self.hours_var = tk.StringVar(value="0")
        self.minutes_var = tk.StringVar(value="25")
        self.seconds_var = tk.StringVar(value="0")

        input_frame = ttk.Frame(main_frame)
        input_frame.pack(pady=5)

        for i, (label, var, maxval) in enumerate([
            ("Hours", self.hours_var, 23),
            ("Minutes", self.minutes_var, 59),
            ("Seconds", self.seconds_var, 59)
        ]):
            sub = ttk.Frame(input_frame)
            sub.grid(row=0, column=i, padx=5)
            ttk.Label(sub, text=label).pack()
            ttk.Spinbox(sub, from_=0, to=maxval, textvariable=var, width=5, justify="center").pack()

        self.status_label = ttk.Label(main_frame, text="Ready to start timer", font=("Arial", 14, "bold"))
        self.status_label.pack(pady=10)

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", pady=5)

        controls = ttk.Frame(main_frame)
        controls.pack(pady=10, fill="x")

        self.start_button = ttk.Button(controls, text="▶ Start", command=self.start_timer)
        self.start_button.pack(side="left", expand=True, fill="x", padx=5)

        self.stop_button = ttk.Button(controls, text="⏹ Stop", command=self.stop_timer, state="disabled")
        self.stop_button.pack(side="left", expand=True, fill="x", padx=5)

        self.hide_button = ttk.Button(controls, text="📦 Hide", command=self.hide_to_background)
        self.hide_button.pack(side="left", expand=True, fill="x", padx=5)

        preset_frame = ttk.Frame(main_frame)
        preset_frame.pack(pady=10, fill="x")
        for text, h, m, s in [("⏰ 5 min", 0, 5, 0), ("🍅 25 min", 0, 25, 0), ("☕ 1 hour", 1, 0, 0)]:
            ttk.Button(preset_frame, text=text,
                       command=lambda h=h, m=m, s=s: self.set_preset(h, m, s)).pack(side="left", expand=True, fill="x", padx=3)

        ttk.Label(main_frame, text="💡 Timer continues even if hidden!", foreground="blue").pack(pady=5)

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

    def set_preset(self, h, m, s):
        self.hours_var.set(str(h))
        self.minutes_var.set(str(m))
        self.seconds_var.set(str(s))

    def start_timer(self):
        try:
            h = int(self.hours_var.get())
            m = int(self.minutes_var.get())
            s = int(self.seconds_var.get())
            total = h * 3600 + m * 60 + s

            if total <= 0:
                messagebox.showerror("Error", "Set a valid time!")
                return

            self.remaining_time = total
            self.total_time = total
            self.timer_running = True
            self.start_time = datetime.now()

            self.start_button.config(state="disabled")
            self.stop_button.config(state="normal")

            self.save_state()

            self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
            self.timer_thread.start()

        except ValueError:
            messagebox.showerror("Error", "Invalid time values!")

    def stop_timer(self):
        self.timer_running = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Timer stopped")
        self.progress_var.set(0)
        self.clear_state()

    def run_timer(self):
        while self.timer_running and self.remaining_time > 0:
            mins, secs = divmod(self.remaining_time, 60)
            hrs, mins = divmod(mins, 60)
            progress = ((self.total_time - self.remaining_time) / self.total_time) * 100

            self.safe_ui(lambda: [
                self.status_label.config(text=f"⏰ Time left: {hrs:02d}:{mins:02d}:{secs:02d}"),
                self.progress_var.set(progress)
            ])

            self.save_state()
            time.sleep(1)
            self.remaining_time -= 1

        if self.timer_running:
            self.safe_ui(self.timer_finished)

    def safe_ui(self, func):
        try:
            if callable(func): self.root.after(0, func)
            else: self.root.after(0, lambda: [f() for f in func])
        except: pass

    def timer_finished(self):
        self.timer_running = False
        self.status_label.config(text="🎉 Time's up!")
        self.progress_var.set(100)
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.clear_state()
        self.show_pig_ui()
        self.play_alert_sound()
        self.show_window()

    def show_pig_ui(self):
        pig_win = tk.Toplevel(self.root)
        pig_win.title("🐷 TIME'S UP!")
        pig_win.attributes("-fullscreen", True)
        pig_win.attributes("-topmost", True)
        pig_win.configure(bg="#FFC0CB")

        center = tk.Frame(pig_win, bg="#FFC0CB")
        center.place(relx=0.5, rely=0.5, anchor="center")

        pig_art = tk.Label(center, text="🐽 TIME TO CHANGE! 🐽", font=("Arial", 38, "bold"), fg="darkred", bg="#FFC0CB")
        pig_art.pack(pady=30)

        face = tk.Label(center, text="(◕‿◕✿)", font=("Arial", 80), fg="purple", bg="#FFC0CB")
        face.pack()

        message = tk.Label(center, text="Stop. Stretch. Move. 🐷", font=("Arial", 24, "italic"), fg="black", bg="#FFC0CB")
        message.pack(pady=10)

        dismiss = tk.Button(center, text="✅ Got it!", font=("Arial", 18), command=pig_win.destroy,
                            bg="#FF69B4", fg="white", relief="raised", bd=3, padx=20, pady=10)
        dismiss.pack(pady=30)

        self.flash_bg(pig_win, center, 0)

        pig_win.grab_set()
        pig_win.focus_force()
        pig_win.bell()

    def flash_bg(self, win, frame, count):
        if count < 8:
            color = "#FFFF99" if frame["bg"] == "#FFC0CB" else "#FFC0CB"
            frame.configure(bg=color)
            for w in frame.winfo_children():
                w.configure(bg=color)
            win.after(400, lambda: self.flash_bg(win, frame, count + 1))

    def play_alert_sound(self):
        try:
            subprocess.run(['notify-send', '🐷 Pig Timer', 'Time to change!'], capture_output=True)
        except: pass

    def hide_to_background(self):
        self.root.withdraw()
        try:
            subprocess.run(['notify-send', '🐷 Pig Timer', 'Timer running in background'], capture_output=True)
        except: pass

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(100, lambda: self.root.attributes("-topmost", False))

    def on_closing(self):
        if self.timer_running:
            result = messagebox.askyesnocancel("Pig Timer", "Timer is running. Hide to background?")
            if result is True:
                self.hide_to_background()
            elif result is False:
                self.stop_timer()
                self.quit_app()
        else:
            self.quit_app()

    def save_state(self):
        if self.timer_running:
            state = {
                "timer_running": self.timer_running,
                "start_time": self.start_time.isoformat(),
                "total_time": self.total_time,
                "pid": os.getpid()
            }
            try:
                with open(self.state_file, "wb") as f:
                    pickle.dump(state, f)
                with open(self.pid_file, "w") as f:
                    f.write(str(os.getpid()))
            except:
                pass

    def load_state(self):
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, "rb") as f:
                    state = pickle.load(f)
                if state.get("timer_running"):
                    start = datetime.fromisoformat(state["start_time"])
                    elapsed = (datetime.now() - start).total_seconds()
                    remaining = state["total_time"] - elapsed
                    if remaining > 0:
                        self.remaining_time = int(remaining)
                        self.total_time = state["total_time"]
                        self.start_time = start
                        self.timer_running = True
                        self.start_button.config(state="disabled")
                        self.stop_button.config(state="normal")
                        self.status_label.config(text="⏰ Resumed background timer")
                        self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
                        self.timer_thread.start()
                    else:
                        self.clear_state()
                        self.timer_finished()
        except:
            self.clear_state()

    def clear_state(self):
        for f in [self.state_file, self.pid_file]:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except:
                pass

    def check_background_timer(self):
        if not self.timer_running:
            self.load_state()
        self.root.after(5000, self.check_background_timer)

    def signal_handler(self, signum, frame):
        self.clear_state()
        sys.exit(0)

    def quit_app(self):
        self.timer_running = False
        self.clear_state()
        self.root.quit()

    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.quit_app()

if __name__ == "__main__":
    if sys.platform != "linux":
        print("This app is designed for Linux systems.")
        sys.exit(1)

    PigTimer().run()
