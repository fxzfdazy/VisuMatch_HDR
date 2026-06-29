# VisuMatch HDR UI 主题配置模块
# 白底 + 蓝色系强调色配色

import customtkinter as ctk


def init_theme():
    """初始化 CustomTkinter 主题：白底蓝色配色，覆写亮色模式色值。"""
    ctk.set_appearance_mode("Light")
    ctk.set_default_color_theme("blue")

    # 覆写亮色模式（索引 [0]）的色值
    theme = ctk.ThemeManager.theme

    # 窗口/顶层背景
    theme["CTk"]["fg_color"] = ["#F3F3F3", "#1a1a2e"]
    theme["CTk"]["top_fg_color"] = ["#F3F3F3", "#1a1a2e"]
    theme["CTk"]["bg_color"] = ["#F3F3F3", "#1a1a2e"]

    # 顶层窗口
    theme["CTkToplevel"]["fg_color"] = ["#F3F3F3", "#1a1a2e"]
    theme["CTkToplevel"]["bg_color"] = ["#F3F3F3", "#1a1a2e"]

    # Frame
    theme["CTkFrame"]["fg_color"] = ["#FFFFFF", "#1f2940"]
    theme["CTkFrame"]["top_fg_color"] = ["#F3F3F3", "#16213e"]
    theme["CTkFrame"]["border_color"] = ["#E5E5E5", "#2a3a5c"]

    # Label
    theme["CTkLabel"]["text_color"] = ["#1A1A1A", "#e8e8ed"]

    # 按钮
    theme["CTkButton"]["fg_color"] = ["#0078D4", "#0078D4"]
    theme["CTkButton"]["hover_color"] = ["#106EBE", "#1aa3f0"]
    theme["CTkButton"]["text_color"] = ["#FFFFFF", "#FFFFFF"]
    theme["CTkButton"]["border_color"] = ["#005A9E", "#005A9E"]

    # 滑块 — 深色操纵杆 + 浅色轨道，白色背景下清晰可辨
    theme["CTkSlider"]["fg_color"] = ["#E0E0E0", "#2a3a5c"]
    theme["CTkSlider"]["progress_color"] = ["#0078D4", "#0078D4"]
    theme["CTkSlider"]["button_color"] = ["#005A9E", "#0078D4"]
    theme["CTkSlider"]["button_hover_color"] = ["#004C87", "#106EBE"]

    # 输入框
    theme["CTkEntry"]["fg_color"] = ["#FFFFFF", "#1f2940"]
    theme["CTkEntry"]["border_color"] = ["#E5E5E5", "#2a3a5c"]
    theme["CTkEntry"]["text_color"] = ["#1A1A1A", "#e8e8ed"]

    # 下拉菜单
    theme["CTkOptionMenu"]["fg_color"] = ["#FFFFFF", "#1f2940"]
    theme["CTkOptionMenu"]["button_color"] = ["#F3F3F3", "#16213e"]
    theme["CTkOptionMenu"]["button_hover_color"] = ["#E5E5E5", "#1f2940"]
    theme["CTkOptionMenu"]["text_color"] = ["#1A1A1A", "#e8e8ed"]

    # 复选框
    theme["CTkCheckBox"]["fg_color"] = ["#0078D4", "#0078D4"]
    theme["CTkCheckBox"]["hover_color"] = ["#106EBE", "#1aa3f0"]
    theme["CTkCheckBox"]["checkmark_color"] = ["#FFFFFF", "#FFFFFF"]
    theme["CTkCheckBox"]["text_color"] = ["#1A1A1A", "#e8e8ed"]

    # 滚动条
    theme["CTkScrollbar"]["fg_color"] = ["#E5E5E5", "#2a3a5c"]
    theme["CTkScrollbar"]["button_color"] = ["#CCCCCC", "#3a4a6c"]
    theme["CTkScrollbar"]["button_hover_color"] = ["#BBBBBB", "#4a5a7c"]


def theme_color(widget_key, color_key):
    """获取当前外观模式下的单色值。

    CTk 主题颜色为 (light, dark) 元组，此函数根据当前模式返回对应的单色字符串。
    用于 tkinter 原生控件（如 tk.Listbox）需要纯色字符串的场景。
    """
    color = ctk.ThemeManager.theme[widget_key][color_key]
    if isinstance(color, (tuple, list)):
        mode = ctk.get_appearance_mode()  # "Light" 或 "Dark"
        return color[0] if mode == "Light" else color[1]
    return color


# === 字体常量 ===
UI_FONT = ("Microsoft YaHei UI", 13)
UI_FONT_BOLD = ("Microsoft YaHei UI", 13, "bold")
UI_FONT_SMALL = ("Microsoft YaHei UI", 11)
UI_FONT_TITLE = ("Microsoft YaHei UI", 15, "bold")
UI_FONT_MONO = ("Consolas", 13)
UI_FONT_SIDEBAR_TITLE = ("Microsoft YaHei UI", 12, "bold")
UI_FONT_SIDEBAR = ("Microsoft YaHei UI", 12)
UI_FONT_BADGE = ("Microsoft YaHei UI", 10, "bold")
UI_FONT_BADGE_LG = ("Microsoft YaHei UI", 12, "bold")
UI_FONT_MODULE_TITLE = ("Microsoft YaHei UI", 14, "bold")

# === 颜色常量 ===
COLOR_WINDOW_BG = "#F3F3F3"        # 窗口背景
COLOR_SIDEBAR_BG = "#FFFFFF"       # 纯白侧边栏
COLOR_CARD_BG = "#FFFFFF"          # 白色卡片
COLOR_BORDER = "#E5E5E5"          # 分割线
COLOR_ACCENT = "#0078D4"           # 强调色 — 按钮、滑块、选中态
COLOR_ACCENT_HOVER = "#106EBE"     # 按钮悬停
COLOR_PREVIEW_ACTIVE = "#E81123"   # 预览中警告红
COLOR_PREVIEW_HOVER = "#C50F1F"    # 预览中悬停红
COLOR_SUCCESS = "#107C10"        # 成功绿 — 导出按钮激活态
COLOR_SUCCESS_HOVER = "#0E6B0E"  # 导出按钮激活悬停
COLOR_BTN_IDLE = "#B0B0B0"       # 灰色不可用态背景（仅视觉，非 disabled）
COLOR_BTN_IDLE_HOVER = "#9A9A9A" # 灰色态悬停
COLOR_BADGE_HDR = "#107C10"        # 成功绿
COLOR_BADGE_SDR = "#E81123"        # 错误红
COLOR_TEXT_PRIMARY = "#1A1A1A"     # 主文字
COLOR_TEXT_SECONDARY = "#616161"    # 辅助文字
COLOR_SDR_BANNER_FG = "#FFFFFF"    # SDR 提醒白色文字
COLOR_SDR_BANNER_BG = "#C42B1C"    # SDR 提醒红色背景
COLOR_SEPARATOR = "#E5E5E5"         # 分隔线
COLOR_HINT = "#616161"              # 提示文字

# === 应用版本号 ===
APP_VERSION = "v1.1.0"  # 发版时手动更新

# === 布局常量 ===
WINDOW_SIZE = "980x680"
SIDEBAR_WIDTH = 200
CARD_PADX = 10
CARD_PADY = 10
SLIDER_LABEL_WIDTH = 14             # 标签宽度（字符数），适应更宽布局
SLIDER_ENTRY_WIDTH = 10             # 数值输入框宽度（字符数）
SECTION_PADY = 8
