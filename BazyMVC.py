import tkinter as tk
from tkinter import messagebox
import sqlite3
import threading
import queue
import time

class MaintenanceModel:
    def __init__(self):
        self.db_name = "maszyna.db"
        self._create_table()

    def _create_table(self):
        with sqlite3.connect(self.db_name) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY,
                    numer_maszyny TEXT,
                    opis TEXT,
                    czas_naprawy_estymowany INTEGER
                )
            """)

    def save_to_db_worker(self, machine_number, description, estimated_time, result_queue):
        try:
            time.sleep(3)
            with sqlite3.connect(self.db_name) as conn:
                conn.execute("INSERT INTO incidents (numer_maszyny, opis, czas_naprawy_estymowany) VALUES (?, ?, ?)", 
                             (machine_number, description, estimated_time))
                conn.commit()
            result_queue.put(("SUCCESS", f"Zapisano usterkę dla maszyny {machine_number}"))
        except Exception as e:
            result_queue.put(("ERROR", str(e)))

class App(tk.Tk):
    def __init__(self, model):
        super().__init__()
        self.model = model
        self.title("Monitorowanie Awarii Maszyn")
        self.geometry("400x300")
        self.result_queue = queue.Queue()
        self.setup_ui()

    def setup_ui(self):
        tk.Label(self, text="Numer Maszyny:").pack(pady=5)
        self.machine_var = tk.StringVar(value="M1")
        machine_options = ["M1", "M2", "M3"]
        self.machine_menu = tk.OptionMenu(self, self.machine_var, *machine_options)
        self.machine_menu.pack(pady=5)

        tk.Label(self, text="Opis Usterki:").pack(pady=5)
        self.entry_description = tk.Text(self, height=5, width=30)
        self.entry_description.pack(pady=5)

        tk.Label(self, text="Estymowany Czas Naprawy (w sekundach):").pack(pady=5)
        self.entry_time = tk.Entry(self)
        self.entry_time.pack(pady=5)

        self.btn_save = tk.Button(self, text="Zapisz", command=self.handle_save)
        self.btn_save.pack(pady=10)

        self.status_label = tk.Label(self, text="Status: Gotowy", fg="blue")
        self.status_label.pack(pady=5)

    def handle_save(self):
        machine_number = self.machine_var.get()
        description = self.entry_description.get("1.0", tk.END).strip()
        estimated_time = self.entry_time.get().strip()
        
        if not description or not estimated_time.isdigit():
            messagebox.showwarning("Błąd", "Wpisz opis usterki i estymowany czas naprawy!")
            return

        estimated_time = int(estimated_time)

        self.btn_save.config(state="disabled")
        self.status_label.config(text="TRWA PRZESYŁANIE DANYCH...", fg="red")

        thread = threading.Thread(target=self.model.save_to_db_worker, args=(machine_number, description, estimated_time, self.result_queue))
        thread.start()
        self.check_queue()

    def check_queue(self):
        """Sprawdza czy wątek tła wrzucił coś do kolejki"""
        try:
            msg_type, message = self.result_queue.get_nowait()
            self.status_label.config(text=message, fg="blue")
            self.btn_save.config(state="normal")
            self.entry_description.delete("1.0", tk.END)
            self.entry_time.delete(0, tk.END)
        except queue.Empty:
            self.after(100, self.check_queue)

if __name__ == "__main__":
    model = MaintenanceModel()
    app = App(model)
    app.mainloop()
