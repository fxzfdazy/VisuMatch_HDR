# VisuMatch HDR 可复用 UI 组件

import tkinter as tk
import customtkinter as ctk
from ui.theme import (
    UI_FONT, UI_FONT_MODULE_TITLE,
    UI_FONT_SIDEBAR, UI_FONT_BADGE_LG,
    COLOR_SDR_BANNER_BG,
    COLOR_ACCENT,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_BADGE_HDR, COLOR_BADGE_SDR,
    COLOR_BORDER, COLOR_CARD_BG,
    SLIDER_LABEL_WIDTH, SLIDER_ENTRY_WIDTH,
)


class SliderRow(ctk.CTkFrame):
    '''滑块行：标签 + 数值框 + 滑块，双向绑定 tk.Variable。

    拖动滑块时输入框同步更新；输入框回车/失焦时滑块同步更新。
    '''
    def __init__(self, master, label_text, variable, from_, to, resolution=1.0,
                 label_width=SLIDER_LABEL_WIDTH, entry_width=SLIDER_ENTRY_WIDTH,
                 font=UI_FONT, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.variable = variable
        self.from_ = from_
        self.to = to
        self.resolution = resolution
        self._updating = False

        # 第一行：标签（左）+ 数值框（右）
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", pady=(0, 2))

        self.label = ctk.CTkLabel(top_row, text=label_text, anchor="w", font=font)
        self.label.pack(side="left")

        self.entry = ctk.CTkEntry(top_row, textvariable=variable, width=entry_width * 6, font=font, justify="right")
        self.entry.pack(side="right")
        self.entry.bind("<KeyRelease>", self._on_entry_change)
        self.entry.bind("<FocusOut>", self._on_entry_change)

        # 第二行：整行滑块
        steps = max(1, int(round((to - from_) / resolution))) if resolution > 0 else 100
        self.slider = ctk.CTkSlider(
            self, from_=from_, to=to, variable=variable,
            number_of_steps=steps, orientation="horizontal",
            command=self._on_slider_change
        )
        self.slider.pack(fill="x", padx=2)

    def _on_slider_change(self, value):
        '''滑块变化时，entry 通过 textvariable 自动同步，无需额外处理。'''
        pass

    def _on_entry_change(self, event=None):
        '''输入框变化时，校验并同步滑块位置。'''
        if self._updating:
            return
        try:
            val = float(self.entry.get())
            val = max(self.from_, min(self.to, val))
            self._updating = True
            self.variable.set(val)
            self.slider.set(val)
            self._updating = False
        except (ValueError, tk.TclError):
            pass


class SectionCard(ctk.CTkFrame):
    '''带标题的圆角卡片容器。

    子控件应 pack/grid 到 card.content 而非 card 本身。
    '''
    def __init__(self, master, title_text, font=UI_FONT_MODULE_TITLE, **kwargs):
        super().__init__(master, corner_radius=10, border_width=1,
                         fg_color=COLOR_CARD_BG, border_color=COLOR_BORDER, **kwargs)

        # 标题
        self.title_label = ctk.CTkLabel(
            self, text=title_text, font=font, anchor="w",
            text_color=COLOR_ACCENT
        )
        self.title_label.pack(anchor="w", padx=15, pady=(10, 2))

        # 标题下分隔线
        ctk.CTkFrame(self, height=1, fg_color=COLOR_BORDER).pack(
            fill="x", padx=15, pady=(0, 8))

        # 内容容器
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=15, pady=(0, 10))


