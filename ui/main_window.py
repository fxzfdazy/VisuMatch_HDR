# VisuMatch HDR 主窗口模块

import os
import sys
import copy
import ctypes
import subprocess
import webbrowser
import tkinter as tk
from tkinter import messagebox, filedialog
from PIL import Image

import customtkinter as ctk

from ui.i18n import _, set_lang, get_lang
from ui.theme import (
    UI_FONT, UI_FONT_BOLD, UI_FONT_SMALL, UI_FONT_SMALL_BOLD,
    UI_FONT_TITLE, UI_FONT_HEADER, UI_FONT_MONO,
    UI_FONT_SIDEBAR_TITLE, UI_FONT_BADGE, UI_FONT_MODULE_TITLE,
    WINDOW_SIZE, WINDOW_MIN_W, WINDOW_MIN_H, SIDEBAR_WIDTH,
    COLOR_WINDOW_BG, COLOR_SIDEBAR_BG, COLOR_CARD_BG, COLOR_INPUT_BG,
    COLOR_HOVER, COLOR_BORDER, COLOR_BORDER_STRONG, COLOR_SEG_BG, COLOR_SEG_HOVER,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_ACCENT, COLOR_ACCENT_HOVER,
    COLOR_NEUTRAL_SLIDER, COLOR_NEUTRAL_SLIDER_HOVER,
    COLOR_CHANNEL_R, COLOR_CHANNEL_R_HOVER,
    COLOR_CHANNEL_G, COLOR_CHANNEL_G_HOVER,
    COLOR_CHANNEL_B, COLOR_CHANNEL_B_HOVER,
    COLOR_PREVIEW_ACTIVE, COLOR_PREVIEW_HOVER,
    COLOR_SUCCESS, COLOR_SUCCESS_HOVER,
    COLOR_BTN_IDLE, COLOR_BTN_IDLE_HOVER, COLOR_BTN_IDLE_TEXT,
    COLOR_AMBER,
    COLOR_BADGE_HDR_BG, COLOR_BADGE_HDR_TEXT,
    COLOR_BADGE_SDR_BG, COLOR_BADGE_SDR_TEXT,
    APP_VERSION,
)
from ui.components import (
    SliderRow, LuminanceInputItem, SectionCard, DisplayItem, CurveView,
)
from core.display_manager import DisplayManager
from core.calibration import CalibrationSession
from core.color_math import generate_pq_lut, pq_decode
from core.icc_rw import ICCProfile


DEFAULT_GRAY_POINTS = {0: [1.0, 1.0, 1.0], 1023: [1.0, 1.0, 1.0]}

DEFAULTS = {
    "r_gain": 1.0,
    "g_gain": 1.0,
    "b_gain": 1.0,
    "global_sat": 1.0,
    "r_sat": 1.0,
    "g_sat": 1.0,
    "b_sat": 1.0,
    "min_nits": 0.005,
    "peak_nits": 600.0,
    "max_frame_nits": 400.0,
}

THEME_MODES = ("System", "Light", "Dark")


def _fmt_nit(nits):
    if nits < 1.0:
        return f"{nits:.3f}"
    if nits < 100.0:
        return f"{nits:.1f}"
    return f"{round(nits)}"


