import sys
import tkinter as tk
from tkinter import ttk


BG = "#1f2631"
PANEL = "#242c38"
PANEL_2 = "#1c232e"
BORDER = "#374151"
TEXT = "#e5e7eb"
MUTED = "#9ca3af"
GREEN = "#35c48a"
YELLOW = "#f4d03f"
RED = "#ef6461"


def parse_number(value: str) -> float:
    cleaned = value.strip().replace(",", "").replace("%", "")
    if not cleaned:
        raise ValueError("请输入数字")
    return float(cleaned)


def fmt(value: float, suffix: str = "") -> str:
    if abs(value) >= 1000:
        text = f"{value:,.4f}".rstrip("0").rstrip(".")
    else:
        text = f"{value:.6f}".rstrip("0").rstrip(".")
    return f"{text}{suffix}"


class ProfitCalculator(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("收益计算器")
        self.geometry("760x620")
        self.minsize(720, 590)
        self.configure(bg=BG)
        self.side = tk.StringVar(value="long")
        self.leverage = tk.IntVar(value=5)
        self.price_var = tk.StringVar()
        self.open_var = tk.StringVar()
        self.roi_var = tk.StringVar()
        self.position_var = tk.StringVar()
        self.status_var = tk.StringVar(value="输入标的价格后，选择一种计算方式。")
        self.result_vars = {
            "margin": tk.StringVar(value="-- USDT"),
            "open": tk.StringVar(value="-- USDT"),
            "roi": tk.StringVar(value="-- %"),
            "pnl": tk.StringVar(value="-- USDT"),
            "diff": tk.StringVar(value="-- USDT"),
            "side": tk.StringVar(value="做多 / 5x"),
        }
        self._build_styles()
        self._build_ui()
        self._bind_shortcuts()

    def _build_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Microsoft YaHei UI", 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Microsoft YaHei UI", 9))
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=("Microsoft YaHei UI", 10))
        style.configure("ResultTitle.TLabel", background=PANEL, foreground=TEXT, font=("Microsoft YaHei UI", 12, "bold"))
        style.configure("ResultValue.TLabel", background=PANEL, foreground=TEXT, font=("Microsoft YaHei UI", 10, "bold"))
        style.configure("Accent.TButton", font=("Microsoft YaHei UI", 10, "bold"), padding=8)
        style.map("Accent.TButton", background=[("active", "#45d199")], foreground=[("active", "#111827")])

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=20)
        root.pack(fill="both", expand=True)

        title_row = ttk.Frame(root)
        title_row.pack(fill="x")
        ttk.Label(title_row, text="盈亏", font=("Microsoft YaHei UI", 12, "bold"), foreground=TEXT).pack(side="left")
        ttk.Label(title_row, text="  开仓反推  收益率计算", font=("Microsoft YaHei UI", 10), foreground=MUTED).pack(side="left", padx=(16, 0))

        underline = tk.Frame(root, bg=YELLOW, height=3, width=26)
        underline.pack(anchor="w", pady=(6, 16))

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 24))
        right = ttk.Frame(body, style="Panel.TFrame", padding=18)
        right.pack(side="left", fill="both", expand=True)

        self._build_side_buttons(left)
        self._build_leverage(left)
        self._build_inputs(left)
        self._build_actions(left)
        self._build_results(right)

        note = ttk.Label(
            root,
            text="仓位金额决定盈亏；杠杆只影响起始保证金和回报率，不改变固定仓位的盈亏。",
            style="Muted.TLabel",
        )
        note.pack(fill="x", pady=(14, 0))

    def _build_side_buttons(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(0, 10))
        self.long_btn = tk.Button(frame, text="做多", command=lambda: self._set_side("long"), bd=0, height=1)
        self.short_btn = tk.Button(frame, text="做空", command=lambda: self._set_side("short"), bd=0, height=1)
        self.long_btn.pack(side="left", fill="x", expand=True)
        self.short_btn.pack(side="left", fill="x", expand=True)
        self._refresh_side_buttons()

    def _build_leverage(self, parent: ttk.Frame) -> None:
        box = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        box.pack(fill="x", pady=(0, 12))
        tk.Button(box, text="−", command=lambda: self._nudge_leverage(-1), bg=PANEL, fg=MUTED, bd=0, font=("Segoe UI", 18)).pack(side="left", padx=12)
        self.lev_label = tk.Label(box, text="5x", bg=PANEL, fg=TEXT, font=("Microsoft YaHei UI", 11, "bold"))
        self.lev_label.pack(side="left", fill="x", expand=True)
        tk.Button(box, text="+", command=lambda: self._nudge_leverage(1), bg=PANEL, fg=MUTED, bd=0, font=("Segoe UI", 16)).pack(side="right", padx=12)

        scale = tk.Scale(
            parent,
            from_=1,
            to=100,
            orient="horizontal",
            variable=self.leverage,
            command=lambda _v: self._refresh_leverage(),
            bg=BG,
            fg=MUTED,
            troughcolor=BORDER,
            highlightthickness=0,
            activebackground=GREEN,
            showvalue=False,
        )
        scale.pack(fill="x", pady=(0, 2))
        ticks = ttk.Frame(parent)
        ticks.pack(fill="x", pady=(0, 8))
        for text in ["1x", "20x", "40x", "60x", "80x", "100x"]:
            ttk.Label(ticks, text=text, style="Muted.TLabel").pack(side="left", expand=True)

    def _input_row(self, parent: ttk.Frame, label: str, suffix: str, variable: tk.StringVar) -> None:
        outer = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        outer.pack(fill="x", pady=5)
        entry = tk.Entry(
            outer,
            textvariable=variable,
            bg=PANEL,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=("Microsoft YaHei UI", 11),
        )
        entry.insert(0, "")
        entry.pack(side="left", fill="x", expand=True, padx=(12, 8), ipady=12)
        entry.configure(validate="none")
        placeholder = tk.Label(outer, text=label, bg=PANEL, fg=MUTED, font=("Microsoft YaHei UI", 10))
        placeholder.place(x=12, rely=0.5, anchor="w")
        placeholder.bind("<Button-1>", lambda _event: entry.focus_set())

        def update_placeholder(*_args: object) -> None:
            placeholder.place_forget() if variable.get().strip() else placeholder.place(x=12, rely=0.5, anchor="w")

        variable.trace_add("write", update_placeholder)
        tk.Label(outer, text=suffix, bg=PANEL, fg=TEXT, font=("Microsoft YaHei UI", 10, "bold")).pack(side="right", padx=(8, 12))

    def _build_inputs(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="输入当前价、开仓价/收益率和仓位金额，按固定仓位计算盈亏。", style="Muted.TLabel").pack(anchor="w", pady=(0, 6))
        self._input_row(parent, "标的价格 / 当前价格", "USDT", self.price_var)
        self._input_row(parent, "开仓价格", "USDT", self.open_var)
        self._input_row(parent, "收益率", "%", self.roi_var)
        self._input_row(parent, "仓位金额", "USDT", self.position_var)

    def _build_actions(self, parent: ttk.Frame) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(8, 0))
        tk.Button(row, text="算开仓价", command=self.calculate_open, bg=YELLOW, fg="#111827", bd=0, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 6))
        tk.Button(row, text="算收益率", command=self.calculate_roi, bg=GREEN, fg="#111827", bd=0, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left", fill="x", expand=True, ipady=9, padx=(6, 0))
        tk.Button(parent, text="清空", command=self.clear, bg=PANEL_2, fg=MUTED, bd=0, font=("Microsoft YaHei UI", 10)).pack(fill="x", ipady=8, pady=(10, 0))
        ttk.Label(parent, textvariable=self.status_var, style="Muted.TLabel", wraplength=340).pack(anchor="w", pady=(10, 0))

    def _build_results(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="结果", style="ResultTitle.TLabel").pack(anchor="w", pady=(0, 16))
        for label, key in [("起始保证金", "margin"), ("开仓价格", "open"), ("盈亏", "pnl"), ("回报率", "roi"), ("价格差", "diff"), ("方向 / 杠杆", "side")]:
            row = ttk.Frame(parent, style="Panel.TFrame")
            row.pack(fill="x", pady=6)
            ttk.Label(row, text=label, background=PANEL, foreground=MUTED, font=("Microsoft YaHei UI", 10)).pack(side="left")
            ttk.Label(row, textvariable=self.result_vars[key], style="ResultValue.TLabel").pack(side="right")

    def _bind_shortcuts(self) -> None:
        self.bind("<Return>", lambda _event: self.calculate_roi() if self.open_var.get().strip() else self.calculate_open())
        self.bind("<Escape>", lambda _event: self.clear())

    def _set_side(self, side: str) -> None:
        self.side.set(side)
        self._refresh_side_buttons()
        self._refresh_side_result()

    def _refresh_side_buttons(self) -> None:
        active_long = self.side.get() == "long"
        self.long_btn.configure(bg=GREEN if active_long else PANEL_2, fg="#111827" if active_long else MUTED)
        self.short_btn.configure(bg=RED if not active_long else PANEL_2, fg="#111827" if not active_long else MUTED)

    def _nudge_leverage(self, delta: int) -> None:
        self.leverage.set(max(1, min(100, self.leverage.get() + delta)))
        self._refresh_leverage()

    def _refresh_leverage(self) -> None:
        self.lev_label.configure(text=f"{self.leverage.get()}x")
        self._refresh_side_result()

    def _refresh_side_result(self) -> None:
        side_text = "做多" if self.side.get() == "long" else "做空"
        self.result_vars["side"].set(f"{side_text} / {self.leverage.get()}x")

    def calculate_open(self) -> None:
        try:
            current = parse_number(self.price_var.get())
            roi_percent = parse_number(self.roi_var.get())
            lev = self.leverage.get()
            if current <= 0:
                raise ValueError("标的价格必须大于 0")
            roi = roi_percent / 100
            if self.side.get() == "long":
                denom = 1 + roi / lev
                if denom <= 0:
                    raise ValueError("做多亏损超过当前杠杆可承受范围")
                open_price = current / denom
            else:
                denom = 1 - roi / lev
                if denom <= 0:
                    raise ValueError("做空收益率不能超过该杠杆的理论上限")
                open_price = current / denom
            self.open_var.set(fmt(open_price))
            self._set_results(open_price, current, roi_percent)
            self.status_var.set("已由当前价格 + 收益率反推出开仓价格。")
        except Exception as exc:
            self._error(str(exc))

    def calculate_roi(self) -> None:
        try:
            current = parse_number(self.price_var.get())
            open_price = parse_number(self.open_var.get())
            lev = self.leverage.get()
            if current <= 0 or open_price <= 0:
                raise ValueError("标的价格和开仓价格必须大于 0")
            if self.side.get() == "long":
                roi_percent = (current / open_price - 1) * lev * 100
            else:
                roi_percent = (1 - current / open_price) * lev * 100
            self.roi_var.set(fmt(roi_percent))
            self._set_results(open_price, current, roi_percent)
            self.status_var.set("已由当前价格 + 开仓价格计算收益率。")
        except Exception as exc:
            self._error(str(exc))

    def _set_results(self, open_price: float, current: float, roi_percent: float) -> None:
        self.result_vars["open"].set(fmt(open_price, " USDT"))
        self.result_vars["roi"].set(fmt(roi_percent, "%"))
        diff = current - open_price if self.side.get() == "long" else open_price - current
        price_return = diff / open_price
        position = self._position_amount()
        if position is None:
            self.result_vars["margin"].set("-- USDT")
            self.result_vars["pnl"].set("-- USDT")
        else:
            self.result_vars["margin"].set(fmt(position / self.leverage.get(), " USDT"))
            self.result_vars["pnl"].set(fmt(position * price_return, " USDT"))
        self.result_vars["diff"].set(fmt(diff, " USDT"))
        self._refresh_side_result()

    def _position_amount(self):
        return self._positive_optional_amount(self.position_var.get(), "仓位金额")

    def _positive_optional_amount(self, raw: str, label: str):
        raw = raw.strip()
        if not raw:
            return None
        amount = parse_number(raw)
        if amount <= 0:
            raise ValueError(f"{label}必须大于 0")
        return amount

    def _error(self, message: str) -> None:
        self.status_var.set(f"错误：{message}")

    def clear(self) -> None:
        self.price_var.set("")
        self.open_var.set("")
        self.roi_var.set("")
        self.position_var.set("")
        self.status_var.set("已清空。输入标的价格后，选择一种计算方式。")
        self.result_vars["margin"].set("-- USDT")
        self.result_vars["open"].set("-- USDT")
        self.result_vars["roi"].set("-- %")
        self.result_vars["pnl"].set("-- USDT")
        self.result_vars["diff"].set("-- USDT")
        self._refresh_side_result()


def run_selftest() -> None:
    current = 100.0
    leverage = 5.0
    target_roi = 50.0 / 100.0

    long_open = current / (1 + target_roi / leverage)
    long_roi = (current / long_open - 1) * leverage * 100
    assert round(long_open, 6) == 90.909091
    assert round(long_roi, 6) == 50.0
    assert round(1000 * (current / long_open - 1), 6) == 100.0

    short_open = current / (1 - target_roi / leverage)
    short_roi = (1 - current / short_open) * leverage * 100
    assert round(short_open, 6) == 111.111111
    assert round(short_roi, 6) == 50.0
    assert round(1000 * (1 - current / short_open), 6) == 100.0
    assert round(200 * long_roi / 100, 6) == 100.0

    entry = 23233.0
    exit_price = 65512.0
    position = 487.89
    price_return = exit_price / entry - 1
    pnl_1x = position * price_return
    pnl_10x = position * price_return
    assert round(pnl_1x, 2) == 887.85
    assert round(pnl_10x, 2) == 887.85
    assert round(price_return * 1 * 100, 2) == 181.98
    assert round(price_return * 10 * 100, 2) == 1819.78
    assert round(position / 1, 2) == 487.89
    assert round(position / 10, 2) == 48.79


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        run_selftest()
        raise SystemExit(0)
    app = ProfitCalculator()
    app.mainloop()
