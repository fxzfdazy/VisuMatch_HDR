# VisuMatch HDR 可复用 UI 组件

import tkinter as tk
import numpy as np
import customtkinter as ctk

from core.color_math import PchipInterpolator
from ui.theme import (
    resolve_color,
    UI_FONT, UI_FONT_SMALL, UI_FONT_SMALL_BOLD, UI_FONT_MONO,
    UI_FONT_MODULE_TITLE, UI_FONT_SIDEBAR, UI_FONT_BADGE,
    COLOR_SIDEBAR_BG, COLOR_CARD_BG, COLOR_INPUT_BG, COLOR_HOVER,
    COLOR_BORDER, COLOR_BORDER_STRONG, COLOR_TRACK,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_ACCENT, COLOR_ACCENT_HOVER, COLOR_ACCENT_SOFT,
    COLOR_CHANNEL_R, COLOR_CHANNEL_G, COLOR_CHANNEL_B,
    COLOR_AMBER, COLOR_BTN_IDLE, COLOR_BTN_IDLE_TEXT,
    COLOR_BADGE_HDR_BG, COLOR_BADGE_HDR_TEXT,
    COLOR_BADGE_SDR_BG, COLOR_BADGE_SDR_TEXT,
)


class SliderRow(ctk.CTkFrame):
    """单行滑块：修改圆点 + 标签（双击复位） + 通道着色滑块 + 独立校验输入框。"""

    def __init__(
        self,
        master,
        label_text,
        variable,
        from_,
        to,
        resolution=0.01,
        default_value=1.0,
        decimals=2,
        color=COLOR_ACCENT,
        hover_color=COLOR_ACCENT_HOVER,
        label_width=58,
        entry_width=64,
        on_change=None,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", height=30, **kwargs)
        self.variable = variable
        self.from_ = float(from_)
        self.to = float(to)
        self.resolution = float(resolution)
        self.default_value = float(default_value)
        self.decimals = int(decimals)
        self._color = color
        self._hover_color = hover_color
        self._on_change = on_change
        self._updating = False
        self._enabled = True
        self._live_after_id = None

        self.grid_columnconfigure(2, weight=1)

        # 修改标记圆点
        self.dot = ctk.CTkFrame(
            self, width=6, height=6, corner_radius=3, fg_color="transparent"
        )
        self.dot.grid(row=0, column=0, padx=(0, 6))
        self.dot.grid_propagate(False)

        # 参数标签（双击恢复默认）
        self.label = ctk.CTkLabel(
            self,
            text=label_text,
            font=UI_FONT,
            width=label_width,
            anchor="w",
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.label.grid(row=0, column=1, padx=(0, 6))
        self.label.bind("<Double-Button-1>", self._on_reset_default)

        # 滑块
        steps = max(1, int(round((self.to - self.from_) / self.resolution))) if self.resolution > 0 else 100
        self.slider = ctk.CTkSlider(
            self,
            from_=self.from_,
            to=self.to,
            number_of_steps=steps,
            orientation="horizontal",
            height=16,
            fg_color=COLOR_TRACK,
            progress_color=color,
            button_color=color,
            button_hover_color=hover_color,
            command=self._on_slider_move,
        )
        self.slider.grid(row=0, column=2, sticky="ew", padx=(0, 8))

        # 独立 StringVar 输入框，避免输入中间态触发 DoubleVar 异常
        self._entry_var = tk.StringVar()
        self.entry = ctk.CTkEntry(
            self,
            textvariable=self._entry_var,
            width=entry_width,
            height=26,
            font=UI_FONT_MONO,
            justify="right",
            corner_radius=6,
            border_width=1,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER_STRONG,
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.entry.grid(row=0, column=3)
        self.entry.bind("<Return>", self._on_entry_commit)
        self.entry.bind("<FocusOut>", self._on_entry_commit)
        # 键入即生效：停止输入后自动提交，无需按回车
        self._entry_trace_id = self._entry_var.trace_add(
            "write", self._on_entry_var_write
        )

        # 监听外部对 variable 的修改（如重置、切换控制点）
        self._trace_id = self.variable.trace_add("write", self._on_var_write)
        self.sync_from_var()

    def destroy(self):
        if self._live_after_id is not None:
            try:
                self.after_cancel(self._live_after_id)
            except Exception:
                pass
            self._live_after_id = None
        if self._entry_trace_id is not None:
            try:
                self._entry_var.trace_remove("write", self._entry_trace_id)
            except Exception:
                pass
            self._entry_trace_id = None
        if self._trace_id is not None:
            try:
                self.variable.trace_remove("write", self._trace_id)
            except Exception:
                pass
            self._trace_id = None
        super().destroy()

    def _on_var_write(self, *_args):
        if not self._updating and self.winfo_exists():
            self.sync_from_var()

    def sync_from_var(self):
        """将 variable 的值同步到滑块、输入框与修改圆点。"""
        if not self.winfo_exists():
            return
        try:
            val = float(self.variable.get())
        except (ValueError, tk.TclError):
            return
        clamped = max(self.from_, min(self.to, val))
        self._updating = True
        try:
            self.slider.set(clamped)
            self._entry_var.set(f"{val:.{self.decimals}f}")
            modified = abs(val - self.default_value) > 1e-9
            self.dot.configure(fg_color=COLOR_ACCENT if modified else "transparent")
        finally:
            self._updating = False

    def _apply_value(self, val, sync_entry=True):
        """提交数值；sync_entry=False 时保留输入框原文，避免打断连续键入。"""
        clamped = max(self.from_, min(self.to, float(val)))
        rounded = round(clamped, self.decimals)
        self._updating = True
        try:
            self.variable.set(rounded)
        finally:
            self._updating = False
        if sync_entry:
            self.sync_from_var()
        else:
            self._sync_controls(rounded)
        if self._on_change:
            self._on_change()

    def _commit_value(self, val):
        self._apply_value(val)

    def _sync_controls(self, val):
        """仅同步滑块与修改圆点，不改写输入框文本。"""
        self.slider.set(max(self.from_, min(self.to, val)))
        modified = abs(val - self.default_value) > 1e-9
        self.dot.configure(fg_color=COLOR_ACCENT if modified else "transparent")

    def _on_entry_var_write(self, *_args):
        """输入框内容变化后延迟提交，实现键入即生效。"""
        if self._updating or not self._enabled or not self.winfo_exists():
            return
        if self._live_after_id is not None:
            try:
                self.after_cancel(self._live_after_id)
            except Exception:
                pass
        self._live_after_id = self.after(350, self._commit_entry_live)

    def _commit_entry_live(self):
        self._live_after_id = None
        if self._updating or not self._enabled or not self.winfo_exists():
            return
        raw = self._entry_var.get().strip()
        try:
            val = float(raw)
        except ValueError:
            return
        clamped = max(self.from_, min(self.to, val))
        rounded = round(clamped, self.decimals)
        try:
            if abs(float(self.variable.get()) - rounded) < 1e-9:
                return
        except (ValueError, tk.TclError):
            pass
        self._apply_value(rounded, sync_entry=False)

    def _on_slider_move(self, value):
        if not self._enabled or self._updating:
            return
        self._commit_value(value)

    def _on_entry_commit(self, event=None):
        if not self._enabled or self._updating:
            return
        raw = self._entry_var.get().strip()
        try:
            val = float(raw)
        except ValueError:
            self.sync_from_var()
            return
        self._commit_value(val)
        if event is not None and event.keysym == "Return":
            self.focus_set()

    def _on_reset_default(self, event=None):
        if not self._enabled:
            return
        self._commit_value(self.default_value)

    def set_enabled(self, enabled):
        """启用或禁用滑块行（用于灰阶曲线锁定状态）。"""
        self._enabled = bool(enabled)
        state = "normal" if self._enabled else "disabled"
        self.slider.configure(
            state=state,
            progress_color=self._color if self._enabled else COLOR_BTN_IDLE,
            button_color=self._color if self._enabled else COLOR_BTN_IDLE,
            button_hover_color=self._hover_color if self._enabled else COLOR_BTN_IDLE,
        )
        self.entry.configure(
            state=state,
            text_color=COLOR_TEXT_PRIMARY if self._enabled else COLOR_BTN_IDLE_TEXT,
        )
        self.label.configure(
            text_color=COLOR_TEXT_PRIMARY if self._enabled else COLOR_BTN_IDLE_TEXT
        )


class LuminanceInputItem(ctk.CTkFrame):
    """亮度信息纯输入单元：修改圆点 + 标签/副标（双击复位）+ 数值框与 nit 单位。"""

    def __init__(
        self,
        master,
        label_text,
        sub_text,
        variable,
        default_value,
        decimals=0,
        hard_min=0.0,
        hard_max=10000.0,
        unit="nit",
        on_change=None,
        **kwargs,
    ):
        super().__init__(
            master,
            corner_radius=8,
            border_width=1,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            **kwargs,
        )
        self.variable = variable
        self.default_value = float(default_value)
        self.decimals = int(decimals)
        self.hard_min = float(hard_min)
        self.hard_max = float(hard_max)
        self._on_change = on_change
        self._updating = False
        self._warning = False
        self._live_after_id = None

        self.grid_columnconfigure(1, weight=1)

        # 修改标记圆点
        self.dot = ctk.CTkFrame(
            self, width=6, height=6, corner_radius=3, fg_color="transparent"
        )
        self.dot.grid(row=0, column=0, padx=(10, 6), pady=8)
        self.dot.grid_propagate(False)

        # 标签与副标（双击复位）
        lbl_box = ctk.CTkFrame(self, fg_color="transparent")
        lbl_box.grid(row=0, column=1, sticky="w", pady=6)

        self.label = ctk.CTkLabel(
            lbl_box, text=label_text, font=UI_FONT, anchor="w", text_color=COLOR_TEXT_PRIMARY
        )
        self.label.pack(anchor="w")

        self.sub_label = ctk.CTkLabel(
            lbl_box, text=sub_text, font=UI_FONT_SMALL, anchor="w", text_color=COLOR_TEXT_SECONDARY
        )
        self.sub_label.pack(anchor="w")

        for w in (lbl_box, self.label, self.sub_label):
            w.bind("<Double-Button-1>", self._on_reset_default)

        # 右侧输入框 + nit 单位（独立边框，避免透明输入框底色错位）
        right_box = ctk.CTkFrame(self, fg_color="transparent")
        right_box.grid(row=0, column=2, padx=(6, 10), pady=8)

        self._entry_var = tk.StringVar()
        self.entry = ctk.CTkEntry(
            right_box,
            textvariable=self._entry_var,
            width=74,
            height=28,
            font=UI_FONT_MONO,
            justify="right",
            corner_radius=6,
            border_width=1,
            fg_color=COLOR_CARD_BG,
            border_color=COLOR_BORDER_STRONG,
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.entry.pack(side="left")
        self.entry.bind("<Return>", self._on_entry_commit)
        self.entry.bind("<FocusOut>", self._on_entry_commit)
        # 键入即生效：停止输入后自动提交，无需按回车
        self._entry_trace_id = self._entry_var.trace_add(
            "write", self._on_entry_var_write
        )

        self.unit_label = ctk.CTkLabel(
            right_box, text=unit, font=UI_FONT_SMALL, text_color=COLOR_TEXT_SECONDARY
        )
        self.unit_label.pack(side="left", padx=(5, 0))

        self._trace_id = self.variable.trace_add("write", self._on_var_write)
        self.sync_from_var()

    def destroy(self):
        if self._live_after_id is not None:
            try:
                self.after_cancel(self._live_after_id)
            except Exception:
                pass
            self._live_after_id = None
        if self._entry_trace_id is not None:
            try:
                self._entry_var.trace_remove("write", self._entry_trace_id)
            except Exception:
                pass
            self._entry_trace_id = None
        if self._trace_id is not None:
            try:
                self.variable.trace_remove("write", self._trace_id)
            except Exception:
                pass
            self._trace_id = None
        super().destroy()

    def _on_var_write(self, *_args):
        if not self._updating and self.winfo_exists():
            self.sync_from_var()

    def sync_from_var(self):
        if not self.winfo_exists():
            return
        try:
            val = float(self.variable.get())
        except (ValueError, tk.TclError):
            return
        self._updating = True
        try:
            self._entry_var.set(f"{val:.{self.decimals}f}")
            modified = abs(val - self.default_value) > 1e-9
            self.dot.configure(fg_color=COLOR_ACCENT if modified else "transparent")
        finally:
            self._updating = False

    def _apply_value(self, val, sync_entry=True):
        """提交数值；sync_entry=False 时保留输入框原文，避免打断连续键入。"""
        clamped = max(self.hard_min, min(self.hard_max, float(val)))
        rounded = round(clamped, self.decimals)
        self._updating = True
        try:
            self.variable.set(rounded)
        finally:
            self._updating = False
        if sync_entry:
            self.sync_from_var()
        else:
            self._sync_controls(rounded)
        if self._on_change:
            self._on_change()

    def _commit_value(self, val):
        self._apply_value(val)

    def _sync_controls(self, val):
        """仅同步修改圆点，不改写输入框文本。"""
        modified = abs(val - self.default_value) > 1e-9
        self.dot.configure(fg_color=COLOR_ACCENT if modified else "transparent")

    def _on_entry_var_write(self, *_args):
        """输入框内容变化后延迟提交，实现键入即生效。"""
        if self._updating or not self.winfo_exists():
            return
        if self._live_after_id is not None:
            try:
                self.after_cancel(self._live_after_id)
            except Exception:
                pass
        self._live_after_id = self.after(350, self._commit_entry_live)

    def _commit_entry_live(self):
        self._live_after_id = None
        if self._updating or not self.winfo_exists():
            return
        raw = self._entry_var.get().strip()
        try:
            val = float(raw)
        except ValueError:
            return
        clamped = max(self.hard_min, min(self.hard_max, val))
        rounded = round(clamped, self.decimals)
        try:
            if abs(float(self.variable.get()) - rounded) < 1e-9:
                return
        except (ValueError, tk.TclError):
            pass
        self._apply_value(rounded, sync_entry=False)

    def _on_entry_commit(self, event=None):
        if self._updating:
            return
        raw = self._entry_var.get().strip()
        try:
            val = float(raw)
        except ValueError:
            self.sync_from_var()
            return
        self._commit_value(val)
        if event is not None and event.keysym == "Return":
            self.focus_set()

    def _on_reset_default(self, event=None):
        self._commit_value(self.default_value)

    def set_warning(self, warning):
        """异常亮度关系（如全屏 > 峰值）时温和标黄提醒。"""
        self._warning = bool(warning)
        self.entry.configure(
            border_color=COLOR_AMBER if self._warning else COLOR_BORDER_STRONG,
            text_color=COLOR_AMBER if self._warning else COLOR_TEXT_PRIMARY,
        )


class SectionCard(ctk.CTkFrame):
    """圆角功能卡片：标题 + 可选副提示 + 右侧操作区 + 内容区。"""

    def __init__(self, master, title_text, hint_text="", **kwargs):
        super().__init__(
            master,
            corner_radius=10,
            border_width=1,
            fg_color=COLOR_CARD_BG,
            border_color=COLOR_BORDER,
            **kwargs,
        )

        # 头部行
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=14, pady=(10, 4))

        left_box = ctk.CTkFrame(self.header, fg_color="transparent")
        left_box.pack(side="left", fill="x", expand=True)

        self.title_row = ctk.CTkFrame(left_box, fg_color="transparent")
        self.title_row.pack(anchor="w")

        self.title_label = ctk.CTkLabel(
            self.title_row,
            text=title_text,
            font=UI_FONT_MODULE_TITLE,
            anchor="w",
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.title_label.pack(side="left")

        self.hint_label = None
        if hint_text:
            self.hint_label = ctk.CTkLabel(
                self.title_row,
                text=hint_text,
                font=UI_FONT_SMALL,
                anchor="w",
                text_color=COLOR_TEXT_SECONDARY,
            )
            self.hint_label.pack(side="left", padx=(8, 0))

        self.header_right = ctk.CTkFrame(
            self.header, fg_color="transparent", width=1, height=24
        )
        self.header_right.pack(side="right")

        # 内容区
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=14, pady=(2, 10))


class DisplayItem(ctk.CTkFrame):
    """侧边栏显示器卡片：名称 + HDR/SDR 徽章 + 序号与预览状态提示。"""

    def __init__(self, master, display_name, status="hdr", note_text="", on_click=None, **kwargs):
        super().__init__(
            master,
            fg_color="transparent",
            border_width=1,
            border_color=COLOR_SIDEBAR_BG,
            corner_radius=8,
            **kwargs,
        )
        self._status = status
        self._selected = False
        self._previewing = False
        self._note_base = note_text
        self._preview_text = ""
        self._on_click = on_click

        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", padx=10, pady=(7, 2))

        self.name_label = ctk.CTkLabel(
            top_row,
            text=display_name,
            font=UI_FONT_SIDEBAR,
            anchor="w",
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.name_label.pack(side="left", fill="x", expand=True)

        is_hdr = status == "hdr"
        self.badge = ctk.CTkLabel(
            top_row,
            text="HDR" if is_hdr else "SDR",
            font=UI_FONT_BADGE,
            corner_radius=8,
            fg_color=COLOR_BADGE_HDR_BG if is_hdr else COLOR_BADGE_SDR_BG,
            text_color=COLOR_BADGE_HDR_TEXT if is_hdr else COLOR_BADGE_SDR_TEXT,
            padx=6,
            pady=1,
        )
        self.badge.pack(side="right", padx=(6, 0))

        bottom_row = ctk.CTkFrame(self, fg_color="transparent")
        bottom_row.pack(fill="x", padx=10, pady=(0, 7))

        self.note_label = ctk.CTkLabel(
            bottom_row,
            text=note_text,
            font=UI_FONT_SMALL,
            anchor="w",
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.note_label.pack(side="left")

        self.preview_label = ctk.CTkLabel(
            bottom_row,
            text="",
            font=UI_FONT_SMALL_BOLD,
            anchor="w",
            text_color=COLOR_ACCENT,
        )
        self.preview_label.pack(side="left")

        self._bind_click_recursive(self)

    def _bind_click_recursive(self, widget):
        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", self._handle_click)
        widget.bind("<Enter>", self._on_enter)
        widget.bind("<Leave>", self._on_leave)
        for child in widget.winfo_children():
            self._bind_click_recursive(child)

    def _handle_click(self, _event=None):
        if self._on_click:
            self._on_click()

    def _on_enter(self, _event=None):
        if not self._selected:
            self.configure(fg_color=COLOR_HOVER)

    def _on_leave(self, _event=None):
        if not self._selected:
            self.configure(fg_color="transparent")

    def set_selected(self, selected):
        self._selected = bool(selected)
        if self._selected:
            self.configure(fg_color=COLOR_ACCENT_SOFT, border_color=COLOR_ACCENT)
        else:
            self.configure(fg_color="transparent", border_color=COLOR_SIDEBAR_BG)

    def set_preview_state(self, previewing, preview_text=""):
        self._previewing = bool(previewing)
        self._preview_text = preview_text
        self.preview_label.configure(
            text=f" · {preview_text}" if self._previewing and preview_text else ""
        )

    def set_note_text(self, note_text):
        self._note_base = note_text
        self.note_label.configure(text=note_text)


class CurveView(ctk.CTkFrame):
    """灰阶 PCHIP 曲线预览画布（自适应容器尺寸与高 DPI，复用 PchipInterpolator）。"""

    def __init__(self, master, width=360, height=180, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._canvas_w = width
        self._canvas_h = height
        self._gray_points = {0: [1.0, 1.0, 1.0], 1023: [1.0, 1.0, 1.0]}
        self._selected = 1023
        self._enabled = False

        self.canvas = tk.Canvas(
            self,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._on_resize)

    def _on_resize(self, event):
        if event.width > 40 and event.height > 40:
            if event.width != self._canvas_w or event.height != self._canvas_h:
                self._canvas_w = event.width
                self._canvas_h = event.height
                self.redraw()

    def redraw(self, gray_points=None, selected_level=None, enabled=None):
        """按当前主题色板与启用状态重绘三通道 PCHIP 曲线。"""
        if gray_points is not None:
            self._gray_points = gray_points
        if selected_level is not None:
            self._selected = selected_level
        if enabled is not None:
            self._enabled = bool(enabled)

        c = self.canvas
        c.delete("all")

        bg_card = resolve_color(COLOR_CARD_BG)
        bg_plot = resolve_color(COLOR_INPUT_BG)
        col_border = resolve_color(COLOR_BORDER)
        col_sub = resolve_color(COLOR_TEXT_SECONDARY)
        col_acc = resolve_color(COLOR_ACCENT)
        col_muted = resolve_color(COLOR_BTN_IDLE_TEXT)

        c.configure(bg=bg_card)

        W, H = self._canvas_w, self._canvas_h
        L, R, T, B = 32, 8, 8, 20

        def px(level):
            return L + (level / 1023.0) * (W - L - R)

        def py(val):
            clamped = max(0.8, min(1.2, val))
            return T + ((1.2 - clamped) / 0.4) * (H - T - B)

        # 绘图区底框
        c.create_rectangle(L, T, W - R, H - B, fill=bg_plot, outline=col_border, width=1)

        # 水平参考网格与 Y 轴刻度
        for val in (0.8, 0.9, 1.0, 1.1, 1.2):
            y = py(val)
            dash = () if abs(val - 1.0) < 1e-6 else (2, 3)
            c.create_line(L, y, W - R, y, fill=col_border, dash=dash)
            c.create_text(
                L - 5, y, text=f"{val:.1f}", anchor="e", fill=col_sub, font=("Consolas", 9)
            )

        # X 轴刻度
        for lvl, anc in ((0, "w"), (512, "center"), (1023, "e")):
            c.create_text(
                px(lvl), H - 8, text=str(lvl), anchor=anc, fill=col_sub, font=("Consolas", 9)
            )

        # 当前选中控制点竖向参考线
        if self._enabled:
            sel_x = px(self._selected)
            c.create_line(sel_x, T, sel_x, H - B, fill=col_acc, dash=(3, 3))

        # 曲线采样与绘制
        ks = sorted(self._gray_points.keys())
        xs_sample = np.linspace(0, 1023, 129)
        if self._enabled:
            channel_colors = [
                resolve_color(COLOR_CHANNEL_R),
                resolve_color(COLOR_CHANNEL_G),
                resolve_color(COLOR_CHANNEL_B),
            ]
        else:
            channel_colors = [col_muted, col_muted, col_muted]

        for ch, col in enumerate(channel_colors):
            ys_pts = [self._gray_points[k][ch] for k in ks]
            interp = PchipInterpolator(ks, ys_pts)
            ys_sample = np.clip(interp(xs_sample), 0.8, 1.2)
            coords = []
            for x_val, y_val in zip(xs_sample, ys_sample):
                coords.extend((px(float(x_val)), py(float(y_val))))
            if len(coords) >= 4:
                c.create_line(*coords, fill=col, width=2, smooth=False)

        # 控制点圆点
        for k in ks:
            cx = px(k)
            rad = 4 if (self._enabled and k == self._selected) else 3
            for ch, col in enumerate(channel_colors):
                cy = py(self._gray_points[k][ch])
                c.create_oval(
                    cx - rad, cy - rad, cx + rad, cy + rad,
                    fill=col, outline=bg_card, width=1,
                )
