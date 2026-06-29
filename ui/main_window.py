# VisuMatch HDR 主窗口模块

import os
import sys
import copy
import ctypes
import webbrowser
import tkinter as tk
from tkinter import simpledialog, messagebox, filedialog
from PIL import Image

import customtkinter as ctk

from ui.i18n import _, set_lang, get_lang
from ui.theme import (
    init_theme, theme_color,
    UI_FONT, UI_FONT_BOLD, UI_FONT_SMALL, UI_FONT_TITLE, UI_FONT_MONO,
    UI_FONT_SIDEBAR_TITLE,
    WINDOW_SIZE, SIDEBAR_WIDTH,
    SLIDER_LABEL_WIDTH, SLIDER_ENTRY_WIDTH,
    COLOR_WINDOW_BG, COLOR_SIDEBAR_BG, COLOR_BORDER,
    COLOR_ACCENT, COLOR_ACCENT_HOVER,
    COLOR_PREVIEW_ACTIVE, COLOR_PREVIEW_HOVER,
    COLOR_SUCCESS, COLOR_SUCCESS_HOVER,
    COLOR_BTN_IDLE, COLOR_BTN_IDLE_HOVER,
    COLOR_TEXT_SECONDARY, COLOR_HINT,
    APP_VERSION
)
from ui.components import SliderRow, SectionCard, FreezeOverlay, DisplayItem
from core.display_manager import DisplayManager
from core.calibration import CalibrationSession
from core.color_math import generate_pq_lut
from core.icc_rw import ICCProfile


