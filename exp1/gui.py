import ctypes
import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.font as tkfont
import csv
import os
import random
import time

from game_core import Order, Rider

# ================== 高 DPI 适配 ==================
def enable_high_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        dpi = ctypes.windll.user32.GetDpiForSystem()
        return dpi / 96.0
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
            hdc = ctypes.windll.user32.GetDC(0)
            dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)
            ctypes.windll.user32.ReleaseDC(0, hdc)
            return dpi / 96.0
        except Exception:
            return 1.0

SCALE = enable_high_dpi()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

random.seed(42)

WEATHER_FACTORS = {"晴": 0.92, "多云": 1.00, "阴": 1.00, "小雨": 1.04, "大雨": 1.08}
RIDER_FACTORS = {"R01": 0.94, "R02": 1.00, "R03": 1.06}
RIDER_NAMES = {"R01": "老手", "R02": "熟练", "R03": "新手"}

BG = "#f0f0f0"

def px(value):
    return max(1, int(round(value * SCALE)))

class DispatchGame:
    def __init__(self, root):
        self.root = root
        self.root.title("校园外卖骑手模拟器")
        self.root.configure(bg=BG)
        self.root.minsize(px(1100), px(700))

        try:
            self.root.tk.call("tk", "scaling", 96.0 / 72.0)
        except Exception:
            pass

        # 动态检测中文字体
        self.font_family = "Microsoft YaHei UI"
        if self.font_family not in tkfont.families(root):
            self.font_family = "Microsoft YaHei"
        if self.font_family not in tkfont.families(root):
            self.font_family = "微软雅黑"
        if self.font_family not in tkfont.families(root):
            self.font_family = "SimHei"
        if self.font_family not in tkfont.families(root):
            self.font_family = "Arial"

        def fs(size):
            return max(8, int(round(size * SCALE)))

        self.f_title = (self.font_family, fs(14))
        self.f_normal = (self.font_family, fs(10))
        self.f_small = (self.font_family, fs(9))
        self.f_button = (self.font_family, fs(11))
        self.f_timer = (self.font_family, fs(20))

        self._setup_styles()

        self.original_orders = self.load_orders()
        self.pending = []
        self.riders = {}
        self.current_rider_id = "R01"
        self.weather = "小雨"
        self.weather_factor = WEATHER_FACTORS[self.weather]
        self.time_left = 180
        self.score = 0
        self.combo = 0
        self.best_score = self.load_best_score()
        self.game_over = False

        self.order_pool = []
        self.initial_count = 8
        self.spawn_interval = 6000
        self.spawn_job = None

        self.build_ui()
        self.new_game()
        self.tick()

    # ---------- ttk.Style 集中配置 ----------
    def _setup_styles(self):
        style = ttk.Style()

        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, font=self.f_normal, foreground="#000000")
        style.configure("TLabelframe", background=BG)
        style.configure(
            "TLabelframe.Label",
            background=BG, font=self.f_normal, foreground="#000000"
        )

        style.configure(
            "TButton",
            font=self.f_button,
            padding=(px(12), px(10)),
        )

        style.configure(
            "Treeview",
            font=self.f_normal,
            rowheight=px(28),
            background="white",
            fieldbackground="white",
            foreground="#000000",
        )
        style.configure(
            "Treeview.Heading",
            font=self.f_normal,
        )
        style.map(
            "Treeview",
            background=[("selected", "#0078d4")],
            foreground=[("selected", "white")],
        )

        style.configure("Timer.TLabel", font=self.f_timer, background=BG, foreground="red")
        style.configure("Title.TLabel", font=self.f_title, background=BG, foreground="#000000")

        style.configure("StatusBlue.TLabel", font=self.f_normal, background=BG, foreground="blue")
        style.configure("StatusRed.TLabel", font=self.f_normal, background=BG, foreground="red")
        style.configure("StatusGreen.TLabel", font=self.f_normal, background=BG, foreground="green")
        style.configure("StatusPurple.TLabel", font=self.f_normal, background=BG, foreground="purple")

        style.configure("Red.TLabel", font=self.f_normal, background=BG, foreground="red")
        style.configure("Orange.TLabel", font=self.f_normal, background=BG, foreground="orange")

        style.configure("Hint.TLabel", font=self.f_small, background=BG, foreground="#555555")
        style.configure("Faint.TLabel", font=self.f_small, background=BG, foreground="#888888")

        # 骑手行：默认 / 选中（用背景色区分，不依赖主题边框）
        style.configure(
            "RiderRow.TFrame",
            background="#ffffff",
        )
        style.configure(
            "RiderRow.TLabel",
            background="#ffffff",
            font=self.f_normal,
            foreground="#000000",
        )
        style.configure(
            "RiderRowSel.TFrame",
            background="#d6eaff",
        )
        style.configure(
            "RiderRowSel.TLabel",
            background="#d6eaff",
            font=self.f_normal,
            foreground="#000000",
        )

    # ---------- 状态提示辅助 ----------
    def _set_status(self, text, color="blue"):
        style_map = {
            "blue": "StatusBlue.TLabel",
            "red": "StatusRed.TLabel",
            "green": "StatusGreen.TLabel",
            "purple": "StatusPurple.TLabel",
        }
        self.lbl_status.config(text=text, style=style_map.get(color, "StatusBlue.TLabel"))

    # ---------- 数据读取 ----------
    def load_orders(self):
        orders = []
        csv_path = os.path.join(BASE_DIR, "data", "orders_sample.csv")
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                o = Order(
                    row["order_id"], row["shop_type"],
                    float(row["distance_km"]), float(row["order_amount"]),
                    int(row["item_count"]), int(row["promise_min"])
                )
                o.taken_at = None
                orders.append(o)
        return orders

    def load_best_score(self):
        path = os.path.join(BASE_DIR, "output", "exp1", "best_score.txt")
        try:
            with open(path, encoding="utf-8") as f:
                return int(f.read().strip())
        except Exception:
            return 0

    def save_best_score(self):
        out_dir = os.path.join(BASE_DIR, "output", "exp1")
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "best_score.txt"), "w", encoding="utf-8") as f:
            f.write(str(self.best_score))

    # ---------- 界面构建 ----------
    def build_ui(self):
        # ============ 顶部信息栏 ============
        top = ttk.Frame(self.root, style="TFrame")
        top.pack(side=tk.TOP, fill=tk.X, padx=px(10), pady=px(5))

        self.lbl_time = ttk.Label(top, text="03:00", style="Timer.TLabel")
        self.lbl_time.pack(side=tk.LEFT, padx=px(10))

        self.lbl_weather = ttk.Label(
            top, text=f"天气 {self.weather} ×{self.weather_factor:.2f}",
            style="Title.TLabel"
        )
        self.lbl_weather.pack(side=tk.LEFT, padx=px(20))

        self.lbl_score = ttk.Label(top, text="调度得分 0", style="Title.TLabel")
        self.lbl_score.pack(side=tk.LEFT, padx=px(20))

        self.lbl_best = ttk.Label(
            top, text=f"历史最佳 {self.best_score}", style="Title.TLabel"
        )
        self.lbl_best.pack(side=tk.LEFT, padx=px(20))

        # ============ 底部状态栏（先 pack 到底部，保证始终完整显示） ============
        bottom = ttk.Frame(self.root, style="TFrame")
        bottom.pack(side=tk.BOTTOM, fill=tk.X, padx=px(10), pady=px(5))

        self.lbl_pending_count = ttk.Label(bottom, text="待派 0 单", style="TLabel")
        self.lbl_pending_count.pack(side=tk.LEFT, padx=px(10))

        self.lbl_done = ttk.Label(bottom, text="全队完成 0 单", style="TLabel")
        self.lbl_done.pack(side=tk.LEFT, padx=px(10))

        self.lbl_overtime = ttk.Label(bottom, text="超时 0 单", style="Red.TLabel")
        self.lbl_overtime.pack(side=tk.LEFT, padx=px(10))

        self.lbl_rate = ttk.Label(bottom, text="全队超时率 0.0%", style="TLabel")
        self.lbl_rate.pack(side=tk.LEFT, padx=px(10))

        self.lbl_combo = ttk.Label(bottom, text="连击 0", style="Orange.TLabel")
        self.lbl_combo.pack(side=tk.LEFT, padx=px(10))

        self.lbl_status = ttk.Label(bottom, text="", style="StatusBlue.TLabel")
        self.lbl_status.pack(side=tk.LEFT, padx=px(20))

        # ============ 主体三栏（最后 pack，占据中间剩余空间） ============
        main = ttk.Frame(self.root, style="TFrame")
        main.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=px(10), pady=px(5))

        # 左侧：待派订单
        left = ttk.LabelFrame(main, text="① 待派订单")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        cols = ("order_id", "shop_type", "distance", "item_count",
                "amount", "promise", "estimate")
        self.tree_pending = ttk.Treeview(left, columns=cols, show="headings", height=20)
        headers = ["订单号", "商家", "距离", "菜品", "金额", "承诺", "预计"]
        widths = [px(w) for w in [80, 60, 60, 50, 60, 60, 70]]
        for c, t, w in zip(cols, headers, widths):
            self.tree_pending.heading(c, text=t)
            self.tree_pending.column(c, width=w, anchor=tk.CENTER)
        self.tree_pending.pack(fill=tk.BOTH, expand=True, padx=px(5), pady=px(5))

        self.tree_pending.tag_configure("suitable", foreground="green")
        self.tree_pending.tag_configure("unsuitable", foreground="red")
        self.tree_pending.bind("<Double-1>", lambda e: self.on_assign())

        # 中间：骑手与在手订单
        mid = ttk.LabelFrame(main, text="② 骑手与在手订单")
        mid.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=px(10))

        rider_frame = ttk.Frame(mid, style="TFrame")
        rider_frame.pack(fill=tk.X, padx=px(5), pady=px(5))

        self.rider_labels = {}
        self.rider_rows = {}

        for rid in ["R01", "R02", "R03"]:
            row = ttk.Frame(rider_frame, style="RiderRow.TFrame", cursor="hand2")
            row.pack(fill=tk.X, pady=px(3))

            rid_lbl = ttk.Label(
                row, text=rid, style="RiderRow.TLabel",
                cursor="hand2", width=4, anchor=tk.W
            )
            rid_lbl.pack(side=tk.LEFT, padx=(px(12), px(5)), pady=px(6))

            stat_lbl = ttk.Label(
                row, text="", style="RiderRow.TLabel",
                anchor=tk.W, cursor="hand2"
            )
            stat_lbl.pack(side=tk.LEFT, padx=px(10))

            self.rider_labels[rid] = stat_lbl
            self.rider_rows[rid] = row

            for w in (row, rid_lbl, stat_lbl):
                w.bind("<Button-1>", lambda e, r=rid: self.select_rider(r))

        ttk.Label(mid, text="该骑手在手订单", style="TLabel", anchor="w").pack(
            fill=tk.X, padx=px(10), pady=(px(10), 0)
        )

        cols2 = ("order_id", "distance", "item_count", "promise", "holding", "estimate")
        self.tree_holding = ttk.Treeview(mid, columns=cols2, show="headings", height=10)
        headers2 = ["订单号", "距离", "菜品", "承诺", "在手", "预计"]
        widths2 = [px(w) for w in [80, 60, 50, 60, 60, 70]]
        for c, t, w in zip(cols2, headers2, widths2):
            self.tree_holding.heading(c, text=t)
            self.tree_holding.column(c, width=w, anchor=tk.CENTER)
        self.tree_holding.pack(fill=tk.BOTH, expand=True, padx=px(5), pady=(0, px(5)))
        self.tree_holding.bind("<Double-1>", lambda e: self.on_deliver())

        # 右侧：按钮与提示
        right = ttk.Frame(main, style="TFrame")
        right.pack(side=tk.LEFT, fill=tk.Y, padx=px(10))

        ttk.Button(right, text="③ 派单 →", command=self.on_assign,
                   width=16).pack(pady=px(8))
        ttk.Button(right, text="④ ← 送达", command=self.on_deliver,
                   width=16).pack(pady=px(8))
        ttk.Button(right, text="全部送达", command=self.on_deliver_all,
                   width=16).pack(pady=px(8))
        ttk.Button(right, text="重新开始", command=self.new_game,
                   width=16).pack(pady=px(8))

        tips_frame = ttk.Frame(right, style="TFrame")
        tips_frame.pack(fill=tk.X, pady=px(20))
        ttk.Label(tips_frame, text="快捷键提示", style="TLabel").pack(anchor=tk.W)
        ttk.Label(tips_frame, text="双击列表更快", style="Hint.TLabel").pack(anchor=tk.W)
        ttk.Label(tips_frame, text="1 / 2 / 3 换骑手", style="Hint.TLabel").pack(anchor=tk.W)
        ttk.Label(tips_frame, text="Enter 派单  空格 送达", style="Hint.TLabel").pack(anchor=tk.W)
        ttk.Label(tips_frame, text="绿字：适合该骑手   红字：超时风险高",
                  style="Faint.TLabel").pack(anchor=tk.W, pady=px(5))

        # 快捷键
        self.root.bind("1", lambda e: self.select_rider("R01"))
        self.root.bind("2", lambda e: self.select_rider("R02"))
        self.root.bind("3", lambda e: self.select_rider("R03"))
        self.root.bind("<Return>", lambda e: self.on_assign())
        self.root.bind("<space>", lambda e: self.on_deliver())
        self.root.bind("r", lambda e: self.new_game())
        self.root.bind("R", lambda e: self.new_game())

    # ---------- 骑手选择与高亮 ----------
    def select_rider(self, rid):
        self.current_rider_id = rid
        self.refresh_pending()
        self.refresh_holding()
        self.update_rider_highlight()

    def update_rider_highlight(self):
        for r, row in self.rider_rows.items():
            is_selected = (r == self.current_rider_id)
            frame_style = "RiderRowSel.TFrame" if is_selected else "RiderRow.TFrame"
            label_style = "RiderRowSel.TLabel" if is_selected else "RiderRow.TLabel"
            row.config(style=frame_style)
            for child in row.winfo_children():
                child.config(style=label_style)

    # ---------- 游戏流程 ----------
    def new_game(self):
        if self.spawn_job is not None:
            try:
                self.root.after_cancel(self.spawn_job)
            except Exception:
                pass
            self.spawn_job = None

        all_orders = [
            Order(o.order_id, o.shop_type, o.distance_km,
                  o.amount, o.item_count, o.promise_min)
            for o in self.original_orders
        ]
        for o in all_orders:
            o.taken_at = None

        random.shuffle(all_orders)
        self.pending = all_orders[:self.initial_count]
        self.order_pool = all_orders[self.initial_count:]

        self.riders = {rid: Rider(rid) for rid in ["R01", "R02", "R03"]}
        self.time_left = 180
        self.score = 0
        self.combo = 0
        self.game_over = False
        self.current_rider_id = "R01"
        self.lbl_time.config(text="03:00")
        self._set_status("订单会源源不断进来，注意别让骑手闲着…", "blue")
        self.refresh_all()
        self.update_rider_highlight()
        self.schedule_spawn()

    def schedule_spawn(self):
        if self.game_over:
            return
        self.spawn_job = self.root.after(self.spawn_interval, self.spawn_order)

    def spawn_order(self):
        if self.game_over:
            return
        if not self.order_pool:
            self._set_status("订单已全部涌入，加油送完它们！", "blue")
            return

        idx = random.randrange(len(self.order_pool))
        new_order = self.order_pool.pop(idx)
        new_order.taken_at = None
        self.pending.append(new_order)

        self._set_status(f"新订单 {new_order.order_id} 涌入！", "purple")

        if len(self.order_pool) % 5 == 0:
            self.weather = random.choice(list(WEATHER_FACTORS.keys()))
            self.weather_factor = WEATHER_FACTORS[self.weather]
            self.lbl_weather.config(
                text=f"天气 {self.weather} ×{self.weather_factor:.2f}"
            )

        self.refresh_all()
        self.schedule_spawn()

    # ---------- 刷新 ----------
    def refresh_all(self):
        self.refresh_pending()
        self.refresh_riders()
        self.refresh_holding()
        self.refresh_stats()

    def refresh_pending(self):
        self.tree_pending.delete(*self.tree_pending.get_children())
        rid = self.current_rider_id
        rf = RIDER_FACTORS[rid]
        wf = self.weather_factor
        for o in self.pending:
            base = 18 + o.distance_km * 5 + o.item_count * 2.5
            est = round(base * wf * rf, 1)
            tag = "suitable" if est <= o.promise_min else "unsuitable"
            self.tree_pending.insert("", tk.END, values=(
                o.order_id, o.shop_type, o.distance_km, o.item_count,
                o.amount, o.promise_min, est
            ), tags=(tag,))

    def refresh_riders(self):
        for rid, r in self.riders.items():
            stats = r.stats
            total = stats["total"]
            overtime = stats["overtime"]
            rate = stats["rate"]
            rate_str = f"{rate * 100:.1f}%" if total > 0 else "-"
            text = (f"{RIDER_NAMES[rid]} ×{RIDER_FACTORS[rid]:.2f}  "
                    f"在手{r.load}/3  完成 {total}  超时 {overtime}  {rate_str}")
            self.rider_labels[rid].config(text=text)

    def refresh_holding(self):
        selected_id = None
        sel = self.tree_holding.selection()
        if sel:
            selected_id = self.tree_holding.item(sel[0])["values"][0]

        self.tree_holding.delete(*self.tree_holding.get_children())
        rid = self.current_rider_id
        r = self.riders[rid]
        rf = RIDER_FACTORS[rid]
        wf = self.weather_factor
        now = time.time()
        for o in r.holding:
            if getattr(o, 'taken_at', None) is not None:
                seconds = int(now - o.taken_at)
            else:
                seconds = 0
            base = 18 + o.distance_km * 5 + o.item_count * 2.5
            est = round(base * wf * rf + seconds * 0.15, 1)
            item_id = self.tree_holding.insert("", tk.END, values=(
                o.order_id, o.distance_km, o.item_count,
                o.promise_min, f"{seconds}s", est
            ))
            if selected_id is not None and o.order_id == selected_id:
                self.tree_holding.selection_set(item_id)

    def refresh_stats(self):
        pending_count = len(self.pending)
        total_done = sum(r.stats["total"] for r in self.riders.values())
        total_overtime = sum(r.stats["overtime"] for r in self.riders.values())
        rate = total_overtime / total_done if total_done > 0 else 0.0

        self.lbl_pending_count.config(text=f"待派 {pending_count} 单")
        self.lbl_done.config(text=f"全队完成 {total_done} 单")
        self.lbl_overtime.config(text=f"超时 {total_overtime} 单")
        self.lbl_rate.config(text=f"全队超时率 {rate * 100:.1f}%")
        self.lbl_combo.config(text=f"连击 {self.combo}")
        self.lbl_score.config(text=f"调度得分 {self.score}")
        self.lbl_best.config(text=f"历史最佳 {self.best_score}")

    # ---------- 按钮事件 ----------
    def on_assign(self):
        if self.game_over:
            return
        sel = self.tree_pending.selection()
        if not sel:
            messagebox.showinfo("提示", "请先在待派订单中选择一条订单")
            return

        item = self.tree_pending.item(sel[0])
        order_id = item["values"][0]
        order = next((o for o in self.pending if o.order_id == order_id), None)
        if not order:
            return

        rid = self.current_rider_id
        r = self.riders[rid]
        if r.take(order):
            order.taken_at = time.time()
            self.pending.remove(order)
            self.refresh_all()
            self._set_status(f"派单成功：{order_id} -> {rid}", "green")
        else:
            messagebox.showwarning(
                "派单失败",
                f"{rid} 手上已有 {r.load} 单，最多同时带 3 单"
            )
            self._set_status(f"派单失败：{rid} 已满 3 单", "red")
            self.refresh_riders()

    def on_deliver(self):
        if self.game_over:
            return
        sel = self.tree_holding.selection()
        if not sel:
            messagebox.showinfo("提示", "请先在在手订单中选择一单")
            return

        item = self.tree_holding.item(sel[0])
        order_id = item["values"][0]
        rid = self.current_rider_id
        r = self.riders[rid]
        order = next((o for o in r.holding if o.order_id == order_id), None)
        if not order:
            return

        seconds_in_hand = time.time() - getattr(order, 'taken_at', time.time())
        base = 18 + order.distance_km * 5 + order.item_count * 2.5
        actual = round(base * self.weather_factor * RIDER_FACTORS[rid] + seconds_in_hand * 0.15, 1)
        overtime = r.complete(order_id, actual)

        if overtime is True:
            self.combo = 0
            self._set_status(f"{order_id} 超时！", "red")
        elif overtime is False:
            self.score += 10
            self.combo += 1
            self._set_status(f"{order_id} 准时送达 +10", "green")

        self.refresh_all()

    def on_deliver_all(self):
        if self.game_over:
            return
        rid = self.current_rider_id
        r = self.riders[rid]
        now = time.time()
        for order in list(r.holding):
            seconds_in_hand = now - getattr(order, 'taken_at', now)
            base = 18 + order.distance_km * 5 + order.item_count * 2.5
            actual = round(base * self.weather_factor * RIDER_FACTORS[rid] + seconds_in_hand * 0.15, 1)
            overtime = r.complete(order.order_id, actual)
            if overtime is True:
                self.combo = 0
            elif overtime is False:
                self.score += 10
                self.combo += 1
        self.refresh_all()

    # ---------- 弹窗总结 ----------
    def show_game_over_dialog(self, is_new_record):
        total_done = sum(r.stats["total"] for r in self.riders.values())
        total_overtime = sum(r.stats["overtime"] for r in self.riders.values())
        rate = (total_overtime / total_done * 100) if total_done > 0 else 0.0

        msg = f"时间到！本局已结束。\n\n"
        msg += f"调度得分：{self.score}\n"
        msg += f"全队完成：{total_done} 单\n"
        msg += f"全队超时：{total_overtime} 单\n"
        msg += f"全队超时率：{rate:.1f}%\n"
        msg += f"历史最佳：{self.best_score}\n"
        if is_new_record:
            msg += "\n🎉 恭喜刷新历史最佳记录！"

        messagebox.showinfo("本局结束", msg)

    # ---------- 心跳时钟 ----------
    def tick(self):
        if not self.game_over:
            if self.time_left > 0:
                self.time_left -= 1
                m = self.time_left // 60
                s = self.time_left % 60
                self.lbl_time.config(text=f"{m:02d}:{s:02d}")
                self.refresh_holding()
                self.root.after(1000, self.tick)
            else:
                self.game_over = True
                if self.spawn_job is not None:
                    try:
                        self.root.after_cancel(self.spawn_job)
                    except Exception:
                        pass
                    self.spawn_job = None

                self._set_status("本局结束。点「重新开始」或按 R 再来一局。", "blue")

                is_new_record = False
                if self.score > self.best_score:
                    self.best_score = self.score
                    self.save_best_score()
                    self.lbl_best.config(text=f"历史最佳 {self.best_score}")
                    is_new_record = True

                self.show_game_over_dialog(is_new_record)
        else:
            self.root.after(1000, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    game = DispatchGame(root)
    root.mainloop()