class MainWindow(ctk.CTk):
    """VisuMatch HDR 主窗口：左侧边栏 + 右侧三层通栏校准区。"""

    def __init__(self):
        super().__init__()
        self._set_dpi_awareness()

        # 初始化业务层
        self.dm = DisplayManager()
        self._init_base_icc()
        self.session = CalibrationSession(self.dm, self.icc_handle, self.MHC2)

        # 窗口基础设置（不启用 -topmost）
        self.title(_("VisuMatch HDR"))
        self.geometry(WINDOW_SIZE)
        self.minsize(WINDOW_MIN_W, WINDOW_MIN_H)
        self._apply_window_icon()

        # 状态标志
        self._previewing = False
        self._dirty = False
        self._adjusted = False
        self._adding_point = False
        self._toast_text = None
        self._toast_folder = None
        self._toast_after_id = None
        self._theme_mode = "System"
        self._display_items = []
        self._pt_slider_rows = []
        self._suppress_change = False

        # 构建 UI
        self._init_variables()
        if not self.dm.displays:
            messagebox.showwarning(_("警告"), _("请先选择显示器"))
            self.destroy()
            return

        self._build_layout()
        self._refresh_ui()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _apply_window_icon(self):
        """设置窗口标题栏与任务栏图标（延时覆写 CTk 默认延时设置的图标）。"""
        ico_path = os.path.join(self._base_dir, "data", "app_icon.ico")
        if not os.path.exists(ico_path):
            return
        def _set():
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass
        _set()
        self.after(250, _set)

    def _set_dpi_awareness(self):
        """设置 Windows 进程 DPI 感知。"""
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    def _init_base_icc(self):
        """加载基础 ICC 模板并初始化 MHC2。"""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        base_dir = getattr(sys, "_MEIPASS", project_root)
        self._base_dir = base_dir
        self.icc_handle = ICCProfile(os.path.join(base_dir, "data", "hdr_empty.icc"))
        self.icc_data = self.icc_handle.read_all()
        self.MHC2 = copy.deepcopy(self.icc_data["MHC2"])
        if self.MHC2["red_lut"] == [0, 1]:
            self.MHC2["red_lut"] = generate_pq_lut().tolist()
            self.MHC2["green_lut"] = generate_pq_lut().tolist()
            self.MHC2["blue_lut"] = generate_pq_lut().tolist()
            self.MHC2["entry_count"] = len(self.MHC2["red_lut"])

    def _init_variables(self):
        """初始化 13 个校准参数变量、灰阶开关与快照。"""
        self.r_gain = tk.DoubleVar(value=DEFAULTS["r_gain"])
        self.g_gain = tk.DoubleVar(value=DEFAULTS["g_gain"])
        self.b_gain = tk.DoubleVar(value=DEFAULTS["b_gain"])

        self.global_sat = tk.DoubleVar(value=DEFAULTS["global_sat"])
        self.r_sat = tk.DoubleVar(value=DEFAULTS["r_sat"])
        self.g_sat = tk.DoubleVar(value=DEFAULTS["g_sat"])
        self.b_sat = tk.DoubleVar(value=DEFAULTS["b_sat"])

        self.min_nits = tk.DoubleVar(value=DEFAULTS["min_nits"])
        self.peak_nits = tk.DoubleVar(value=DEFAULTS["peak_nits"])
        self.max_frame_nits = tk.DoubleVar(value=DEFAULTS["max_frame_nits"])

        # 灰阶曲线（默认停用并锁定；保留 0 与 1023 端点）
        self.gray_enabled_var = tk.BooleanVar(value=False)
        self.gray_points = copy.deepcopy(DEFAULT_GRAY_POINTS)
        self.current_point_idx = tk.IntVar(value=1023)
        self.pt_r = tk.DoubleVar(value=1.0)
        self.pt_g = tk.DoubleVar(value=1.0)
        self.pt_b = tk.DoubleVar(value=1.0)

        monitor_keys = sorted(self.dm.displays.keys())
        self.monitor_var = tk.StringVar(value=monitor_keys[0] if monitor_keys else "")
        self.icc_set_var = tk.BooleanVar(value=True)

        self._initial_snapshot = self._snapshot_params()

        # 10 个全局参数 + 3 个选中点参数 + 灰阶开关变化均触发状态刷新
        for var in (
            self.r_gain, self.g_gain, self.b_gain,
            self.global_sat, self.r_sat, self.g_sat, self.b_sat,
            self.min_nits, self.peak_nits, self.max_frame_nits,
        ):
            var.trace_add("write", lambda *_a: self._on_param_changed())

        for var in (self.pt_r, self.pt_g, self.pt_b):
            var.trace_add("write", self._on_point_slider_change)

    # =========================================================================
    # 布局构建
    # =========================================================================

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0, minsize=SIDEBAR_WIDTH)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(
            self, width=SIDEBAR_WIDTH, corner_radius=0, fg_color=COLOR_SIDEBAR_BG
        )
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.pack_propagate(False)
        self.sidebar_frame = sidebar

        # 右侧 1px 分隔线
        ctk.CTkFrame(sidebar, width=1, fg_color=COLOR_BORDER).pack(side="right", fill="y")

        body = ctk.CTkFrame(sidebar, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=12, pady=14)

        # 品牌头
        brand = ctk.CTkFrame(body, fg_color="transparent")
        brand.pack(fill="x", padx=2)

        icon_png_path = os.path.join(self._base_dir, "data", "app_icon.png")
        if os.path.exists(icon_png_path):
            app_img = ctk.CTkImage(
                light_image=Image.open(icon_png_path),
                dark_image=Image.open(icon_png_path),
                size=(36, 36),
            )
            self._brand_icon_label = ctk.CTkLabel(brand, text="", image=app_img)
            self._brand_icon_label.pack(side="left")
        else:
            logo_box = ctk.CTkFrame(
                brand, width=34, height=34, corner_radius=8, fg_color=COLOR_ACCENT
            )
            logo_box.pack(side="left")
            logo_box.pack_propagate(False)
            ctk.CTkLabel(
                logo_box, text="V", font=("Microsoft YaHei UI", 16, "bold"), text_color="#FFFFFF"
            ).pack(expand=True)

        title_col = ctk.CTkFrame(brand, fg_color="transparent")
        title_col.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(
            title_col, text="VisuMatch HDR", font=UI_FONT_TITLE,
            text_color=COLOR_TEXT_PRIMARY, anchor="w"
        ).pack(anchor="w")
        self._sidebar_subtitle = ctk.CTkLabel(
            title_col, text=f"{_('HDR 目视校色')} · {APP_VERSION}",
            font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY, anchor="w"
        )
        self._sidebar_subtitle.pack(anchor="w")

        # 品牌头下方分隔线
        ctk.CTkFrame(body, height=1, fg_color=COLOR_BORDER).pack(fill="x", pady=(14, 12))

        # 显示器标题行（带计数与刷新按钮）
        disp_hdr = ctk.CTkFrame(body, fg_color="transparent")
        disp_hdr.pack(fill="x", padx=2, pady=(0, 6))
        self._sidebar_disp_label = ctk.CTkLabel(
            disp_hdr, text=_("显示器"), font=UI_FONT_SIDEBAR_TITLE,
            text_color=COLOR_TEXT_SECONDARY
        )
        self._sidebar_disp_label.pack(side="left")

        ctk.CTkButton(
            disp_hdr,
            text="↻",
            command=self._on_redetect_displays,
            font=("Microsoft YaHei UI", 13),
            width=24,
            height=22,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLOR_HOVER,
            text_color=COLOR_TEXT_SECONDARY,
            cursor="hand2",
        ).pack(side="right")

        self._sidebar_disp_count = ctk.CTkLabel(
            disp_hdr, text="", font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY
        )
        self._sidebar_disp_count.pack(side="right", padx=(0, 4))

        # 显示器列表容器
        self.display_list_frame = ctk.CTkFrame(body, fg_color="transparent")
        self.display_list_frame.pack(fill="both", expand=True)
        self._populate_display_list()

        # 底部设置区分隔线
        ctk.CTkFrame(body, height=1, fg_color=COLOR_BORDER).pack(fill="x", pady=(8, 10))

        # 底部：主题切换（白底/深灰抬升胶囊风格，浅/深模式文字对比度均清晰）
        self._sidebar_theme_label = ctk.CTkLabel(
            body, text=_("主题"), font=UI_FONT_SIDEBAR_TITLE,
            text_color=COLOR_TEXT_SECONDARY, anchor="w"
        )
        self._sidebar_theme_label.pack(fill="x", padx=2, pady=(0, 4))

        seg_selected = ("#FFFFFF", "#424242")
        seg_selected_hover = ("#F8F8F8", "#4D4D4D")
        self.theme_seg = ctk.CTkSegmentedButton(
            body,
            values=self._theme_seg_values(),
            command=self._on_theme_seg_change,
            font=UI_FONT_SMALL_BOLD,
            height=30,
            corner_radius=7,
            fg_color=COLOR_SEG_BG,
            unselected_color=COLOR_SEG_BG,
            unselected_hover_color=COLOR_SEG_HOVER,
            selected_color=seg_selected,
            selected_hover_color=seg_selected_hover,
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.theme_seg.pack(fill="x", pady=(0, 10))
        self.theme_seg.set(self._theme_label_for_mode(self._theme_mode))

        # 底部：Language 切换
        ctk.CTkLabel(
            body, text="Language", font=UI_FONT_SIDEBAR_TITLE,
            text_color=COLOR_TEXT_SECONDARY, anchor="w"
        ).pack(fill="x", padx=2, pady=(0, 4))

        self.lang_seg = ctk.CTkSegmentedButton(
            body,
            values=["中文", "English"],
            command=self._on_lang_seg_change,
            font=UI_FONT_SMALL_BOLD,
            height=30,
            corner_radius=7,
            fg_color=COLOR_SEG_BG,
            unselected_color=COLOR_SEG_BG,
            unselected_hover_color=COLOR_SEG_HOVER,
            selected_color=seg_selected,
            selected_hover_color=seg_selected_hover,
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.lang_seg.pack(fill="x", pady=(0, 10))
        self.lang_seg.set("中文" if get_lang() == "zh" else "English")

        # 底部：GitHub 链接（无开源协议文字）
        gh_black = os.path.join(self._base_dir, "data", "GitHub_Invertocat_Black_Clearspace.png")
        gh_white = os.path.join(self._base_dir, "data", "GitHub_Invertocat_White_Clearspace.png")
        gh_img = ctk.CTkImage(
            light_image=Image.open(gh_black),
            dark_image=Image.open(gh_white),
            size=(16, 16),
        )
        self.btn_github = ctk.CTkButton(
            body,
            text="GitHub",
            image=gh_img,
            compound="left",
            command=self._on_github_click,
            font=UI_FONT_SMALL,
            height=26,
            fg_color="transparent",
            hover_color=COLOR_HOVER,
            text_color=COLOR_TEXT_SECONDARY,
            anchor="w",
            cursor="hand2",
        )
        self.btn_github.pack(fill="x")

    def _format_display_note(self, info, idx):
        rect = info.get("monitor_rect")
        res_str = ""
        is_primary = False
        if isinstance(rect, dict):
            w = rect.get("right", 0) - rect.get("left", 0)
            h = rect.get("bottom", 0) - rect.get("top", 0)
            is_primary = rect.get("left", 0) == 0 and rect.get("top", 0) == 0
            if w > 0 and h > 0:
                res_str = f"{w}×{h}"
        elif isinstance(rect, (tuple, list)) and len(rect) >= 4:
            w = rect[2] - rect[0]
            h = rect[3] - rect[1]
            is_primary = rect[0] == 0 and rect[1] == 0
            if w > 0 and h > 0:
                res_str = f"{w}×{h}"
        base = _("主显示器") if is_primary else _("显示器 {n}").format(n=idx)
        return f"{res_str} · {base}" if res_str else base

    def _populate_display_list(self):
        for w in self.display_list_frame.winfo_children():
            w.destroy()
        self._display_items = []

        monitor_keys = sorted(self.dm.displays.keys())
        self._sidebar_disp_count.configure(text=str(len(monitor_keys)))

        for idx, key in enumerate(monitor_keys, start=1):
            info = self.dm.displays.get(key, {})
            friendly = info.get("target", {}).get("friendly_name", key)
            short_name = friendly if len(friendly) <= 18 else friendly[:16] + "…"
            status = info.get("color_work_status", "sdr")
            note = self._format_display_note(info, idx)

            item = DisplayItem(
                self.display_list_frame,
                display_name=short_name,
                status=status,
                note_text=note,
                on_click=lambda k=key: self._on_display_select(k),
            )
            item.pack(fill="x", pady=2)
            self._display_items.append({"key": key, "item": item, "index": idx})

        # 保持已有选中项，若失效则回退第一项
        if self.monitor_var.get() not in self.dm.displays:
            self.monitor_var.set(monitor_keys[0] if monitor_keys else "")

    def _build_main_area(self):
        main = ctk.CTkFrame(self, fg_color=COLOR_WINDOW_BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        self.main_frame = main

        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        # === 顶部状态栏 ===
        top_bar = ctk.CTkFrame(main, height=54, corner_radius=0, fg_color=COLOR_WINDOW_BG)
        top_bar.grid(row=0, column=0, sticky="ew")
        top_bar.grid_propagate(False)

        top_inner = ctk.CTkFrame(top_bar, fg_color="transparent")
        top_inner.pack(fill="both", expand=True, padx=16)

        left_info = ctk.CTkFrame(top_inner, fg_color="transparent")
        left_info.pack(side="left", fill="y")

        self.hdr_name_label = ctk.CTkLabel(
            left_info, text="", font=UI_FONT_HEADER, text_color=COLOR_TEXT_PRIMARY
        )
        self.hdr_name_label.pack(side="left", pady=12)

        self.hdr_badge_label = ctk.CTkLabel(
            left_info, text="HDR", font=UI_FONT_BADGE, corner_radius=8, padx=8, pady=2
        )
        self.hdr_badge_label.pack(side="left", padx=(10, 8), pady=12)

        self.hdr_note_label = ctk.CTkLabel(
            left_info, text="", font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY
        )
        self.hdr_note_label.pack(side="left", pady=12)

        right_info = ctk.CTkFrame(top_inner, fg_color="transparent")
        right_info.pack(side="right", fill="y")

        self.btn_reset_all = ctk.CTkButton(
            right_info,
            text=_("↺ 全部重置"),
            command=self._on_reset_all,
            font=UI_FONT_SMALL,
            height=26,
            width=82,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLOR_HOVER,
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.btn_reset_all.pack(side="right", pady=13)

        self.state_pill_label = ctk.CTkLabel(
            right_info,
            text="",
            font=UI_FONT_SMALL_BOLD,
            corner_radius=10,
            fg_color=COLOR_INPUT_BG,
            text_color=COLOR_TEXT_SECONDARY,
            padx=10,
            pady=3,
        )
        self.state_pill_label.pack(side="right", padx=(0, 8), pady=13)

        ctk.CTkFrame(top_bar, height=1, fg_color=COLOR_BORDER).pack(side="bottom", fill="x")

        # === 中央内容容器（切换 HDR 校准区 / SDR 引导卡片）===
        self.center_container = ctk.CTkFrame(main, fg_color="transparent")
        self.center_container.grid(row=1, column=0, sticky="nsew")
        self.center_container.grid_columnconfigure(0, weight=1)
        self.center_container.grid_rowconfigure(0, weight=1)

        self._build_hdr_content()
        self._build_sdr_pane()

        # === 底部操作栏 ===
        bottom_bar = ctk.CTkFrame(main, height=62, corner_radius=0, fg_color=COLOR_SIDEBAR_BG)
        bottom_bar.grid(row=2, column=0, sticky="ew")
        bottom_bar.grid_propagate(False)

        ctk.CTkFrame(bottom_bar, height=1, fg_color=COLOR_BORDER).pack(side="top", fill="x")

        bot_inner = ctk.CTkFrame(bottom_bar, fg_color="transparent")
        bot_inner.pack(fill="both", expand=True, padx=16)

        # 左侧状态说明与行内提示
        status_box = ctk.CTkFrame(bot_inner, fg_color="transparent")
        status_box.pack(side="left", fill="both", expand=True)

        self.status_icon_label = ctk.CTkLabel(
            status_box, text="ⓘ", font=UI_FONT_BOLD, text_color=COLOR_TEXT_SECONDARY
        )
        self.status_icon_label.pack(side="left", padx=(0, 6))

        self.status_text_label = ctk.CTkLabel(
            status_box, text="", font=UI_FONT_SMALL,
            text_color=COLOR_TEXT_SECONDARY, anchor="w"
        )
        self.status_text_label.pack(side="left")

        self.btn_open_folder = ctk.CTkButton(
            status_box,
            text=_("打开所在文件夹"),
            command=self._on_open_export_folder,
            font=UI_FONT_SMALL_BOLD,
            height=24,
            width=96,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLOR_HOVER,
            text_color=COLOR_ACCENT,
        )

        # 右侧复选框与三态操作按钮
        actions_box = ctk.CTkFrame(bot_inner, fg_color="transparent")
        actions_box.pack(side="right")

        self.chk_default = ctk.CTkCheckBox(
            actions_box,
            text=_("导出后设为系统默认"),
            variable=self.icc_set_var,
            font=UI_FONT_SMALL,
            checkbox_width=16,
            checkbox_height=16,
            corner_radius=4,
        )
        self.chk_default.pack(side="left", padx=(0, 12))

        self.btn_cancel_preview = ctk.CTkButton(
            actions_box,
            text=_("取消预览"),
            command=self._on_cancel_preview,
            state="disabled",
            font=UI_FONT_BOLD,
            height=34,
            width=94,
            corner_radius=6,
            fg_color=COLOR_BTN_IDLE,
            hover_color=COLOR_BTN_IDLE_HOVER,
            text_color="#FFFFFF",
            text_color_disabled=COLOR_BTN_IDLE_TEXT,
        )
        self.btn_cancel_preview.pack(side="left", padx=(0, 8))

        self.btn_preview = ctk.CTkButton(
            actions_box,
            text=_("预览"),
            command=self._on_preview,
            state="disabled",
            font=UI_FONT_BOLD,
            height=34,
            width=86,
            corner_radius=6,
            fg_color=COLOR_BTN_IDLE,
            hover_color=COLOR_BTN_IDLE_HOVER,
            text_color="#FFFFFF",
            text_color_disabled=COLOR_BTN_IDLE_TEXT,
        )
        self.btn_preview.pack(side="left", padx=(0, 8))

        self.btn_save = ctk.CTkButton(
            actions_box,
            text=_("导出 ICC…"),
            command=self._on_save,
            state="disabled",
            font=UI_FONT_BOLD,
            height=34,
            width=100,
            corner_radius=6,
            fg_color=COLOR_BTN_IDLE,
            hover_color=COLOR_BTN_IDLE_HOVER,
            text_color="#FFFFFF",
            text_color_disabled=COLOR_BTN_IDLE_TEXT,
        )
        self.btn_save.pack(side="left")

    def _build_hdr_content(self):
        hdr = ctk.CTkFrame(self.center_container, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        hdr.grid_columnconfigure(0, weight=1, uniform="col")
        hdr.grid_columnconfigure(1, weight=1, uniform="col")
        hdr.grid_rowconfigure(2, weight=1)
        self.hdr_content = hdr

        # --- Row 0 (通栏): 亮度信息（3 输入框）---
        card_lum = SectionCard(
            hdr, _("亮度信息"), _("HDR 亮度元数据，按显示器规格填写（0–10000 nit）")
        )
        card_lum.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        self.lum_warn_label = ctk.CTkLabel(
            card_lum.header_right, text="", font=UI_FONT_SMALL, text_color=COLOR_AMBER
        )
        self.lum_warn_label.pack(side="left", padx=(0, 6))

        self.btn_reset_lum = ctk.CTkButton(
            card_lum.header_right, text=_("重置"), command=self._reset_lum,
            font=UI_FONT_SMALL, height=22, width=44, corner_radius=6,
            fg_color="transparent", hover_color=COLOR_HOVER, text_color=COLOR_TEXT_SECONDARY
        )
        self.btn_reset_lum.pack(side="left")

        lum_grid = ctk.CTkFrame(card_lum.content, fg_color="transparent")
        lum_grid.pack(fill="x", pady=(2, 0))
        for i in range(3):
            lum_grid.grid_columnconfigure(i, weight=1, uniform="lum")

        self.lum_min_item = LuminanceInputItem(
            lum_grid, _("最低亮度"), _("黑位"), self.min_nits,
            default_value=DEFAULTS["min_nits"], decimals=4
        )
        self.lum_min_item.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.lum_peak_item = LuminanceInputItem(
            lum_grid, _("峰值亮度"), _("10% 窗口"), self.peak_nits,
            default_value=DEFAULTS["peak_nits"], decimals=0
        )
        self.lum_peak_item.grid(row=0, column=1, sticky="ew", padx=6)

        self.lum_ff_item = LuminanceInputItem(
            lum_grid, _("全屏亮度"), _("100% 窗口"), self.max_frame_nits,
            default_value=DEFAULTS["max_frame_nits"], decimals=0
        )
        self.lum_ff_item.grid(row=0, column=2, sticky="ew", padx=(6, 0))

        # --- Row 1 Col 0: 白平衡 ---
        card_wb = SectionCard(hdr, _("白平衡"), _("建议对照手机/平板白场"))
        card_wb.grid(row=1, column=0, sticky="nsew", padx=(0, 6), pady=(0, 10))

        self.btn_reset_wb = ctk.CTkButton(
            card_wb.header_right, text=_("重置"), command=self._reset_wb,
            font=UI_FONT_SMALL, height=22, width=44, corner_radius=6,
            fg_color="transparent", hover_color=COLOR_HOVER, text_color=COLOR_TEXT_SECONDARY
        )
        self.btn_reset_wb.pack(side="right")

        SliderRow(
            card_wb.content, _("R 红色"), self.r_gain, 0.5, 1.5, 0.01,
            default_value=DEFAULTS["r_gain"], decimals=2,
            color=COLOR_CHANNEL_R, hover_color=COLOR_CHANNEL_R_HOVER
        ).pack(fill="x", pady=2)
        SliderRow(
            card_wb.content, _("G 绿色"), self.g_gain, 0.5, 1.5, 0.01,
            default_value=DEFAULTS["g_gain"], decimals=2,
            color=COLOR_CHANNEL_G, hover_color=COLOR_CHANNEL_G_HOVER
        ).pack(fill="x", pady=2)
        SliderRow(
            card_wb.content, _("B 蓝色"), self.b_gain, 0.5, 1.5, 0.01,
            default_value=DEFAULTS["b_gain"], decimals=2,
            color=COLOR_CHANNEL_B, hover_color=COLOR_CHANNEL_B_HOVER
        ).pack(fill="x", pady=2)

        # 底部提示（视觉平衡右栏 4 行高度）
        wb_footer = ctk.CTkFrame(card_wb.content, fg_color="transparent")
        wb_footer.pack(side="bottom", fill="x", pady=(6, 0))
        ctk.CTkFrame(wb_footer, height=1, fg_color=COLOR_BORDER).pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(
            wb_footer, text=_("提示：双击任意参数标签可恢复默认值"),
            font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY, anchor="w"
        ).pack(anchor="w")

        # --- Row 1 Col 1: 饱和度 ---
        card_sat = SectionCard(hdr, _("饱和度"), _("显示器过饱和时再调"))
        card_sat.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=(0, 10))

        self.btn_reset_sat = ctk.CTkButton(
            card_sat.header_right, text=_("重置"), command=self._reset_sat,
            font=UI_FONT_SMALL, height=22, width=44, corner_radius=6,
            fg_color="transparent", hover_color=COLOR_HOVER, text_color=COLOR_TEXT_SECONDARY
        )
        self.btn_reset_sat.pack(side="right")

        SliderRow(
            card_sat.content, _("全局"), self.global_sat, 0.5, 1.2, 0.01,
            default_value=DEFAULTS["global_sat"], decimals=2,
            color=COLOR_NEUTRAL_SLIDER, hover_color=COLOR_NEUTRAL_SLIDER_HOVER
        ).pack(fill="x", pady=2)

        ctk.CTkFrame(card_sat.content, height=1, fg_color=COLOR_BORDER).pack(fill="x", pady=4)

        SliderRow(
            card_sat.content, _("R 红色"), self.r_sat, 0.0, 1.5, 0.01,
            default_value=DEFAULTS["r_sat"], decimals=2,
            color=COLOR_CHANNEL_R, hover_color=COLOR_CHANNEL_R_HOVER
        ).pack(fill="x", pady=2)
        SliderRow(
            card_sat.content, _("G 绿色"), self.g_sat, 0.0, 1.5, 0.01,
            default_value=DEFAULTS["g_sat"], decimals=2,
            color=COLOR_CHANNEL_G, hover_color=COLOR_CHANNEL_G_HOVER
        ).pack(fill="x", pady=2)
        SliderRow(
            card_sat.content, _("B 蓝色"), self.b_sat, 0.0, 1.5, 0.01,
            default_value=DEFAULTS["b_sat"], decimals=2,
            color=COLOR_CHANNEL_B, hover_color=COLOR_CHANNEL_B_HOVER
        ).pack(fill="x", pady=2)

        # --- Row 2 (通栏): 灰阶曲线（常驻展开，默认停用锁定）---
        card_gray = SectionCard(
            hdr, _("灰阶曲线"), _("修正各亮度级别的灰平衡，多数显示器无需调整")
        )
        card_gray.grid(row=2, column=0, columnspan=2, sticky="nsew")

        # 标题行徽章：高级 + 状态
        ctk.CTkLabel(
            card_gray.title_row, text=_("高级"), font=UI_FONT_SMALL,
            corner_radius=8, fg_color=COLOR_INPUT_BG, text_color=COLOR_TEXT_SECONDARY,
            padx=7, pady=1
        ).pack(side="left", padx=(8, 0))

        self.gray_state_badge = ctk.CTkLabel(
            card_gray.title_row, text="", font=UI_FONT_SMALL_BOLD,
            corner_radius=8, fg_color=COLOR_INPUT_BG, text_color=COLOR_TEXT_SECONDARY,
            padx=7, pady=1
        )
        self.gray_state_badge.pack(side="left", padx=(6, 0))

        # 右侧：重置曲线 + 启用曲线开关
        self.btn_reset_gray = ctk.CTkButton(
            card_gray.header_right, text=_("重置曲线"), command=self._reset_gray,
            font=UI_FONT_SMALL, height=24, width=68, corner_radius=6,
            fg_color="transparent", hover_color=COLOR_HOVER, text_color=COLOR_TEXT_SECONDARY
        )
        self.btn_reset_gray.pack(side="left", padx=(0, 8))

        self.sw_gray_enable = ctk.CTkSwitch(
            card_gray.header_right,
            text=_("启用曲线"),
            variable=self.gray_enabled_var,
            command=self._on_gray_toggle,
            font=UI_FONT_SMALL,
            switch_width=36,
            switch_height=18,
        )
        self.sw_gray_enable.pack(side="left")

        # 曲线区主体：左图（占 52%+，自适应尺寸）+ 右控制点编辑
        gray_body = ctk.CTkFrame(card_gray.content, fg_color="transparent")
        gray_body.pack(fill="both", expand=True, pady=(2, 0))
        gray_body.grid_columnconfigure(0, weight=11, uniform="gray")
        gray_body.grid_columnconfigure(1, weight=10, uniform="gray")
        gray_body.grid_rowconfigure(0, weight=1)

        self.curve_view = CurveView(gray_body, width=380, height=180)
        self.curve_view.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        right_panel = ctk.CTkFrame(gray_body, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew")

        # 控制点芯片栏
        self.chips_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        self.chips_frame.pack(fill="x")

        ctk.CTkFrame(right_panel, height=1, fg_color=COLOR_BORDER).pack(fill="x", pady=(8, 6))

        # 选中点标题行
        pt_hdr = ctk.CTkFrame(right_panel, fg_color="transparent")
        pt_hdr.pack(fill="x", pady=(0, 4))

        self.pt_title_label = ctk.CTkLabel(
            pt_hdr, text="", font=UI_FONT_BOLD, text_color=COLOR_TEXT_PRIMARY
        )
        self.pt_title_label.pack(side="left")

        self.pt_nit_label = ctk.CTkLabel(
            pt_hdr, text="", font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY
        )
        self.pt_nit_label.pack(side="left", padx=(8, 0))

        self.btn_pt_del = ctk.CTkButton(
            pt_hdr, text=_("删除此点"), command=self._on_delete_point,
            font=UI_FONT_SMALL, height=22, width=76, corner_radius=6,
            fg_color="transparent", hover_color=COLOR_HOVER, text_color=COLOR_CHANNEL_R,
            text_color_disabled=COLOR_BTN_IDLE_TEXT
        )
        self.btn_pt_del.pack(side="right")

        # 选中点 R/G/B 滑块
        self._pt_slider_rows = []
        for label_key, var, col, hcol in (
            ("R 红色", self.pt_r, COLOR_CHANNEL_R, COLOR_CHANNEL_R_HOVER),
            ("G 绿色", self.pt_g, COLOR_CHANNEL_G, COLOR_CHANNEL_G_HOVER),
            ("B 蓝色", self.pt_b, COLOR_CHANNEL_B, COLOR_CHANNEL_B_HOVER),
        ):
            row = SliderRow(
                right_panel, _(label_key), var, 0.8, 1.2, 0.001,
                default_value=1.0, decimals=3, color=col, hover_color=hcol,
                label_width=52, entry_width=66
            )
            row.pack(fill="x", pady=2)
            self._pt_slider_rows.append(row)

        self._sync_point_selection(self.current_point_idx.get())

    def _build_sdr_pane(self):
        sdr = ctk.CTkFrame(self.center_container, fg_color="transparent")
        self.sdr_pane = sdr

        card = ctk.CTkFrame(
            sdr, width=460, corner_radius=12, border_width=1,
            fg_color=COLOR_CARD_BG, border_color=COLOR_BORDER
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=32, pady=28)

        badge = ctk.CTkFrame(
            inner, width=56, height=56, corner_radius=14,
            fg_color=COLOR_INPUT_BG, border_width=1, border_color=COLOR_BORDER
        )
        badge.pack(pady=(0, 14))
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge, text="SDR", font=("Microsoft YaHei UI", 16, "bold"),
            text_color=COLOR_TEXT_SECONDARY
        ).pack(expand=True)

        ctk.CTkLabel(
            inner, text=_("此显示器未开启 HDR"), font=UI_FONT_HEADER,
            text_color=COLOR_TEXT_PRIMARY
        ).pack()

        ctk.CTkLabel(
            inner,
            text=_("VisuMatch 通过 Windows HDR 色彩管理（MHC2）工作。\n请在系统设置中为该显示器打开「使用 HDR」，然后点击重新检测。"),
            font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY,
            justify="center", wraplength=380
        ).pack(pady=(8, 18))

        btn_row = ctk.CTkFrame(inner, fg_color="transparent")
        btn_row.pack()

        ctk.CTkButton(
            btn_row,
            text=_("打开 Windows 显示设置"),
            command=self._on_open_display_settings,
            font=UI_FONT_BOLD,
            height=34,
            corner_radius=6,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text=_("重新检测"),
            command=self._on_redetect_displays,
            font=UI_FONT_BOLD,
            height=34,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLOR_HOVER,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
        ).pack(side="left")

    # =========================================================================
    # 主题与语言切换
    # =========================================================================

    def _theme_seg_values(self):
        return [_("自动"), _("浅色"), _("深色")]

    def _theme_label_for_mode(self, mode):
        mapping = {"System": _("自动"), "Light": _("浅色"), "Dark": _("深色")}
        return mapping.get(mode, _("自动"))

    def _on_theme_seg_change(self, selected_label):
        reverse = {_("自动"): "System", _("浅色"): "Light", _("深色"): "Dark"}
        mode = reverse.get(selected_label, "System")
        if mode == self._theme_mode:
            return
        self._theme_mode = mode
        ctk.set_appearance_mode(mode)
        self.after(20, self._redraw_curve)

    def _on_lang_seg_change(self, selected_label):
        new_lang = "zh" if selected_label == "中文" else "en"
        if new_lang == get_lang():
            return
        set_lang(new_lang)

        # 语言切换前清理预览，避免状态不同步
        if self._previewing:
            self.session.clean_preview(self.monitor_var.get())
            self._previewing = False
            self._dirty = False

        self._adding_point = False
        self._clear_toast()

        # 更新侧边栏文案并重建主区域
        self._update_sidebar_texts()
        if hasattr(self, "main_frame"):
            self.main_frame.destroy()
        self._build_main_area()
        self._refresh_ui()

    def _update_sidebar_texts(self):
        self.title(_("VisuMatch HDR"))
        self._sidebar_subtitle.configure(text=f"{_('HDR 目视校色')} · {APP_VERSION}")
        self._sidebar_disp_label.configure(text=_("显示器"))
        self._sidebar_theme_label.configure(text=_("主题"))
        self.theme_seg.configure(values=self._theme_seg_values())
        self.theme_seg.set(self._theme_label_for_mode(self._theme_mode))
        for di in self._display_items:
            info = self.dm.displays.get(di["key"], {})
            di["item"].set_note_text(self._format_display_note(info, di["index"]))

    # =========================================================================
    # 显示器切换与重新检测
    # =========================================================================

    def _current_display_info(self):
        return self.dm.displays.get(self.monitor_var.get(), {})

    def _is_current_hdr(self):
        return self._current_display_info().get("color_work_status") == "hdr"

    def _on_display_select(self, key):
        old_key = self.monitor_var.get()
        if key == old_key:
            return
        if self._previewing:
            self.session.cancel(old_key)
            self._previewing = False
            self._dirty = False
            self._show_toast(_("已撤销上一台显示器的预览"))
        self.monitor_var.set(key)
        self._refresh_ui()

    def _on_open_display_settings(self):
        try:
            os.startfile("ms-settings:display")
        except Exception:
            pass

    def _on_redetect_displays(self):
        if self._previewing:
            self.session.cancel(self.monitor_var.get())
            self._previewing = False
            self._dirty = False
        self.dm.load_displays()
        if not self.dm.displays:
            self._show_toast(_("未检测到可用显示器"))
            return
        self._populate_display_list()
        self._refresh_ui()

    # =========================================================================
    # 灰阶曲线交互
    # =========================================================================

    def _gray_points_modified(self):
        return (
            len(self.gray_points) > 2
            or any(
                abs(v - 1.0) > 1e-9
                for vals in self.gray_points.values()
                for v in vals
            )
        )

    def _effective_gray_points(self):
        """灰阶曲线停用时返回线性恒等端点，确保停用后不参与校准。"""
        if self.gray_enabled_var.get():
            return copy.deepcopy(self.gray_points)
        return copy.deepcopy(DEFAULT_GRAY_POINTS)

    def _on_gray_toggle(self):
        if not self.gray_enabled_var.get():
            self._adding_point = False
        self._on_param_changed()

    def _sync_point_selection(self, level):
        if level not in self.gray_points:
            level = 1023
        self.current_point_idx.set(level)
        vals = self.gray_points[level]
        self._suppress_change = True
        try:
            self.pt_r.set(vals[0])
            self.pt_g.set(vals[1])
            self.pt_b.set(vals[2])
        finally:
            self._suppress_change = False
        self._rebuild_chips()
        self._update_point_header()
        self._redraw_curve()

    def _rebuild_chips(self):
        for w in self.chips_frame.winfo_children():
            w.destroy()

        enabled = self.gray_enabled_var.get()
        sel = self.current_point_idx.get()

        # 多控制点自动换行（每行最多 5 个芯片，避免右侧溢出裁剪）
        max_per_row = 5
        rows = []

        def _get_row(row_idx):
            while len(rows) <= row_idx:
                r = ctk.CTkFrame(self.chips_frame, fg_color="transparent")
                r.pack(fill="x", anchor="w", pady=(0, 3))
                rows.append(r)
            return rows[row_idx]

        levels = sorted(self.gray_points.keys())
        for idx, lvl in enumerate(levels):
            row = _get_row(idx // max_per_row)
            mod = any(abs(v - 1.0) > 1e-9 for v in self.gray_points[lvl])
            label = f"{lvl} •" if mod else str(lvl)
            is_sel = lvl == sel
            btn = ctk.CTkButton(
                row,
                text=label,
                command=lambda k=lvl: self._sync_point_selection(k),
                state="normal" if enabled else "disabled",
                font=UI_FONT_MONO,
                height=24,
                width=50,
                corner_radius=12,
                border_width=1,
                fg_color=(COLOR_ACCENT if is_sel else COLOR_INPUT_BG) if enabled else COLOR_INPUT_BG,
                hover_color=COLOR_ACCENT_HOVER if is_sel else COLOR_HOVER,
                border_color=(COLOR_ACCENT if is_sel else COLOR_BORDER_STRONG) if enabled else COLOR_BORDER,
                text_color=("#FFFFFF" if is_sel else COLOR_TEXT_PRIMARY) if enabled else COLOR_BTN_IDLE_TEXT,
                text_color_disabled=COLOR_BTN_IDLE_TEXT,
            )
            btn.pack(side="left", padx=(0, 5))

        # 添加控制点控件：当前行剩余位置够用则同行，否则自动换行
        tail_row_idx = len(levels) // max_per_row
        if self._adding_point and enabled:
            # 行内输入框较宽，当前行已有 >= 3 个芯片时换到下一行
            if len(levels) % max_per_row >= 3:
                tail_row_idx += 1
            row = _get_row(tail_row_idx)
            self._add_entry = ctk.CTkEntry(
                row,
                placeholder_text=_("输入 1-1022"),
                width=82,
                height=24,
                font=UI_FONT_MONO,
                corner_radius=6,
                border_width=1,
                fg_color=COLOR_CARD_BG,
                border_color=COLOR_BORDER_STRONG,
            )
            self._add_entry.pack(side="left", padx=(0, 4))
            self._add_entry.bind("<Return>", lambda _e: self._confirm_add_point())
            self._add_entry.bind("<Escape>", lambda _e: self._cancel_add_point())
            self._add_entry.focus_set()

            ctk.CTkButton(
                row, text=_("添加"), command=self._confirm_add_point,
                font=UI_FONT_SMALL, height=24, width=44, corner_radius=6,
                fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER
            ).pack(side="left", padx=(0, 4))

            ctk.CTkButton(
                row, text=_("取消"), command=self._cancel_add_point,
                font=UI_FONT_SMALL, height=24, width=44, corner_radius=6,
                fg_color="transparent", hover_color=COLOR_HOVER,
                border_width=1, border_color=COLOR_BORDER_STRONG, text_color=COLOR_TEXT_SECONDARY
            ).pack(side="left")
        else:
            if len(levels) % max_per_row >= 4:
                tail_row_idx += 1
            row = _get_row(tail_row_idx)
            ctk.CTkButton(
                row,
                text=_("＋ 添加控制点"),
                command=self._start_add_point,
                state="normal" if enabled else "disabled",
                font=UI_FONT_SMALL,
                height=24,
                width=94,
                corner_radius=12,
                border_width=1,
                fg_color="transparent",
                hover_color=COLOR_HOVER,
                border_color=COLOR_ACCENT if enabled else COLOR_BORDER,
                text_color=COLOR_ACCENT if enabled else COLOR_BTN_IDLE_TEXT,
                text_color_disabled=COLOR_BTN_IDLE_TEXT,
            ).pack(side="left")

    def _start_add_point(self):
        if not self.gray_enabled_var.get():
            return
        self._adding_point = True
        self._rebuild_chips()

    def _cancel_add_point(self):
        self._adding_point = False
        self._rebuild_chips()

    def _confirm_add_point(self):
        raw = self._add_entry.get().strip()
        try:
            lvl = int(raw)
        except ValueError:
            self._add_entry.configure(border_color=COLOR_CHANNEL_R)
            return
        if not (1 <= lvl <= 1022):
            self._add_entry.configure(border_color=COLOR_CHANNEL_R)
            return
        if lvl not in self.gray_points:
            self.gray_points[lvl] = [1.0, 1.0, 1.0]
        self._adding_point = False
        self._sync_point_selection(lvl)
        self._on_param_changed()

    def _on_delete_point(self):
        if not self.gray_enabled_var.get():
            return
        lvl = self.current_point_idx.get()
        if lvl in (0, 1023) or lvl not in self.gray_points:
            return
        del self.gray_points[lvl]
        self._sync_point_selection(1023)
        self._on_param_changed()

    def _update_point_header(self):
        lvl = self.current_point_idx.get()
        enabled = self.gray_enabled_var.get()
        nits = float(pq_decode(lvl / 1023.0)) * 10000.0
        self.pt_title_label.configure(
            text=_("灰阶 {lvl}").format(lvl=lvl),
            text_color=COLOR_TEXT_PRIMARY if enabled else COLOR_BTN_IDLE_TEXT,
        )
        self.pt_nit_label.configure(
            text=f"≈ {_fmt_nit(nits)} nit",
            text_color=COLOR_TEXT_SECONDARY if enabled else COLOR_BTN_IDLE_TEXT,
        )
        is_endpoint = lvl in (0, 1023)
        can_del = enabled and not is_endpoint
        self.btn_pt_del.configure(
            text=_("端点不可删除") if is_endpoint else _("删除此点"),
            state="normal" if can_del else "disabled",
            text_color=COLOR_CHANNEL_R if can_del else COLOR_BTN_IDLE_TEXT,
        )

    def _on_point_slider_change(self, *_args):
        if self._suppress_change:
            return
        try:
            rv, gv, bv = self.pt_r.get(), self.pt_g.get(), self.pt_b.get()
        except tk.TclError:
            return
        lvl = self.current_point_idx.get()
        if lvl in self.gray_points:
            self.gray_points[lvl] = [rv, gv, bv]
            self._rebuild_chips()
            self._redraw_curve()
        self._on_param_changed()

    def _redraw_curve(self):
        if hasattr(self, "curve_view") and self.curve_view.winfo_exists():
            self.curve_view.redraw(
                self.gray_points,
                self.current_point_idx.get(),
                enabled=self.gray_enabled_var.get(),
            )

    # =========================================================================
    # 重置逻辑
    # =========================================================================

    def _reset_lum(self):
        self._suppress_change = True
        try:
            self.min_nits.set(DEFAULTS["min_nits"])
            self.peak_nits.set(DEFAULTS["peak_nits"])
            self.max_frame_nits.set(DEFAULTS["max_frame_nits"])
        finally:
            self._suppress_change = False
        self._on_param_changed()

    def _reset_wb(self):
        self._suppress_change = True
        try:
            self.r_gain.set(DEFAULTS["r_gain"])
            self.g_gain.set(DEFAULTS["g_gain"])
            self.b_gain.set(DEFAULTS["b_gain"])
        finally:
            self._suppress_change = False
        self._on_param_changed()

    def _reset_sat(self):
        self._suppress_change = True
        try:
            self.global_sat.set(DEFAULTS["global_sat"])
            self.r_sat.set(DEFAULTS["r_sat"])
            self.g_sat.set(DEFAULTS["g_sat"])
            self.b_sat.set(DEFAULTS["b_sat"])
        finally:
            self._suppress_change = False
        self._on_param_changed()

    def _reset_gray(self):
        self.gray_points = copy.deepcopy(DEFAULT_GRAY_POINTS)
        self._adding_point = False
        self._sync_point_selection(1023)
        self._on_param_changed()

    def _on_reset_all(self):
        self._suppress_change = True
        try:
            self.min_nits.set(DEFAULTS["min_nits"])
            self.peak_nits.set(DEFAULTS["peak_nits"])
            self.max_frame_nits.set(DEFAULTS["max_frame_nits"])
            self.r_gain.set(DEFAULTS["r_gain"])
            self.g_gain.set(DEFAULTS["g_gain"])
            self.b_gain.set(DEFAULTS["b_gain"])
            self.global_sat.set(DEFAULTS["global_sat"])
            self.r_sat.set(DEFAULTS["r_sat"])
            self.g_sat.set(DEFAULTS["g_sat"])
            self.b_sat.set(DEFAULTS["b_sat"])
            self.gray_points = copy.deepcopy(DEFAULT_GRAY_POINTS)
            self.gray_enabled_var.set(False)
            self._adding_point = False
        finally:
            self._suppress_change = False
        self._sync_point_selection(1023)
        self._on_param_changed()

    # =========================================================================
    # 参数快照、状态机与 UI 刷新
    # =========================================================================

    def _snapshot_params(self):
        return {
            "gains": (self.r_gain.get(), self.g_gain.get(), self.b_gain.get()),
            "sats": (
                self.global_sat.get(), self.r_sat.get(), self.g_sat.get(), self.b_sat.get()
            ),
            "peak_nits": self.peak_nits.get(),
            "min_nits": self.min_nits.get(),
            "max_frame_nits": self.max_frame_nits.get(),
            "gray_points": self._effective_gray_points(),
        }

    def _collect_params(self):
        return self._snapshot_params()

    def _modified_count(self):
        count = 0
        for key, var in (
            ("r_gain", self.r_gain), ("g_gain", self.g_gain), ("b_gain", self.b_gain),
            ("global_sat", self.global_sat), ("r_sat", self.r_sat),
            ("g_sat", self.g_sat), ("b_sat", self.b_sat),
            ("min_nits", self.min_nits), ("peak_nits", self.peak_nits),
            ("max_frame_nits", self.max_frame_nits),
        ):
            if abs(var.get() - DEFAULTS[key]) > 1e-9:
                count += 1
        if self.gray_enabled_var.get() and self._gray_points_modified():
            count += 1
        return count

    def _on_param_changed(self):
        if self._suppress_change:
            return
        if self._previewing:
            self._dirty = True
        self._refresh_ui()

    def _check_lum_relation(self):
        mn, pk, ff = self.min_nits.get(), self.peak_nits.get(), self.max_frame_nits.get()
        ff_over = ff > pk
        min_over = (mn >= ff) or (mn >= pk)
        warns = []
        if ff_over:
            warns.append(_("全屏亮度高于峰值亮度"))
        if min_over:
            warns.append(_("最低亮度不低于有效亮度"))
        self.lum_warn_label.configure(text=("⚠ " + "；".join(warns)) if warns else "")
        self.lum_ff_item.set_warning(ff_over)
        self.lum_min_item.set_warning(min_over)

    def _refresh_ui(self):
        """统一刷新侧边栏选中、顶栏状态、灰阶锁态、亮度校验、按钮三态与底部提示。"""
        if not hasattr(self, "main_frame") or not self.main_frame.winfo_exists():
            return

        current_key = self.monitor_var.get()
        info = self._current_display_info()
        is_hdr = self._is_current_hdr()
        friendly = info.get("target", {}).get("friendly_name", current_key)

        # 侧边栏显示器卡片选中与预览状态
        note_str = ""
        for di in self._display_items:
            sel = di["key"] == current_key
            di["item"].set_selected(sel)
            di["item"].set_preview_state(sel and self._previewing, _("预览中"))
            if sel:
                note_str = self._format_display_note(info, di["index"])

        # 顶部状态栏
        self.hdr_name_label.configure(text=friendly)
        self.hdr_badge_label.configure(
            text=_("HDR") if is_hdr else _("SDR"),
            fg_color=COLOR_BADGE_HDR_BG if is_hdr else COLOR_BADGE_SDR_BG,
            text_color=COLOR_BADGE_HDR_TEXT if is_hdr else COLOR_BADGE_SDR_TEXT,
        )
        self.hdr_note_label.configure(text=note_str)

        # 计算调整状态
        current_snap = self._snapshot_params()
        self._adjusted = current_snap != self._initial_snapshot
        mod_n = self._modified_count()

        # 中央区域切换 HDR / SDR
        if is_hdr:
            self.sdr_pane.grid_forget()
            self.hdr_content.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        else:
            self.hdr_content.grid_forget()
            self.sdr_pane.grid(row=0, column=0, sticky="nsew")

        # 顶栏状态胶囊与全部重置按钮
        if not is_hdr:
            self.state_pill_label.configure(text="", fg_color="transparent")
            self.btn_reset_all.pack_forget()
        else:
            if self._previewing:
                if self._dirty:
                    self.state_pill_label.configure(
                        text=_("● 预览中 · 有新修改"), fg_color=COLOR_INPUT_BG, text_color=COLOR_AMBER
                    )
                else:
                    self.state_pill_label.configure(
                        text=_("● 预览中"), fg_color=COLOR_BADGE_HDR_BG, text_color=COLOR_BADGE_HDR_TEXT
                    )
            elif mod_n > 0:
                self.state_pill_label.configure(
                    text=_("{n} 项修改 · 未预览").format(n=mod_n),
                    fg_color=COLOR_INPUT_BG, text_color=COLOR_AMBER
                )
            else:
                self.state_pill_label.configure(
                    text=_("未修改"), fg_color=COLOR_INPUT_BG, text_color=COLOR_TEXT_SECONDARY
                )

            if mod_n > 0:
                if not self.btn_reset_all.winfo_manager():
                    self.btn_reset_all.pack(side="right", pady=13)
            else:
                self.btn_reset_all.pack_forget()

        # 卡片级重置按钮显示控制
        lum_mod = any(
            abs(v.get() - DEFAULTS[k]) > 1e-9
            for k, v in (
                ("min_nits", self.min_nits),
                ("peak_nits", self.peak_nits),
                ("max_frame_nits", self.max_frame_nits),
            )
        )
        wb_mod = any(
            abs(v.get() - DEFAULTS[k]) > 1e-9
            for k, v in (("r_gain", self.r_gain), ("g_gain", self.g_gain), ("b_gain", self.b_gain))
        )
        sat_mod = any(
            abs(v.get() - DEFAULTS[k]) > 1e-9
            for k, v in (
                ("global_sat", self.global_sat),
                ("r_sat", self.r_sat),
                ("g_sat", self.g_sat),
                ("b_sat", self.b_sat),
            )
        )
        self._set_pack_visible(self.btn_reset_lum, lum_mod, side="left")
        self._set_pack_visible(self.btn_reset_wb, wb_mod, side="right")
        self._set_pack_visible(self.btn_reset_sat, sat_mod, side="right")

        # 亮度关系校验
        self._check_lum_relation()

        # 灰阶曲线启用/停用锁态刷新
        gray_on = self.gray_enabled_var.get()
        gray_mod = self._gray_points_modified()
        if not gray_on:
            self.gray_state_badge.configure(
                text=_("已停用"), fg_color=COLOR_INPUT_BG, text_color=COLOR_TEXT_SECONDARY
            )
        elif gray_mod:
            self.gray_state_badge.configure(
                text=_("已修改"), fg_color=COLOR_INPUT_BG, text_color=COLOR_AMBER
            )
        else:
            self.gray_state_badge.configure(text="", fg_color="transparent")

        self._set_pack_visible(self.btn_reset_gray, gray_on and gray_mod, side="left", padx=(0, 8))
        for row in self._pt_slider_rows:
            row.set_enabled(gray_on)
        self._rebuild_chips()
        self._update_point_header()
        self._redraw_curve()

        # 底部操作按钮三态硬性约束
        self.chk_default.configure(state="normal" if is_hdr else "disabled")
        can_action = is_hdr and (self._adjusted or (self._previewing and self._dirty))

        if can_action:
            self.btn_preview.configure(
                state="normal",
                text=_("更新预览") if self._previewing else _("预览"),
                fg_color=COLOR_ACCENT,
                hover_color=COLOR_ACCENT_HOVER,
            )
        else:
            self.btn_preview.configure(
                state="disabled",
                text=_("更新预览") if self._previewing else _("预览"),
                fg_color=COLOR_BTN_IDLE,
                hover_color=COLOR_BTN_IDLE_HOVER,
            )

        if is_hdr and self._adjusted:
            self.btn_save.configure(
                state="normal",
                fg_color=COLOR_SUCCESS,
                hover_color=COLOR_SUCCESS_HOVER,
            )
        else:
            self.btn_save.configure(
                state="disabled",
                fg_color=COLOR_BTN_IDLE,
                hover_color=COLOR_BTN_IDLE_HOVER,
            )

        if is_hdr and self._previewing:
            self.btn_cancel_preview.configure(
                state="normal",
                fg_color=COLOR_PREVIEW_ACTIVE,
                hover_color=COLOR_PREVIEW_HOVER,
            )
        else:
            self.btn_cancel_preview.configure(
                state="disabled",
                fg_color=COLOR_BTN_IDLE,
                hover_color=COLOR_BTN_IDLE_HOVER,
            )

        # 底部左侧状态文案 / Toast
        self._refresh_status_bar(is_hdr, friendly, mod_n)

    def _set_pack_visible(self, widget, visible, **pack_kwargs):
        if visible:
            if not widget.winfo_manager():
                widget.pack(**pack_kwargs)
        else:
            widget.pack_forget()

    def _refresh_status_bar(self, is_hdr, friendly, mod_n):
        if self._toast_text:
            self.status_icon_label.configure(text="✓", text_color=COLOR_CHANNEL_G)
            self.status_text_label.configure(text=self._toast_text, text_color=COLOR_TEXT_PRIMARY)
            self._set_pack_visible(
                self.btn_open_folder, bool(self._toast_folder), side="left", padx=(8, 0)
            )
            return

        self._set_pack_visible(self.btn_open_folder, False)
        if not is_hdr:
            icon, text, col = "ⓘ", _("仅 HDR 显示器可校色"), COLOR_TEXT_SECONDARY
        elif self._previewing and self._dirty:
            icon = "●"
            text = _("预览后参数又有改动，点击「更新预览」同步到显示器")
            col = COLOR_AMBER
        elif self._previewing:
            icon = "●"
            text = _("预览已应用到 {name}，关闭程序时会自动撤销").format(name=friendly)
            col = COLOR_CHANNEL_G
        elif mod_n > 0:
            icon = "●"
            text = _("参数已修改，点击「预览」在显示器上查看效果")
            col = COLOR_AMBER
        else:
            icon, text, col = "ⓘ", _("调整任意参数后即可预览效果"), COLOR_TEXT_SECONDARY

        self.status_icon_label.configure(text=icon, text_color=col)
        self.status_text_label.configure(text=text, text_color=COLOR_TEXT_SECONDARY)

    def _show_toast(self, text, folder=None, duration_ms=4500):
        self._clear_toast()
        self._toast_text = text
        self._toast_folder = folder
        self._toast_after_id = self.after(duration_ms, self._expire_toast)

    def _clear_toast(self):
        if self._toast_after_id is not None:
            try:
                self.after_cancel(self._toast_after_id)
            except Exception:
                pass
            self._toast_after_id = None
        self._toast_text = None
        self._toast_folder = None

    def _expire_toast(self):
        self._toast_after_id = None
        self._toast_text = None
        self._toast_folder = None
        self._refresh_ui()

    def _on_open_export_folder(self):
        if not self._toast_folder:
            return
        try:
            if os.path.isfile(self._toast_folder):
                subprocess.Popen(["explorer", "/select,", os.path.normpath(self._toast_folder)])
            elif os.path.isdir(self._toast_folder):
                os.startfile(self._toast_folder)
        except Exception:
            pass

    # =========================================================================
    # 预览 / 取消 / 导出 / 外部链接 / 关闭
    # =========================================================================

    def _on_preview(self):
        if not self._is_current_hdr():
            return
        # 让输入框失焦，确保仍在防抖等待中的键入值立即提交
        self.focus_set()
        params = self._collect_params()
        monitor_key = self.monitor_var.get()
        if not self.session.apply(params, monitor_key):
            messagebox.showerror(_("错误"), _("生成预览失败，请查看日志"))
            return
        self._previewing = True
        self._dirty = False
        self._clear_toast()
        self._refresh_ui()

    def _on_cancel_preview(self):
        if not self._previewing:
            return
        self.session.cancel(self.monitor_var.get())
        self._previewing = False
        self._dirty = False
        self._clear_toast()
        self._refresh_ui()

    def _on_save(self):
        if not self._is_current_hdr():
            return
        path = filedialog.asksaveasfilename(
            title=_("导出 ICC 文件"),
            defaultextension=".icc",
            filetypes=[("ICC Profile", "*.icc")],
        )
        if not path:
            return
        params = self._collect_params()
        monitor_key = self.monitor_var.get()
        apply_def = self.icc_set_var.get()
        if self.session.save(path, params, monitor_key, apply_def):
            self._previewing = False
            self._dirty = False
            filename = os.path.basename(path)
            msg = (
                _("已导出 {filename} 并设为系统默认").format(filename=filename)
                if apply_def
                else _("已导出 {filename}").format(filename=filename)
            )
            self._show_toast(msg, folder=path, duration_ms=6000)
            self._refresh_ui()
        else:
            messagebox.showerror(_("错误"), _("保存 ICC 文件失败，请查看日志"))

    def _on_github_click(self):
        webbrowser.open("https://github.com/fxzfdazy/VisuMatch_HDR")

    def _on_close(self):
        """关闭窗口时撤销预览，防止残留临时 ICC。"""
        self._clear_toast()
        try:
            self.session.cancel(self.monitor_var.get())
        except Exception:
            pass
        self.destroy()