class FreezeOverlay:
    '''SDR 冻结遮罩：用 Toplevel 实现真半透明，覆盖目标 widget 区域并拦截鼠标事件。

    CTkFrame 不支持真 alpha 半透明，故用 tk.Toplevel + wm_attributes("-alpha") 实现。
    '''
    def __init__(self, target_widget, text):
        self.target = target_widget  # 被覆盖的 widget（右侧 main frame）
        self.text = text
        self.window = None  # 延迟创建 Toplevel
        self._toplevel = target_widget.winfo_toplevel()
        self._bound = False  # 标记 <Configure> 绑定是否已添加

    def show(self):
        '''显示半透明遮罩窗口，覆盖 target widget 区域。'''
        if self.window is not None:
            return
        self.window = tk.Toplevel(self.target)
        self.window.overrideredirect(True)  # 无边框
        self.window.wm_attributes("-alpha", 0.65)  # 半透明
        # 不使用 -topmost，避免遮罩盖住其他程序窗口
        self.window.configure(bg="#808080")  # 灰色蒙版（alpha 后变半透明）

        # 红色提醒卡片（居中悬浮，alpha 后仍醒目）
        inner = ctk.CTkFrame(self.window, corner_radius=10, fg_color=COLOR_SDR_BANNER_BG)
        inner.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78, relheight=0.28)
        ctk.CTkLabel(
            inner, text=self.text,
            font=("Microsoft YaHei UI", 18, "bold"),
            text_color="#FFFFFF", justify="center", wraplength=380
        ).pack(expand=True, fill="both", padx=15, pady=10)

        # 同步位置大小到 target widget
        self._sync_geometry()
        # 绑定 target 和主窗口的 Configure 事件，移动/缩放时同步
        if not self._bound:
            self.target.bind("<Configure>", lambda e: self._sync_geometry(), add="+")
            self._toplevel.bind("<Configure>", lambda e: self._sync_geometry(), add="+")
            self._bound = True

    def hide(self):
        '''隐藏并销毁遮罩窗口。'''
        if self.window is not None:
            try:
                if self._bound:
                    self.target.unbind("<Configure>")
                    self._toplevel.unbind("<Configure>")
                    self._bound = False
            except Exception:
                pass
            self.window.destroy()
            self.window = None

    def _sync_geometry(self):
        '''同步遮罩窗口位置和大小到 target widget 的屏幕坐标。'''
        if self.window is None:
            return
        self.target.update_idletasks()
        x = self.target.winfo_rootx()
        y = self.target.winfo_rooty()
        w = self.target.winfo_width()
        h = self.target.winfo_height()
        try:
            self.window.geometry(f"{w}x{h}+{x}+{y}")
            self.window.lift()
        except tk.TclError:
            pass


class DisplayItem(ctk.CTkFrame):
    '''侧边栏显示器列表项：图标 + 名称（上方）+ 状态标签（下方）。支持选中高亮。'''
    def __init__(self, master, display_name, status="hdr",
                 font=UI_FONT_SIDEBAR, **kwargs):
        super().__init__(master, fg_color="transparent", corner_radius=6,
                         height=52, **kwargs)
        self.display_name = display_name
        self._status = status
        self._selected = False
        self.pack_propagate(False)

        # 显示器图标（emoji，兼容 Windows 10+ 内置 Segoe UI Emoji 字体）
        self.icon_label = ctk.CTkLabel(
            self, text="\U0001F5A5", font=("Segoe UI Emoji", 16),
            width=30, text_color=COLOR_TEXT_SECONDARY
        )
        self.icon_label.pack(side="left", padx=(8, 4), pady=(6, 0))

        # 右侧内容区（名称 + 状态标签纵向排列）
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, padx=(0, 8))

        # 第一行：名称
        self.name_label = ctk.CTkLabel(
            content, text=display_name, font=font,
            anchor="w", text_color=COLOR_TEXT_PRIMARY
        )
        self.name_label.pack(fill="x", anchor="w")

        # 第二行：HDR/SDR 状态标签（显示在名称下方，放大彩色突出可见性）
        status_text = "HDR" if status == "hdr" else "SDR"
        status_color = COLOR_BADGE_HDR if status == "hdr" else COLOR_BADGE_SDR
        self.status_label = ctk.CTkLabel(
            content, text=status_text, font=UI_FONT_BADGE_LG,
            text_color=status_color, anchor="w"
        )
        self.status_label.pack(fill="x", anchor="w", pady=(0, 2))

    def set_selected(self, selected):
        '''切换选中态。'''
        self._selected = selected
        if selected:
            self.configure(fg_color=COLOR_ACCENT)
            self.name_label.configure(text_color="white")
            self.icon_label.configure(text_color="white")
            self.status_label.configure(text_color="white")
        else:
            self.configure(fg_color="transparent")
            self.name_label.configure(text_color=COLOR_TEXT_PRIMARY)
            self.icon_label.configure(text_color=COLOR_TEXT_SECONDARY)
            # 恢复状态标签颜色
            status_color = COLOR_BADGE_HDR if self._status == "hdr" else COLOR_BADGE_SDR
            self.status_label.configure(text_color=status_color)
