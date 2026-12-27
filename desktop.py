"""Bilingual desktop launcher."""
import tkinter as tk
from tkinter import ttk, filedialog
from queue import Queue, Empty
from threading import Thread
from drafts import batch


def launch():
    root = tk.Tk()
    root.title("Jianying Batch Drafts")
    panel = ttk.Frame(root, padding=24)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(0, weight=1)
    ttk.Label(panel, text="批量生成剪映草稿", font=("Segoe UI", 18, "bold")).grid(sticky="w")
    ttk.Label(panel, text="每对同名视频和 SRT 生成一个新工程   /   One draft per pair").grid(sticky="w", pady=10)
    source, output = tk.StringVar(), tk.StringVar()
    size, y = tk.StringVar(value="8"), tk.StringVar(value="-0.7")
    controls = []
    events = Queue()

    def choose(var):
        folder = filedialog.askdirectory(mustexist=True)
        if folder:
            var.set(folder)

    for i, (label, var) in enumerate([("素材目录  Input", source), ("输出目录  Output", output)]):
        field = ttk.Entry(panel, textvariable=var, width=50)
        field.grid(row=i+2, column=0, sticky="ew", pady=5)
        btn = ttk.Button(panel, text=label, command=lambda v=var: choose(v))
        btn.grid(row=i+2, column=1, padx=6)
        controls.extend([field, btn])
    options = ttk.Frame(panel)
    options.grid(row=4, columnspan=2, sticky="w", pady=10)
    for label, var in [("字号 Size (1–40)", size), ("位置 Y (-1…1)", y)]:
        ttk.Label(options, text=label).pack(side="left")
        entry = ttk.Entry(options, width=8, textvariable=var)
        entry.pack(side="left", padx=10)
        controls.append(entry)
    log = tk.Text(panel, width=65, height=10, wrap="word", state="disabled")
    log.grid(row=6, columnspan=2, pady=14, sticky="nsew")
    panel.rowconfigure(6, weight=1)

    def display(text):
        log.configure(state="normal")
        log.delete("1.0", "end")
        log.insert("end", text)
        log.configure(state="disabled")

    def poll():
        try:
            display(events.get_nowait())
        except Empty:
            root.after(150, poll)
            return
        for widget in controls:
            widget.configure(state="normal")

    def run(check):
        args = [v.get().strip() for v in (source, output, size, y)]
        if not all(args):
            display("请填写全部字段 / Fill all fields")
            return

        def work():
            try:
                results = batch(args[0], args[1], float(args[2]), float(args[3]), check)
                title = "预检通过 / Ready" if check else "已生成 / Created"
                events.put("\n".join([title, *results]))
            except Exception as exc:
                events.put(f"未完成 / Error\n{exc}")

        for widget in controls:
            widget.configure(state="disabled")
        display("正在处理 / Working…")
        Thread(target=work).start()
        poll()

    for i, (title, check) in enumerate([("仅检查 / Check", True), ("生成 / Build", False)]):
        button = ttk.Button(panel, text=title, command=lambda c=check: run(c))
        button.grid(row=5, column=i, sticky="ew", padx=3)
        controls.append(button)
    display("请先退出剪映。建议先输出到空目录。\nClose Jianying first. Start with an empty output folder.")
    root.protocol("WM_DELETE_WINDOW", lambda: root.destroy() if "disabled" not in button.state()
                  else root.bell())
    root.mainloop()


if __name__ == "__main__":
    launch()
