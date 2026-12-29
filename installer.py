"""Interactive Steam mod manager. Run directly, or freeze with build_installer.py."""
import argparse
import ctypes
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

import patch

VERSION = "1.0.0"
TITLE = "Kingdom Rush Ultrawide"
HOME = Path(sys.executable).parent if getattr(sys, "frozen", False) else patch.ROOT
GAMES = {"classic": "王国保卫战", "frontiers": "前线", "origins": "起源",
         "vengeance": "复仇", "alliance": "联盟"}
MODES = {"original": ("原版", "Original"), "ultrawide": ("仅宽屏", "Ultrawide"),
         "controller": ("仅手柄", "Controller"), "both": ("宽屏 + 手柄", "Both"),
         "unknown": ("版本不支持", "Unsupported"), "missing": ("未找到", "Not found"),
         "duplicate": ("请选择游戏库", "Several copies"), "error": ("无法读取", "Read error"),
         "scan": ("正在检测", "Checking")}
BG, PANEL, HEAD, LINE = "#101a29", "#19273a", "#22344a", "#31455e"
FG, DIM, GOLD, GREEN, WARN = "#f2f6fd", "#acbfd5", "#ffd080", "#64e0c2", "#ffab8c"


def profile(wide, pad):
    return patch.MODES[int(bool(wide)) + 2 * int(bool(pad))]


def flags(mode):
    return mode in ("ultrawide", "both"), mode in ("controller", "both")


def detect(common, progress):
    roots = [common] if common else patch.steam_roots()
    rows = {}
    for key in GAMES:
        progress("scan", key)
        spec = patch.BUILDS[key]
        name = spec["name"]
        paths = [root / name / (name + ".exe") for root in roots]
        try:
            found = [path for path in paths if path.is_file()]
            if len(found) != 1:
                rows[key] = ("duplicate" if found else "missing", None)
            else:
                path = found[0]
                rows[key] = ("unknown" if path.is_symlink() else patch.identify(path, spec), path)
        except OSError:
            rows[key] = ("error", None)
    return roots, rows


def changes(rows, choices):
    return {key: (path, choices[key]) for key, (mode, path) in rows.items()
            if mode in patch.MODES and mode != choices[key]}


def common_folder(folder):
    for candidate in (folder / "steamapps/common", folder / "common", folder):
        if candidate.is_dir() and (candidate.name.lower() == "common" or
                any((candidate / game["name"]).is_dir() for game in patch.BUILDS.values())):
            return candidate.resolve()
    if folder.name in {game["name"] for game in patch.BUILDS.values()}:
        return folder.parent.resolve()
    return folder.resolve()


