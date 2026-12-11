import os
from pathlib import Path
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from core import find_games, install_loader, install_mod

root = tk.Tk()
root.title("ASS Host Panel — установка")
root.geometry("680x310")
path = tk.StringVar()
status = tk.StringVar(value="Закройте игру перед установкой. Версия 162: совместимость пока не проверена.")
roots = [Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Steam"]
try:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
        roots.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
except (ImportError, OSError):
    pass
found = find_games(roots)
if len(found) == 1:
    path.set(str(found[0]))
tk.Label(root, text="Airport Security Sucks! • панель хоста", font=("Segoe UI", 16)).pack(pady=12)
tk.Entry(root, textvariable=path, width=85).pack(padx=16)
tk.Button(root, text="Выбрать папку игры…", command=lambda: path.set(filedialog.askdirectory() or path.get())).pack(pady=6)


def run(action):
    game = Path(path.get())
    if not messagebox.askyesno("Подтверждение", f"Игра закрыта? Установить файлы в:\n{game}\n\nСуществующие файлы не перезаписываются."):
        return
    for button in buttons:
        button.config(state="disabled")
    status.set("Скачивание и установка…")

    def worker():
        try:
            action(game)
            text = "Готово. После установки BepInEx запустите и закройте игру, затем установите мод."
        except Exception as exc:
            text = str(exc)
        def finish():
            status.set(text)
            for button in buttons:
                button.config(state="normal")
        root.after(0, finish)
    threading.Thread(target=worker, daemon=True).start()


buttons = [tk.Button(root, text="1. Скачать и установить BepInEx 6", command=lambda: run(install_loader)),
           tk.Button(root, text="2. Скачать и установить панель хоста", command=lambda: run(install_mod))]
for button in buttons:
    button.pack(pady=4)
tk.Label(root, textvariable=status, wraplength=640).pack(pady=10)
root.mainloop()
