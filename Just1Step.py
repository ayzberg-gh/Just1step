import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import requests
import sqlite3
import time
import winsound
import os
import random
from datetime import datetime
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DB_PATH = os.path.join(os.path.expanduser("~"), "lazynote.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS lazy_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, timestamp TEXT)''')
    conn.commit()
    conn.close()

import httpx
import random
import urllib.parse
import json
import requests
import g4f

def get_ai_response(prompt, is_plan=False):
    if is_plan:
        instruction = "Create a detailed 24-hour daily schedule based on the user's lazy peaks. Format: 'HH:MM - Task'. Be blunt, motivational, and strict. No markdown."
    else:
        instruction = "Short 3-step plan. Blunt. No markdown."
        
    full_query = f"{instruction} {prompt}"
    
    provider_map = [
        ("Blackbox", "gpt-4o"),
        ("DDG", "gpt-4o-mini"),
        ("PollinationsAI", "openai"),
        ("DarkAI", "gpt-4o"),
        ("DeepInfra", "meta-llama/Llama-3-70b-chat")
    ]

    for p_name, p_model in provider_map:
        try:
            provider_class = getattr(g4f.Provider, p_name, None)
            if not provider_class: continue

            print(f"Attempting: {p_name} for {'Plan' if is_plan else 'Chat'}")
            response = g4f.ChatCompletion.create(
                model=p_model,
                provider=provider_class,
                messages=[{"role": "user", "content": full_query}],
            )
            
            if response and len(str(response)) > 10:
                return str(response).strip()
                
        except Exception as e:
            print(f"Provider {p_name} failed: {e}")
            continue

    return "All providers are currently busy. Try again later."

class LazyApp:
    def __init__(self, root):
        init_db()
        self.root = root
        self.root.title("Just1Step")
        self.root.geometry("450x800")
        self.root.configure(bg="#FDF0E9") 
        
        self.bg_color = "#FDF0E9"
        self.card_color = "#D8C3C3" 
        self.text_color = "#2D2D2D"
        self.accent_color = "#A68A8A"
        
        self.current_user_id = None
        self.current_username = ""
        self.timer_running = False
        self.total_minutes = 25
        self.seconds_left = 1500

        self.main_container = tk.Frame(self.root, bg=self.bg_color)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)
        
        self.show_login_screen()

    def clear_screen(self):
        self.timer_running = False
        for w in self.main_container.winfo_children(): w.destroy()

    def show_login_screen(self):
        self.clear_screen()
        tk.Label(self.main_container, text="WELCOME BACK", font=("Georgia", 22), bg=self.bg_color).pack(pady=40)
        tk.Label(self.main_container, text="Username", bg=self.bg_color, fg="gray").pack(anchor="w")
        u = tk.Entry(self.main_container, font=("Arial", 12), bd=0); u.pack(fill=tk.X, pady=5, ipady=8)
        tk.Label(self.main_container, text="Password", bg=self.bg_color, fg="gray").pack(anchor="w", pady=(10,0))
        p = tk.Entry(self.main_container, font=("Arial", 12), bd=0, show="*"); p.pack(fill=tk.X, pady=5, ipady=8)
        tk.Button(self.main_container, text="LOGIN", bg=self.accent_color, fg="white", font=("Arial", 12, "bold"), bd=0,
                  command=lambda: self.login(u.get(), p.get())).pack(fill=tk.X, pady=20, ipady=10)
        tk.Button(self.main_container, text="Create Account", bg=self.bg_color, fg=self.accent_color, bd=0, command=self.show_register_screen).pack()

    def show_register_screen(self):
        self.clear_screen()
        tk.Label(self.main_container, text="SIGN UP", font=("Georgia", 22), bg=self.bg_color).pack(pady=40)
        tk.Label(self.main_container, text="New Username", bg=self.bg_color, fg="gray").pack(anchor="w")
        u = tk.Entry(self.main_container, font=("Arial", 12), bd=0); u.pack(fill=tk.X, pady=5, ipady=8)
        tk.Label(self.main_container, text="New Password", bg=self.bg_color, fg="gray").pack(anchor="w", pady=(10,0))
        p = tk.Entry(self.main_container, font=("Arial", 12), bd=0, show="*"); p.pack(fill=tk.X, pady=5, ipady=8)
        tk.Button(self.main_container, text="REGISTER", bg=self.accent_color, fg="white", font=("Arial", 12, "bold"), bd=0,
                  command=lambda: self.register(u.get(), p.get())).pack(fill=tk.X, pady=20, ipady=10)
        tk.Button(self.main_container, text="Back to Login", bg=self.bg_color, bd=0, command=self.show_login_screen).pack()

    def login(self, u, p):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username=? AND password=?", (u, p))
        res = cur.fetchone()
        conn.close()
        if res:
            self.current_user_id = res[0]; self.current_username = u; self.show_dashboard()
        else:
            messagebox.showerror("Error", "Wrong username or password")

    def register(self, u, p):
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (username, password) VALUES (?,?)", (u, p))
            conn.commit(); messagebox.showinfo("Success", "Account created!"); self.show_login_screen()
        except: messagebox.showerror("Error", "Username taken")
        finally: conn.close()

    def show_dashboard(self):
        self.clear_screen()
        header = tk.Frame(self.main_container, bg=self.bg_color)
        header.pack(fill=tk.X, pady=(10, 20))
        tk.Label(header, text=f"HI, {self.current_username.upper()}!", font=("Georgia", 18), bg=self.bg_color).pack(side=tk.LEFT)
        
        self.create_card("I feel lazy", "Talk to your AI Coach.", self.card_color, self.handle_lazy_click)
        self.create_card("Efficiency Plan", "AI builds your schedule.", self.card_color, self.show_efficiency_plan)
        self.create_card("Focus Timer", "Pomodoro with breaks.", self.card_color, self.show_pomodoro)
        tk.Button(self.main_container, text="LOGOUT", font=("Arial", 8), bg=self.bg_color, fg="gray", bd=0, command=self.show_login_screen).pack(pady=20)

    def create_card(self, title, subtitle, color, command):
        f = tk.Frame(self.main_container, bg=color, cursor="hand2")
        f.pack(fill=tk.X, pady=10, ipady=15)
        f.bind("<Button-1>", lambda e: command())
        l1 = tk.Label(f, text=title, font=("Georgia", 14, "bold"), bg=color); l1.pack(anchor="w", padx=20); l1.bind("<Button-1>", lambda e: command())
        l2 = tk.Label(f, text=subtitle, font=("Arial", 9), bg=color, fg="#5E5E5E"); l2.pack(anchor="w", padx=20); l2.bind("<Button-1>", lambda e: command())

    def handle_lazy_click(self):
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("INSERT INTO lazy_logs (user_id, timestamp) VALUES (?,?)", (self.current_user_id, datetime.now().strftime("%H:%M")))
        conn.commit(); conn.close()
        self.show_chat()

    def show_chat(self):
        self.clear_screen()
        tk.Label(self.main_container, text="Why do you feel lazy?", font=("Georgia", 15), bg=self.bg_color).pack(pady=10)
        self.chat_area = scrolledtext.ScrolledText(self.main_container, bg="white", font=("Georgia", 12), bd=0, padx=10, pady=10)
        self.chat_area.pack(fill=tk.BOTH, expand=True, pady=10)
        self.input_field = tk.Entry(self.main_container, font=("Arial", 13), bd=0); self.input_field.pack(fill=tk.X, ipady=15)
        self.input_field.bind("<Return>", lambda e: self.send_to_ai())
        btns = tk.Frame(self.main_container, bg=self.bg_color); btns.pack(fill=tk.X, pady=10)
        tk.Button(btns, text="SEND", bg=self.accent_color, fg="white", bd=0, padx=15, command=self.send_to_ai).pack(side=tk.RIGHT)
        tk.Button(btns, text="BACK", bg=self.bg_color, fg="gray", bd=0, command=self.show_dashboard).pack(side=tk.LEFT)

    def send_to_ai(self):
        msg = self.input_field.get()
        if msg:
            self.input_field.delete(0, tk.END)
            self.update_chat(f"You: {msg}")
            threading.Thread(target=lambda: self.update_chat(f"Coach: {get_ai_response(msg, is_plan=False)}\n"), daemon=True).start()

    def update_chat(self, msg):
        if hasattr(self, 'chat_area'):
            self.chat_area.config(state=tk.NORMAL); self.chat_area.insert(tk.END, msg + "\n"); self.chat_area.config(state=tk.DISABLED); self.chat_area.see(tk.END)

    def show_pomodoro(self):
        self.clear_screen()
        self.total_minutes = 25; self.seconds_left = 1500
        tk.Label(self.main_container, text="Focus Timer", font=("Georgia", 20), bg=self.bg_color).pack(pady=10)
        
        adj = tk.Frame(self.main_container, bg=self.bg_color); adj.pack(pady=10)
        tk.Button(adj, text="▼", font=("Arial", 12), bg=self.card_color, bd=0, command=lambda: self.adjust_time(-5)).pack(side=tk.LEFT, padx=10)
        self.time_display = tk.Label(adj, text=f"{self.total_minutes} min", font=("Arial", 14, "bold"), bg=self.bg_color)
        self.time_display.pack(side=tk.LEFT)
        tk.Button(adj, text="▲", font=("Arial", 12), bg=self.card_color, bd=0, command=lambda: self.adjust_time(5)).pack(side=tk.LEFT, padx=10)
        
        self.canvas = tk.Canvas(self.main_container, width=200, height=200, bg=self.bg_color, highlightthickness=0)
        self.canvas.pack(pady=5)
        self.canvas.create_oval(10, 10, 190, 190, outline=self.card_color, width=5)
        self.timer_text = self.canvas.create_text(100, 100, text="25:00", font=("Arial", 30, "bold"), fill=self.text_color)

        self.break_info = tk.Label(self.main_container, text="No breaks planned.", font=("Arial", 10, "bold"), bg=self.bg_color, fg="#A68A8A")
        self.break_info.pack(pady=5)

        self.start_btn = tk.Button(self.main_container, text="▶ Start focus session", bg="#333333", fg="white", font=("Arial", 12, "bold"), bd=0, command=self.toggle_timer)
        self.start_btn.pack(fill=tk.X, ipady=15, pady=10)
        tk.Button(self.main_container, text="BACK", bg=self.bg_color, bd=0, fg="gray", command=self.show_dashboard).pack()
        self.update_break_logic()

    def adjust_time(self, amount):
        if not self.timer_running:
            self.total_minutes = max(5, self.total_minutes + amount)
            self.seconds_left = self.total_minutes * 60
            self.time_display.config(text=f"{self.total_minutes} min")
            self.canvas.itemconfig(self.timer_text, text=f"{self.total_minutes:02d}:00")
            self.update_break_logic()

    def update_break_logic(self):
        if self.total_minutes < 35:
            self.break_info.config(text="You'll not have any breaks.", fg="#A68A8A")
        else:
            num = self.total_minutes // 30
            self.break_info.config(text=f"Focus plan: {num} break(s) included", fg="#4CAF50")

    def toggle_timer(self):
        if not self.timer_running:
            self.timer_running = True; self.start_btn.config(text="■ Stop session", bg=self.accent_color)
            threading.Thread(target=self.run_engine, daemon=True).start()
        else: self.timer_running = False; self.start_btn.config(text="▶ Start focus session", bg="#333333")

    def run_engine(self):
        while self.seconds_left > 0 and self.timer_running:
            time.sleep(1); self.seconds_left -= 1
            m, s = divmod(self.seconds_left, 60)
            self.root.after(0, lambda: self.canvas.itemconfig(self.timer_text, text=f"{m:02d}:{s:02d}"))
        if self.seconds_left <= 0: winsound.Beep(1000, 500); self.root.after(0, self.show_pomodoro)

    def show_efficiency_plan(self):
        self.clear_screen()
        tk.Label(self.main_container, text="EFFICIENCY PLAN", font=("Georgia", 18, "bold"), bg=self.bg_color).pack(pady=20)
        
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT timestamp FROM lazy_logs WHERE user_id=? ORDER BY id DESC LIMIT 20", (self.current_user_id,))
        logs = cur.fetchall(); conn.close()
        log_times = ", ".join([l[0] for l in logs]) if logs else "no data"

        plan_area = scrolledtext.ScrolledText(self.main_container, bg="white", font=("Georgia", 11), bd=0, height=12)
        plan_area.pack(fill=tk.X, pady=10)
        
        tk.Button(self.main_container, text="← BACK TO MENU", bg=self.accent_color, fg="white", font=("Arial", 10, "bold"), bd=0, padx=20, pady=10, command=self.show_dashboard).pack(pady=10)

        def generate():
            if log_times == "no data":
                self.root.after(0, lambda: self.display_response(plan_area, "Click 'I feel lazy' first so I can see your patterns!"))
                return
            
            self.root.after(0, lambda: self.display_response(plan_area, "Analyzing patterns and building your day..."))
            
            # Формируем запрос: передаем логи лени и просим составить расписание
            current_t = datetime.now().strftime("%H:%M")
            prompt = f"It is currently {current_t}. User's lazy spikes recorded at: {log_times}. Generate a full military-style daily routine to fix this."
            
            # Вызываем ИИ с флагом is_plan=True
            res = get_ai_response(prompt, is_plan=True)
            
            self.root.after(0, lambda: self.display_response(plan_area, res))

        threading.Thread(target=generate, daemon=True).start()

    def display_response(self, area, text):
        area.config(state=tk.NORMAL); area.delete("1.0", tk.END); area.insert(tk.END, text); area.config(state=tk.DISABLED)

if __name__ == "__main__":
    root = tk.Tk(); app = LazyApp(root); root.mainloop()