class Installer:
    def __init__(self, root, common=None):
        self.root = root
        self.common = common
        self.originals = HOME / "Originals"
        self.zh = sys.platform != "win32" or ctypes.windll.kernel32.GetUserDefaultUILanguage() & 1023 == 4
        self.rows = {k: ("scan", None) for k in GAMES}
        self.roots = []
        self.picks = {k: [False, False] for k in GAMES}
        self.jobs = queue.Queue()
        self.busy = False
        self.notice = ""
        self.scale = min(root.winfo_fpixels("1i") / 96, (root.winfo_screenheight() - 85) / 635,
                         (root.winfo_screenwidth() - 30) / 850)
        root.title(TITLE + "  ·  v" + VERSION)
        root.configure(bg=BG)
        root.resizable(False, False)
        if (patch.ROOT / "tower.ico").exists():
            root.iconbitmap(str(patch.ROOT / "tower.ico"))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.layout()
        root.update_idletasks()
        x = (root.winfo_screenwidth() - root.winfo_width()) // 2
        y = (root.winfo_screenheight() - root.winfo_height()) // 2
        root.geometry(f"+{max(0,x)}+{max(0,y)}")
        self.scan()
        root.after(80, self.poll)

    def t(self, zh, en):
        return zh if self.zh else en

    def px(self, n):
        return round(n * self.scale)

    def font(self, size, bold=False):
        return (self.t("Microsoft YaHei UI", "Segoe UI"), -self.px(size),
                "bold" if bold else "normal")

    def place(self, widget, x, y, w, h):
        widget.place(x=self.px(x), y=self.px(y), width=self.px(w), height=self.px(h))
        return widget

    def label(self, text, x, y, w, h, size=14, color=FG, bg=BG, bold=False, anchor="w"):
        return self.place(tk.Label(self.root, text=text, fg=color, bg=bg, anchor=anchor,
                                   font=self.font(size, bold), bd=0, padx=0), x, y, w, h)

    def button(self, text, fn, x, y, w, h=34, primary=False):
        btn = tk.Button(self.root, text=text, command=fn, font=self.font(14, True),
                        bg=GOLD if primary else HEAD, fg=BG if primary else FG,
                        activebackground="#ffe0a4" if primary else LINE, activeforeground=BG if primary else FG,
                        disabledforeground="#806c4c" if primary else "#7187a3",
                        cursor="hand2", relief="flat", bd=0, highlightthickness=0)
        self.actions.append(btn)
        return self.place(btn, x, y, w, h)

    def checkbox(self, key, i, x, y, bg):
        c = tk.Canvas(self.root, bg=bg, highlightthickness=0, takefocus=True)
        self.place(c, x - 29, y - 19, 58, 38)
        for event in ("<Button-1>", "<space>", "<Return>"):
            c.bind(event, lambda e: self.toggle(key, i))
        for event in ("<FocusIn>", "<FocusOut>"):
            c.bind(event, lambda e: self.paint())
        self.boxes[key, i] = c

    def layout(self):
        for child in self.root.winfo_children():
            child.destroy()
        self.root.geometry(f"{self.px(850)}x{self.px(616)}")
        self.actions, self.boxes, self.states, self.paths = [], {}, {}, {}
        t = self.t
        # A small crenellated tower with a pennant.
        logo = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        self.place(logo, 28, 19, 52, 55)
        for x, y, w, h, color in ((24, 2, 2, 16, GREEN), (24, 2, 17, 7, GREEN),
                (5, 15, 9, 8, GOLD), (20, 15, 10, 8, GOLD), (36, 15, 9, 8, GOLD),
                (5, 22, 40, 7, GOLD), (9, 27, 32, 19, GOLD), (5, 45, 40, 5, GOLD),
                (20, 37, 10, 14, BG)):
            logo.create_rectangle(*map(self.px, (x, y, x+w, y+h)), fill=color, outline="")
        self.label(TITLE, 93, 15, 540, 35, 25, bold=True)
        self.label(t("Steam 游戏适配工具", "Steam mod installer") + "    /    v" + VERSION,
                   94, 50, 440, 24, 13, DIM)
        self.button(t("更多设置", "Settings"), self.settings, 607, 25, 102)
        self.button(t("English", "简体中文"), self.language, 718, 25, 104)
        self.library = self.label("", 29, 89, 510, 34, 14, GREEN)
        self.button(t("选择游戏库…", "Browse…"), self.browse, 550, 89, 132)
        self.button(t("自动检测", "Auto-detect"), self.auto, 692, 89, 130)
        self.label("", 28, 139, 794, 46, bg=HEAD)
        self.label(t("游戏及安装位置", "Game and location"), 46, 139, 319, 46, 14, DIM, HEAD, True)
        self.label(t("当前状态", "Installed"), 390, 139, 140, 46, 14, DIM, HEAD, True)
        for i, name in enumerate((t("宽屏", "Ultrawide"), t("手柄", "Controller"))):
            x = 563 + 131*i
            self.checkbox(None, i, x, 162, HEAD)
            self.label(name, x+19, 139, 92, 46, 14, FG, HEAD, True).bind(
                "<Button-1>", lambda e, col=i: self.toggle(None, col))
        for j, key in enumerate(GAMES):
            y = 185 + j * 59
            self.label("", 28, y, 794, 58, bg=PANEL)
            self.label(f"0{j+1}", 45, y, 30, 58, 13, GOLD, PANEL, True)
            name = patch.BUILDS[key]["name"]
            self.label(t(GAMES[key], name), 82, y+5, 296, 25, 16, FG, PANEL, True)
            self.paths[key] = self.label("", 82, y+29, 293, 23, 12, DIM, PANEL)
            self.states[key] = self.label("", 390, y, 142, 58, 14, DIM, PANEL)
            for i in range(2):
                self.checkbox(key, i, 591+i*131, y+29, PANEL)
        self.status = self.label("", 29, 486, 793, 31, 14, GREEN, bold=True)
        self.bar = self.label("", 28, 522, 794, 3, bg=LINE)
        self.fill = self.label("", 28, 522, 0, 3, bg=GREEN)
        self.label(t("取消某款的两项勾选即可还原。", "Clear both boxes to restore a game."),
                   29, 539, 416, 26, 14, FG)
        self.label(t("自动备份原版程序，不改动存档。", "Original EXEs are backed up. Saves stay untouched."),
                   29, 563, 414, 24, 13, DIM)
        self.restore = self.button(t("全部还原", "Restore all"), self.clear, 467, 542, 132, 46)
        self.apply_btn = self.button("", self.apply, 611, 542, 211, 46, True)
        self.refresh()

    def eligible(self):
        return [k for k, (mode, _) in self.rows.items() if mode in patch.MODES]

    def plan(self):
        return changes(self.rows, {k: profile(*v) for k, v in self.picks.items()})

    def paint(self):
        valid = self.eligible()
        for (key, i), c in self.boxes.items():
            enabled = bool(valid) and (key is None or key in valid) and not self.busy
            values = [self.picks[k][i] for k in valid] if key is None else [self.picks[key][i]]
            color = GREEN if enabled and any(values) else ("#819ab6" if enabled else LINE)
            c.delete("all")
            c.configure(cursor="hand2" if enabled else "arrow", takefocus=enabled)
            c.create_rectangle(*map(self.px, (19, 9, 39, 29)), outline=color,
                               width=self.px(2), fill=color if any(values) else BG)
            if any(values):
                line = (23, 19, 27, 23, 35, 15) if all(values) else (23, 19, 35, 19)
                c.create_line(*map(self.px, line), width=self.px(3), fill=BG)
            if c.focus_get() == c:
                c.create_rectangle(*map(self.px, (15, 5, 43, 33)), outline=GOLD)

    def refresh(self):
        t = self.t
        count = len(self.plan())
        valid = len(self.eligible())
        for btn in self.actions:
            btn.config(state="disabled" if self.busy else "normal")
        self.apply_btn.config(text=t(f"应用更改  ({count})", f"Apply changes  ({count})"),
                              state="normal" if count and not self.busy else "disabled")
        self.restore.config(state="normal" if not self.busy and valid else "disabled")
        self.library.config(text=t("手动选择", "Manual") + "   " + self.shorten(str(self.common), 43)
                            if self.common else t(f"自动检测    ·    {len(self.roots)} 个 Steam 库    /    {valid} 款可用",
                                                  f"Automatic    ·    Steam libraries  {len(self.roots)}    /    {valid} supported"))
        for k, (mode, path) in self.rows.items():
            text = t(*MODES[mode])
            color = GREEN if mode in patch.MODES[1:] else DIM
            if mode in ("error", "unknown", "duplicate"):
                color = WARN
            if k in self.plan():
                text = t("将改为 ", "→ ") + t(*MODES[self.plan()[k][1]])
                color = GOLD
            self.states[k].config(text=text, fg=color)
            line = str(path.parent) if path else ("Steam  ·  " + patch.BUILDS[k]["steam_app"])
            self.paths[k].config(text=self.shorten(line, 37))
            if path:
                self.paths[k].config(cursor="hand2")
                self.paths[k].bind("<Button-1>", lambda e, p=path, m=mode:
                    messagebox.showinfo(TITLE, str(p) + "\n\n" + t(*MODES[m]), parent=self.root))
            else:
                self.paths[k].unbind("<Button-1>")
                self.paths[k].config(cursor="")
        if not self.busy:
            self.status.config(text=self.notice or (
                t("请检查 Steam 游戏库和游戏版本。", "Check the Steam library and game versions.") if not valid
                else t("选择要保留的功能。表头复选框可整列切换。", "Choose features to keep. Use the header boxes to toggle a column.")))
        self.paint()

    @staticmethod
    def shorten(path, length):
        return path if len(path) <= length else path[:7] + "…" + path[8-length:]

    def toggle(self, key, i):
        valid = self.eligible()
        if self.busy or not valid or key is not None and key not in valid:
            return
        keys = valid if key is None else [key]
        new = not all(self.picks[k][i] for k in keys)
        for k in keys:
            self.picks[k][i] = new
        self.notice = ""
        self.refresh()

    def clear(self):
        for k in self.eligible():
            self.picks[k] = [False, False]
        self.notice = self.t("请核对还原范围，点击「应用更改」后才会写入。", "Review the selection, then click Apply changes to restore.")
        self.refresh()

    def language(self):
        self.zh = not self.zh
        self.notice = ""
        self.layout()

    def browse(self):
        folder = filedialog.askdirectory(title=self.t("选择 Steam 库或 steamapps/common",
                                                       "Select a Steam library or steamapps/common"), parent=self.root)
        if folder:
            self.common = common_folder(Path(folder))
            self.scan()

    def auto(self):
        self.common = None
        self.scan()

    def settings(self):
        win = tk.Toplevel(self.root, bg=BG)
        t = self.t
        win.title(t("更多设置", "Settings"))
        win.transient(self.root)
        win.resizable(False, False)
        win.grab_set()

        def button(text, fn):
            tk.Button(win, text=text, font=self.font(14), command=fn, fg=FG, bg=HEAD,
                      relief="flat", pady=self.px(7)).pack(fill="x", padx=self.px(18), pady=self.px(6))

        def choose():
            folder = filedialog.askdirectory(parent=win, title=t("选择包含 游戏名.exe.bak 的目录",
                                                                 "Folder containing Game Name.exe.bak"))
            if folder:
                self.originals = Path(folder)
                current.config(text=str(self.originals))

        def size():
            value = simpledialog.askstring(TITLE, t("例 1536x648，输入 reset 重置。适用于前三代与联盟。",
                "Example 1536x648 or reset. Applies to games 1–3 and Alliance."), parent=win)
            if value:
                try:
                    patch.window_size(value.strip())
                except (ValueError, OSError) as exc:
                    messagebox.showerror(TITLE, str(exc), parent=win)
                else:
                    messagebox.showinfo(TITLE, t("已保存。重启游戏后在窗口模式中选择。",
                                                "Saved. Restart the game and use windowed mode."), parent=win)

        def notices():
            view = tk.Toplevel(win)
            view.title("Third-party notices")
            body = tk.Text(view, wrap="word", width=80, height=28)
            body.pack(fill="both", expand=True)
            body.insert("1.0", (patch.ROOT / "notices.txt").read_text("utf-8"))
            body.config(state="disabled")
            view.grab_set()
            view.protocol("WM_DELETE_WINDOW", lambda: (view.destroy(), win.grab_set()))

        button(t("自定义窗口分辨率…", "Custom window resolution…"), size)
        button(t("指定旧版原始备份目录…", "Locate legacy backups…"), choose)
        current = tk.Label(win, text=str(self.originals), fg=DIM, bg=BG, font=self.font(12),
                           wraplength=self.px(380))
        current.pack(padx=self.px(20), pady=self.px(8))
        if (patch.ROOT / "notices.txt").exists():
            button(t("第三方许可", "Third-party notices"), notices)
        button(t("返回", "Close"), win.destroy)

    def scan(self):
        self.notice = ""
        self.rows = {k: ("scan", None) for k in GAMES}
        self.picks = {k: [False, False] for k in GAMES}
        self.run({})

    def apply(self):
        plan = self.plan()
        if not plan or self.busy:
            return
        t = self.t
        lines = [t("请先关闭游戏。以下游戏程序将备份并替换。", "Close the games. Confirm the following EXE changes."), ""]
        for key, (exe, target) in plan.items():
            source = self.rows[key][0]
            lines.append(f"{exe.stem}    {t(*MODES[source])} → {t(*MODES[target])}")
            if source != "original" and not patch.backup_for(exe).exists() and not (
                    self.originals / (exe.name + ".bak")).is_file():
                messagebox.showerror(TITLE, exe.stem + "\n" + t(
                    "缺少原版备份。请在更多设置中选择旧版备份目录，或在 Steam 中验证游戏文件后重新检测。",
                    "Original missing. Select legacy backups in Settings or verify game files in Steam and rescan."), parent=self.root)
                return
        if messagebox.askokcancel(TITLE, "\n".join(lines), default="cancel", parent=self.root):
            self.run(plan)

    def run(self, plan):
        self.busy = True
        self.status.config(text=self.t("正在校验文件…", "Checking files…"))
        self.refresh()
        self.total = 2 * len(plan) + len(GAMES)
        self.step = 0

        def progress(stage, key):
            self.jobs.put(("progress", stage, key))

        def worker():
            error = None
            try:
                if plan:
                    patch.install_profiles(plan, self.originals, progress)
            except Exception as exc:
                error = str(exc)
            try:
                result = detect(self.common, progress)
            except Exception as exc:
                result = ([], {k: ("error", None) for k in GAMES})
                error = error or str(exc)
            self.jobs.put(("done", result, error))

        threading.Thread(target=worker, daemon=False).start()

    def poll(self):
        t = self.t
        while not self.jobs.empty():
            event, data, extra = self.jobs.get()
            if event == "progress":
                self.step += 1
                self.fill.place_configure(width=self.px(794 * (self.step - 0.5) / self.total))
                stage = {"scan": t("检测版本", "Checking"), "prepare": t("生成并校验", "Preparing"),
                         "apply": t("备份并应用", "Applying")}[data]
                self.status.config(text=f"{self.step} / {self.total}     {stage}    ·    {patch.BUILDS[extra]['name']}")
                continue
            self.roots, self.rows = data
            self.picks = {k: list(flags(m)) for k, (m, _) in self.rows.items()}
            self.busy = False
            self.fill.place_configure(width=0)
            if extra:
                self.notice = t("操作中止，已重新检测。请核对每款游戏的状态。", "Stopped. Review each game's current status.")
                messagebox.showerror(TITLE, self.notice + "\n\n" + extra + "\n\n" + t(
                    "请关闭游戏，检查版本、原版备份、磁盘空间和文件夹写入权限。",
                    "Check game versions, backups, free space and folder permissions."), parent=self.root)
            elif self.total > len(GAMES):
                self.notice = t("已完成并通过 SHA-256 校验。可从 Steam 启动游戏。", "Changes verified with SHA-256. Launch from Steam.")
            self.refresh()
        self.root.after(80, self.poll)

    def close(self):
        if not self.busy or self.total == len(GAMES):
            self.root.destroy()
        else:
            messagebox.showinfo(TITLE, self.t("正在更新游戏文件，请等待完成。", "Please wait for installation to finish."), parent=self.root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--common", type=Path, help="Limit detection to a Steam common folder")
    args = parser.parse_args()
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDPIAware()
    app = tk.Tk()
    Installer(app, args.common.resolve() if args.common else None)
    app.mainloop()