class MainWindow(ctk.CTk):
    '''VisuMatch HDR 主窗口：左侧边栏 + 右侧模块网格。'''

    def __init__(self):
        super().__init__()
        # 初始化 DPI 感知（保留原逻辑）
        self._set_dpi_awareness()

        # 初始化业务层
        self.dm = DisplayManager()
        self._init_base_icc()
        self.session = CalibrationSession(self.dm, self.icc_handle, self.MHC2)

        # 窗口设置
        self.title(_("VisuMatch HDR"))
        self.geometry(WINDOW_SIZE)
        self.minsize(800, 540)

        # UI 状态
        self._ui_frozen = False
        self._slider_rows = []  # 收集所有 SliderRow 实例，用于 SDR 冻结/解冻
        self._previewing = False  # 预览切换按钮状态
        self._display_items = []  # 侧边栏显示器列表项

        # 构建 UI
        self.build_ui()
        self._apply_ui_state()

        # 关闭窗口时取消预览
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_dpi_awareness(self):
        '''保留原 set_dpi_awareness 逻辑。'''
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    def _init_base_icc(self):
        '''加载基础 ICC 文件并初始化 MHC2。'''
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        base_dir = getattr(sys, "_MEIPASS", project_root)
        self._base_dir = base_dir  # 资源根目录，供图标等其它资源加载复用
        self.icc_handle = ICCProfile(os.path.join(base_dir, "data", "hdr_empty.icc"))
        self.icc_data = self.icc_handle.read_all()
        self.MHC2 = copy.deepcopy(self.icc_data["MHC2"])
        if self.MHC2["red_lut"] == [0, 1]:
            self.MHC2["red_lut"] = generate_pq_lut().tolist()
            self.MHC2["green_lut"] = generate_pq_lut().tolist()
            self.MHC2["blue_lut"] = generate_pq_lut().tolist()
            self.MHC2["entry_count"] = len(self.MHC2["red_lut"])

    def build_ui(self):
        '''构建三面板布局 UI。'''
        if not self.dm.displays:
            messagebox.showwarning(_("警告"), _("请先选择显示器"))
            self.destroy()
            return

        # === 核心数据变量（tk.Variable）===
        if not hasattr(self, 'r_gain'):
            self.r_gain = tk.DoubleVar(value=1.0)
            self.g_gain = tk.DoubleVar(value=1.0)
            self.b_gain = tk.DoubleVar(value=1.0)
            self.global_sat = tk.DoubleVar(value=1.0)
            self.r_sat = tk.DoubleVar(value=1.0)
            self.g_sat = tk.DoubleVar(value=1.0)
            self.b_sat = tk.DoubleVar(value=1.0)
            self.peak_nits = tk.DoubleVar(value=600.0)
            self.min_nits = tk.DoubleVar(value=0.005)
            self.max_frame_nits = tk.DoubleVar(value=400.0)
            # 灰阶控制点
            self.gray_points = {0: [1.0, 1.0, 1.0], 1023: [1.0, 1.0, 1.0]}
            self.current_point_idx = tk.IntVar(value=1023)
            # 选中点的局部滑块变量
            self.pt_r = tk.DoubleVar(value=1.0)
            self.pt_g = tk.DoubleVar(value=1.0)
            self.pt_b = tk.DoubleVar(value=1.0)
            # 显示器选择变量
            monitor_keys = sorted(self.dm.displays.keys())
            self.monitor_var = tk.StringVar(value=monitor_keys[0] if monitor_keys else "")
            # 语言变量
            self.lang_var = tk.StringVar(value=get_lang())
            # 保存后应用为默认开关
            self.icc_set_var = tk.BooleanVar(value=True)
            # 记录初始参数快照，用于判定"用户是否做过调整"
            self._initial_snapshot = self._snapshot_params()
            self._adjusted = False  # 参数是否相对初始值有差异
            # 绑定参数变量变化，触发"是否调整过"检测
            for var in [self.r_gain, self.g_gain, self.b_gain,
                        self.global_sat, self.r_sat, self.g_sat, self.b_sat,
                        self.peak_nits, self.min_nits, self.max_frame_nits]:
                var.trace_add("write", lambda *a: self._check_adjusted())

        # 重置 UI 状态
        self._slider_rows = []
        self._previewing = False
        self._display_items = []

        # === 顶层两栏容器 (grid) ===
        self.grid_columnconfigure(0, weight=0, minsize=SIDEBAR_WIDTH)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # === 右侧主区域（先构建，确保 freeze_overlay 在 sidebar 触发冻结前已创建）===
        self._build_main_area()

        # === 左侧边栏 ===
        self._build_sidebar()

    def _build_sidebar(self):
        '''构建左侧边栏：语言切换 + 显示器列表 + 操作按钮。'''
        sidebar = ctk.CTkFrame(self, width=SIDEBAR_WIDTH, corner_radius=0,
                               fg_color=COLOR_SIDEBAR_BG)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.pack_propagate(False)
        self.sidebar_frame = sidebar

        # 侧边栏右侧边框
        border = ctk.CTkFrame(sidebar, width=1, fg_color=COLOR_BORDER)
        border.pack(side="right", fill="y")

        # --- 标题区（标题一行；版本号 + GitHub 图标下一行并列）---
        # 第一行：标题
        ctk.CTkLabel(sidebar, text="VisuMatch HDR", font=UI_FONT_TITLE,
                     text_color=COLOR_ACCENT).pack(pady=(15, 0), padx=15, anchor="w")

        # 第二行：版本号 + GitHub 图标按钮并列
        version_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        version_row.pack(pady=(2, 5), padx=15, anchor="w")

        # 版本号（小字体灰色，不抢眼）
        ctk.CTkLabel(version_row, text=APP_VERSION, font=UI_FONT_SMALL,
                     text_color=COLOR_TEXT_SECONDARY).pack(side="left")

        # GitHub 图标按钮（侧边栏白底，用黑色 logo；点击跳转项目仓库）
        gh_icon_path = os.path.join(
            self._base_dir, "data", "GitHub_Invertocat_Black_Clearspace.png")
        gh_img = ctk.CTkImage(light_image=Image.open(gh_icon_path), size=(20, 20))
        self.btn_github = ctk.CTkButton(
            version_row, text="", image=gh_img, command=self._on_github_click,
            width=24, height=24, fg_color="transparent",
            border_width=0, cursor="hand2"
        )
        self.btn_github.pack(side="left", padx=(8, 0))

        # 分隔线
        ctk.CTkFrame(sidebar, height=1, fg_color=COLOR_BORDER).pack(
            fill="x", padx=15, pady=5)

        # --- 语言切换（标题固定显示 "Language" 不随语言切换）---
        ctk.CTkLabel(sidebar, text="Language", font=UI_FONT_SIDEBAR_TITLE,
                     text_color=COLOR_TEXT_SECONDARY).pack(padx=15, pady=(5, 3), anchor="w")
        lang_cb = ctk.CTkOptionMenu(
            sidebar, variable=self.lang_var, values=["zh", "en"],
            font=UI_FONT, width=SIDEBAR_WIDTH - 40
        )
        lang_cb.pack(padx=15, fill="x")
        lang_cb.configure(command=self._on_lang_changed)

        # 分隔线
        ctk.CTkFrame(sidebar, height=1, fg_color=COLOR_BORDER).pack(
            fill="x", padx=15, pady=8)

        # --- 已检测显示器列表 ---
        self._sidebar_detected_label = ctk.CTkLabel(
            sidebar, text=_("已检测显示器"), font=UI_FONT_SIDEBAR_TITLE,
            text_color=COLOR_TEXT_SECONDARY)
        self._sidebar_detected_label.pack(
            padx=15, pady=(0, 5), anchor="w")

        # 显示器列表（普通 Frame，无滚动条）
        self.display_list_frame = ctk.CTkFrame(
            sidebar, fg_color="transparent"
        )
        self.display_list_frame.pack(fill="both", expand=True, padx=10, pady=5)

        monitor_keys = sorted(self.dm.displays.keys())
        for key in monitor_keys:
            info = self.dm.displays.get(key, {})
            friendly_name = info.get("target", {}).get("friendly_name", key)
            status = info.get("color_work_status", "sdr")
            short_name = friendly_name if len(friendly_name) <= 16 else friendly_name[:14] + ".."

            item = DisplayItem(self.display_list_frame, short_name, status)
            item.pack(fill="x", pady=2)
            item.configure(cursor="hand2")
            item.bind("<Button-1>", lambda e, k=key, itm=item: self._on_display_click(k, itm))

            self._display_items.append({"key": key, "item": item})

        # 默认选中（保留当前 monitor_var 若有效，否则选第一个）
        current_key = self.monitor_var.get()
        selected = None
        for di in self._display_items:
            if di["key"] == current_key:
                selected = di
                break
        if selected is None and self._display_items:
            selected = self._display_items[0]
        if selected:
            self._on_display_click(selected["key"], selected["item"])

        # 分隔线
        ctk.CTkFrame(sidebar, height=1, fg_color=COLOR_BORDER).pack(
            fill="x", padx=15, pady=5)

        # --- 底部按钮区 ---
        btn_area = ctk.CTkFrame(sidebar, fg_color="transparent")
        btn_area.pack(fill="x", padx=15, pady=(5, 15))

        # 预览按钮（默认灰色，有调整后变蓝，点击加载色彩配置文件）
        self.btn_preview = ctk.CTkButton(
            btn_area, text=_("预览"), command=self._on_preview,
            font=UI_FONT_BOLD, height=36, corner_radius=6,
            fg_color=COLOR_BTN_IDLE, hover_color=COLOR_BTN_IDLE_HOVER
        )
        self.btn_preview.pack(fill="x", pady=2)

        # 取消预览按钮（默认灰色禁用，预览激活后变红可点击）
        self.btn_cancel_preview = ctk.CTkButton(
            btn_area, text=_("取消预览"), command=self._on_cancel_preview,
            state="disabled", font=UI_FONT_BOLD, height=36, corner_radius=6,
            fg_color=COLOR_BTN_IDLE, hover_color=COLOR_BTN_IDLE_HOVER
        )
        self.btn_cancel_preview.pack(fill="x", pady=2)

        # 导出配置组（按钮 + 应用为默认复选框，边框分组表明二者关联）
        export_group = ctk.CTkFrame(
            btn_area, fg_color=COLOR_WINDOW_BG, border_width=1,
            border_color=COLOR_BORDER, corner_radius=6
        )
        export_group.pack(fill="x", pady=2)

        # 导出配置按钮（默认灰色，有调整后变绿）
        self.btn_save = ctk.CTkButton(
            export_group, text=_("导出配置"), command=self._on_save,
            font=UI_FONT_BOLD, height=36, corner_radius=6,
            fg_color=COLOR_BTN_IDLE, hover_color=COLOR_BTN_IDLE_HOVER
        )
        self.btn_save.pack(fill="x", padx=6, pady=(6, 2))

        # 应用为默认色彩配置文件（与导出按钮同组，勾选后导出时同时设为系统默认）
        self.chk_default = ctk.CTkCheckBox(
            export_group, text=_("应用为默认色彩配置文件"), variable=self.icc_set_var,
            font=UI_FONT_SMALL
        )
        self.chk_default.pack(anchor="w", padx=6, pady=(2, 6))

        # 初始化按钮颜色（默认灰色，无调整）
        if hasattr(self, '_initial_snapshot'):
            self._update_action_buttons_color()

    def _build_main_area(self):
        '''构建右侧主区域：4 个模块的 grid 布局 + SDR 提醒条悬浮。'''
        main = ctk.CTkFrame(self, fg_color=COLOR_WINDOW_BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_propagate(False)
        self.main_frame = main

        # 配置 grid 权重（不再为 SDR 提醒条预留 row=0，改用 place 悬浮）
        # row=0: 上排模块
        main.grid_rowconfigure(0, weight=3, minsize=180)
        # row=1: 下排模块（灰阶需要更多空间）
        main.grid_rowconfigure(1, weight=4, minsize=220)
        main.grid_columnconfigure(0, weight=3, minsize=250)
        main.grid_columnconfigure(1, weight=4, minsize=300)

        main_padding = 10

        # --- SDR 冻结遮罩（Toplevel 半透明，覆盖 main 区域，默认隐藏）---
        self.freeze_overlay = FreezeOverlay(
            main,
            _("当前为 SDR 显示器\n校准功能仅在 HDR 模式下可用")
        )

        # --- 模块 1: 亮度信息 (左上 row=0, col=0) ---
        card_bright = SectionCard(main, _("亮度信息"))
        card_bright.grid(row=0, column=0, padx=main_padding, pady=main_padding, sticky="nsew")

        self._add_slider_row(card_bright.content, _("最低亮度 nit:"),
                             self.min_nits, 0, 0.5, 0.0001)
        self._add_slider_row(card_bright.content, _("峰值亮度 nit:"),
                             self.peak_nits, 100, 4000, 1.0)
        self._add_slider_row(card_bright.content, _("全屏亮度 nit:"),
                             self.max_frame_nits, 100, 1500, 1.0)

        # --- 模块 2: 白平衡 (右上 row=0, col=1) ---
        card_wb = SectionCard(main, _("白平衡"))
        card_wb.grid(row=0, column=1, padx=main_padding, pady=main_padding, sticky="nsew")

        self._add_slider_row(card_wb.content, _("红色增益:"), self.r_gain, 0.5, 1.5, 0.01)
        self._add_slider_row(card_wb.content, _("绿色增益:"), self.g_gain, 0.5, 1.5, 0.01)
        self._add_slider_row(card_wb.content, _("蓝色增益:"), self.b_gain, 0.5, 1.5, 0.01)

        # --- 模块 3: 饱和度 (左下 row=1, col=0) ---
        card_sat = SectionCard(main, _("饱和度"))
        card_sat.grid(row=1, column=0, padx=main_padding, pady=main_padding, sticky="nsew")

        self._add_slider_row(card_sat.content, _("全局饱和:"), self.global_sat, 0.5, 1.2, 0.01)
        self._add_slider_row(card_sat.content, _("红色饱和:"), self.r_sat, 0.0, 1.5, 0.01)
        self._add_slider_row(card_sat.content, _("绿色饱和:"), self.g_sat, 0.0, 1.5, 0.01)
        self._add_slider_row(card_sat.content, _("蓝色饱和:"), self.b_sat, 0.0, 1.5, 0.01)

        # --- 模块 4: 灰阶 (右下 row=1, col=1) ---
        card_gray = SectionCard(main, _("灰阶曲线"))
        card_gray.grid(row=1, column=1, padx=main_padding, pady=main_padding, sticky="nsew")

        # 提示文字
        ctk.CTkLabel(
            card_gray.content,
            text=_("针对特定亮度级别进行修正 (0=黑, 1023=白)。"),
            font=UI_FONT_SMALL, text_color=COLOR_HINT, justify="left", anchor="w"
        ).pack(fill="x", pady=(0, 5))

        # Listbox + 控制面板 横向排列
        pt_frame = ctk.CTkFrame(card_gray.content, fg_color="transparent")
        pt_frame.pack(fill="both", expand=True)

        # 左侧：Listbox
        lb_container = ctk.CTkFrame(pt_frame, fg_color="transparent")
        lb_container.pack(side="left", fill="both", expand=True)

        lb_v_scroll = ctk.CTkScrollbar(lb_container, orientation="vertical")

        self.lb_points = tk.Listbox(
            lb_container, height=5, font=UI_FONT_MONO, width=35,
            yscrollcommand=lb_v_scroll.set,
            bg=theme_color("CTkEntry", "fg_color"),
            fg=theme_color("CTkLabel", "text_color"),
            selectbackground=COLOR_ACCENT,
            selectforeground="white",
            highlightthickness=0, borderwidth=0
        )
        lb_v_scroll.configure(command=self.lb_points.yview)
        self.lb_points.pack(side="left", fill="both", expand=True)
        lb_v_scroll.pack(side="right", fill="y")

        # 右侧：控制面板
        ctrl_panel = ctk.CTkFrame(pt_frame, fg_color="transparent")
        ctrl_panel.pack(side="left", fill="both", padx=(10, 0))

        # 控制点调整滑块
        self._add_slider_row(ctrl_panel, _("选中点红色:"), self.pt_r, 0.8, 1.2, 0.001)
        self._add_slider_row(ctrl_panel, _("选中点绿色:"), self.pt_g, 0.8, 1.2, 0.001)
        self._add_slider_row(ctrl_panel, _("选中点蓝色:"), self.pt_b, 0.8, 1.2, 0.001)

        # 添加/移除按钮（分两行排列）
        self.btn_add = ctk.CTkButton(ctrl_panel, text=_("添加控制点 (+)"),
                                     command=self._add_point, font=UI_FONT,
                                     height=28)
        self.btn_add.pack(fill="x", pady=(5, 2))
        self.btn_remove = ctk.CTkButton(ctrl_panel, text=_("移除点 (-)"),
                                        command=self._remove_point, font=UI_FONT,
                                        height=28)
        self.btn_remove.pack(fill="x", pady=2)

        # 绑定事件
        self.lb_points.bind("<<ListboxSelect>>", self._on_point_select)
        self.pt_r.trace_add("write", self._on_point_slider_change)
        self.pt_g.trace_add("write", self._on_point_slider_change)
        self.pt_b.trace_add("write", self._on_point_slider_change)

        # 初始化列表
        self._update_listbox()

    def _add_slider_row(self, parent, label, variable, from_, to, resolution=1.0):
        '''辅助方法：创建 SliderRow 并加入收集列表。'''
        row = SliderRow(parent, label, variable, from_, to, resolution)
        row.pack(fill="x", pady=3)
        self._slider_rows.append(row)
        return row

    # === 侧边栏显示器点击 ===

    def _on_display_click(self, key, item):
        '''点击侧边栏显示器项时的处理。'''
        # 若处于预览态且切换到不同显示器，先在原显示器上取消预览
        if self._previewing and self.monitor_var.get() != key:
            self._on_cancel()  # 使用旧 monitor_var 值
            self._previewing = False
            self._set_cancel_preview_active(False)
        for di in self._display_items:
            di["item"].set_selected(False)
        item.set_selected(True)
        self.monitor_var.set(key)
        self._apply_ui_state()

    # === 预览/取消预览按钮 ===

    def _set_cancel_preview_active(self, active):
        '''切换取消预览按钮的可用状态与外观。'''
        if not hasattr(self, "btn_cancel_preview"):
            return
        if active:
            self.btn_cancel_preview.configure(
                state="normal",
                fg_color=COLOR_PREVIEW_ACTIVE,
                hover_color=COLOR_PREVIEW_HOVER
            )
        else:
            self.btn_cancel_preview.configure(
                state="disabled",
                fg_color=COLOR_BTN_IDLE,
                hover_color=COLOR_BTN_IDLE_HOVER
            )

    def _on_preview(self):
        '''加载色彩配置文件预览。'''
        if self._ui_frozen:
            return
        if not self._on_apply():
            messagebox.showerror(_("错误"), _("生成预览失败，请查看日志"))
            return
        self._previewing = True
        self._set_cancel_preview_active(True)

    def _on_cancel_preview(self):
        '''取消预览，卸载色彩配置文件。'''
        if not self._previewing:
            return
        self._on_cancel()
        self._previewing = False
        self._set_cancel_preview_active(False)

    # === 灰阶控制点逻辑 ===

    def _update_listbox(self):
        '''更新控制点列表显示。'''
        self.lb_points.delete(0, tk.END)
        for x in sorted(self.gray_points.keys()):
            vals = self.gray_points[x]
            self.lb_points.insert(tk.END, f"{_('灰阶')} {x:4d} | R:{vals[0]:.3f} G:{vals[1]:.3f} B:{vals[2]:.3f}")

    def _on_point_select(self, event=None):
        '''列表选中时，更新当前点索引与滑块值。'''
        sel = self.lb_points.curselection()
        if not sel:
            return
        txt = self.lb_points.get(sel[0])
        try:
            level = int(txt.split("|")[0].replace(_("灰阶"), "").strip())
            self.current_point_idx.set(level)
            vals = self.gray_points[level]
            self.pt_r.set(vals[0])
            self.pt_g.set(vals[1])
            self.pt_b.set(vals[2])
        except Exception:
            pass

    def _add_point(self):
        '''添加控制点。'''
        val = simpledialog.askinteger(_("添加控制点"), _("输入灰阶级数 (1-1022):"), parent=self, minvalue=1, maxvalue=1022)
        if val:
            if val not in self.gray_points:
                self.gray_points[val] = [1.0, 1.0, 1.0]
                self._update_listbox()
                idx = sorted(self.gray_points.keys()).index(val)
                self.lb_points.selection_clear(0, tk.END)
                self.lb_points.selection_set(idx)
                self._on_point_select()
                self._check_adjusted()

    def _remove_point(self):
        '''移除控制点。'''
        sel = self.lb_points.curselection()
        if not sel:
            return
        txt = self.lb_points.get(sel[0])
        try:
            level = int(txt.split("|")[0].replace(_("灰阶"), "").strip())
            if level == 0 or level == 1023:
                messagebox.showwarning(_("警告"), _("无法移除端点 (0 或 1023)。"))
                return
            del self.gray_points[level]
            self._update_listbox()
            self._check_adjusted()
        except Exception:
            pass

    def _on_point_slider_change(self, *args):
        '''选中点滑块变化时写回 gray_points 并更新列表。'''
        try:
            rv = self.pt_r.get()
            gv = self.pt_g.get()
            bv = self.pt_b.get()
        except tk.TclError:
            return
        lvl = self.current_point_idx.get()
        if lvl in self.gray_points:
            self.gray_points[lvl] = [rv, gv, bv]
            keys = sorted(self.gray_points.keys())
            try:
                idx = keys.index(lvl)
                current_sel = self.lb_points.curselection()
                if current_sel and current_sel[0] == idx:
                    self.lb_points.delete(idx)
                    self.lb_points.insert(idx, f"{_('灰阶')} {lvl:4d} | R:{rv:.3f} G:{gv:.3f} B:{bv:.3f}")
                    self.lb_points.selection_set(idx)
            except Exception:
                pass
        self._check_adjusted()

    # === 参数收集与操作 ===

    def _snapshot_params(self):
        '''拍摄当前参数快照（滑块值 + 灰阶点深拷贝）。'''
        return {
            'gains': (self.r_gain.get(), self.g_gain.get(), self.b_gain.get()),
            'sats': (self.global_sat.get(), self.r_sat.get(), self.g_sat.get(), self.b_sat.get()),
            'peak_nits': self.peak_nits.get(),
            'min_nits': self.min_nits.get(),
            'max_frame_nits': self.max_frame_nits.get(),
            'gray_points': copy.deepcopy(self.gray_points),
        }

    def _check_adjusted(self):
        '''检测当前参数是否相对初始快照有差异，更新按钮状态。'''
        if not hasattr(self, '_initial_snapshot'):
            return
        current = self._snapshot_params()
        self._adjusted = (current != self._initial_snapshot)
        self._update_action_buttons_color()

    def _update_action_buttons_color(self):
        '''根据 _adjusted 状态更新预览与导出按钮背景色与可用状态。'''
        # 预览按钮：有调整 → 蓝色可点击；无调整 → 灰色禁用
        if hasattr(self, "btn_preview"):
            if self._adjusted:
                self.btn_preview.configure(
                    state="normal",
                    fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER)
            else:
                self.btn_preview.configure(
                    state="disabled",
                    fg_color=COLOR_BTN_IDLE, hover_color=COLOR_BTN_IDLE_HOVER)
        # 导出按钮：有调整 → 绿色可点击；无调整 → 灰色禁用
        if hasattr(self, "btn_save"):
            if self._adjusted:
                self.btn_save.configure(
                    state="normal",
                    fg_color=COLOR_SUCCESS, hover_color=COLOR_SUCCESS_HOVER)
            else:
                self.btn_save.configure(
                    state="disabled",
                    fg_color=COLOR_BTN_IDLE, hover_color=COLOR_BTN_IDLE_HOVER)

    def _collect_params(self):
        '''从 tk.Variable 收集参数为 dict，供 CalibrationSession 使用。'''
        return {
            'gains': (self.r_gain.get(), self.g_gain.get(), self.b_gain.get()),
            'sats': (self.global_sat.get(), self.r_sat.get(), self.g_sat.get(), self.b_sat.get()),
            'peak_nits': self.peak_nits.get(),
            'min_nits': self.min_nits.get(),
            'max_frame_nits': self.max_frame_nits.get(),
            'gray_points': self.gray_points,
        }

    def _on_apply(self):
        '''生成并预览。'''
        params = self._collect_params()
        monitor_key = self.monitor_var.get()
        return self.session.apply(params, monitor_key)

    def _on_cancel(self):
        '''取消预览。'''
        monitor_key = self.monitor_var.get()
        self.session.cancel(monitor_key)

    def _on_save(self):
        '''导出 ICC 配置文件。'''
        path = filedialog.asksaveasfilename(
            title=_("导出 ICC 文件"), defaultextension=".icc",
            filetypes=[("ICC Profile", "*.icc")]
        )
        if path:
            params = self._collect_params()
            monitor_key = self.monitor_var.get()
            if self.session.save(path, params, monitor_key, self.icc_set_var.get()):
                # 提示文案根据是否勾选「应用为默认」二选一
                msg = _("ICC 已导出并应用为默认配置文件") if self.icc_set_var.get() else _("ICC 已导出")
                messagebox.showinfo(_("成功"), msg)
                # 保存后重置预览按钮状态（save 内部已 clean_preview）
                if self._previewing:
                    self._previewing = False
                    self._set_cancel_preview_active(False)
            else:
                messagebox.showerror(_("错误"), _("保存 ICC 文件失败，请查看日志"))

    def _on_github_click(self):
        '''点击 GitHub 图标按钮，在默认浏览器打开项目仓库。'''
        webbrowser.open("https://github.com/fxzfdazy/VisuMatch_HDR")

    # === 显示器/语言切换 ===

    def _update_sidebar_texts(self):
        '''语言切换后原地更新侧边栏中需翻译的控件文本（不重建控件）。'''
        if hasattr(self, "_sidebar_detected_label"):
            self._sidebar_detected_label.configure(text=_("已检测显示器"))
        if hasattr(self, "chk_default"):
            self.chk_default.configure(text=_("应用为默认色彩配置文件"))
        if hasattr(self, "btn_save"):
            self.btn_save.configure(text=_("导出配置"))
        if hasattr(self, "btn_preview"):
            self.btn_preview.configure(text=_("预览"))
        if hasattr(self, "btn_cancel_preview"):
            self.btn_cancel_preview.configure(text=_("取消预览"))

    def _on_lang_changed(self, value=None):
        '''语言切换后仅重建右侧主区域，保留侧边栏。'''
        new_lang = self.lang_var.get()
        if new_lang == get_lang():
            return
        set_lang(new_lang)

        # 若处于预览态，先取消预览
        if self._previewing:
            monitor_key = self.monitor_var.get()
            self.session.clean_preview(monitor_key)
            self._previewing = False

        # 若处于冻结态，先解冻以清理侧边栏按钮绑定与旧遮罩
        if self._ui_frozen:
            self._unfreeze_ui()
        elif hasattr(self, "freeze_overlay"):
            # 非冻结态也防御性清理可能残留的遮罩
            self.freeze_overlay.hide()

        # 仅销毁主区域，保留侧边栏
        if hasattr(self, "main_frame"):
            self.main_frame.destroy()

        self._slider_rows = []

        # 重建主区域（含新 freeze_overlay）
        self._build_main_area()

        # 原地更新侧边栏文本
        self._update_sidebar_texts()

        # 恢复 SDR/HDR 冻结状态
        self._apply_ui_state()

        # 恢复按钮颜色状态
        self._update_action_buttons_color()
        if self._previewing:
            self._set_cancel_preview_active(True)

    # === SDR 冻结/解冻 ===

    def _apply_ui_state(self):
        '''根据当前选中显示器的 HDR 状态决定冻结或解冻。'''
        monitor_key = self.monitor_var.get()
        info = self.dm.displays.get(monitor_key)
        if not info or info.get("color_work_status") != "hdr":
            self._freeze_ui()
        else:
            self._unfreeze_ui()

    def _freeze_ui(self):
        '''SDR 下显示半透明遮罩覆盖右侧 + 拦截侧边栏按钮点击（保持原色可见）。'''
        if self._ui_frozen:
            return
        self._ui_frozen = True

        # 显示半透明遮罩（覆盖整个右侧 main 区域，拦截所有交互）
        if hasattr(self, "freeze_overlay"):
            self.freeze_overlay.show()

        # 侧边栏按钮：保持原色可见，用点击拦截代替 disabled
        # 绑定 Button-1 返回 "break" 阻止 command 触发
        for attr in ["btn_add", "btn_remove", "btn_preview", "btn_cancel_preview", "btn_save"]:
            if hasattr(self, attr):
                widget = getattr(self, attr)
                widget.bind("<Button-1>", lambda e: "break", add="+")
                widget.bind("<Return>", lambda e: "break", add="+")
                widget.bind("<space>", lambda e: "break", add="+")
                widget.configure(cursor="arrow")  # 鼠标指针变默认箭头表示不可点击

        # 复选框用 disabled（CTkCheckBox disabled 视觉清晰，不会"消失"）
        if hasattr(self, "chk_default"):
            self.chk_default.configure(state="disabled")

    def _unfreeze_ui(self):
        '''HDR 下隐藏遮罩，恢复侧边栏按钮点击。'''
        if not self._ui_frozen:
            return
        self._ui_frozen = False

        # 隐藏遮罩
        if hasattr(self, "freeze_overlay"):
            self.freeze_overlay.hide()

        # 解除侧边栏按钮点击拦截
        for attr in ["btn_add", "btn_remove", "btn_preview", "btn_cancel_preview", "btn_save"]:
            if hasattr(self, attr):
                widget = getattr(self, attr)
                widget.unbind("<Button-1>")
                widget.unbind("<Return>")
                widget.unbind("<space>")
                widget.configure(cursor="hand2")  # 恢复手型指针

        # 恢复复选框
        if hasattr(self, "chk_default"):
            self.chk_default.configure(state="normal")

        # 恢复预览/导出按钮的可用状态（根据是否调整过）
        self._update_action_buttons_color()
        # 恢复取消预览按钮状态（根据预览态）
        if hasattr(self, "btn_cancel_preview"):
            self._set_cancel_preview_active(self._previewing)

    def _on_close(self):
        '''关闭窗口时取消预览。'''
        monitor_key = self.monitor_var.get()
        try:
            self.session.cancel(monitor_key)
        except Exception:
            pass
        self.destroy()
