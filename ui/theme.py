# VisuMatch HDR UI 主题配置模块
# 零色偏中性灰浅/深双色板，默认跟随 Windows 系统外观

import customtkinter as ctk


# === 颜色常量（(light, dark) 元组，自动随外观模式切换）===
COLOR_WINDOW_BG = ("#F2F2F2", "#1C1C1C")
COLOR_SIDEBAR_BG = ("#FAFAFA", "#222222")
COLOR_CARD_BG = ("#FFFFFF", "#2A2A2A")
COLOR_INPUT_BG = ("#F7F7F7", "#232323")
COLOR_HOVER = ("#F0F0F0", "#333333")
COLOR_BORDER = ("#E1E1E1", "#383838")
COLOR_BORDER_STRONG = ("#CCCCCC", "#4A4A4A")
COLOR_TRACK = ("#DCDCDC", "#3E3E3E")
COLOR_SWITCH_TRACK = ("#C4C4C4", "#4A4A4A")
COLOR_SEG_BG = ("#E4E4E4", "#2F2F2F")
COLOR_SEG_HOVER = ("#D6D6D6", "#3B3B3B")

COLOR_TEXT_PRIMARY = ("#1A1A1A", "#ECECEC")
COLOR_TEXT_SECONDARY = ("#6B6B6B", "#9A9A9A")
COLOR_HINT = COLOR_TEXT_SECONDARY

COLOR_ACCENT = ("#0A6CDB", "#3D8BFD")
COLOR_ACCENT_HOVER = ("#095CBE", "#2F7BF2")
COLOR_ACCENT_SOFT = ("#E7F0FC", "#233247")

# 通道与中性滑块配色
COLOR_NEUTRAL_SLIDER = ("#5A5A5A", "#A8A8A8")
COLOR_NEUTRAL_SLIDER_HOVER = ("#444444", "#C2C2C2")
COLOR_CHANNEL_R = ("#E5484D", "#E5484D")
COLOR_CHANNEL_R_HOVER = ("#CC383D", "#F05A5F")
COLOR_CHANNEL_G = ("#30A46C", "#30A46C")
COLOR_CHANNEL_G_HOVER = ("#268A59", "#3CB87C")
COLOR_CHANNEL_B = ("#3E63DD", "#3E63DD")
COLOR_CHANNEL_B_HOVER = ("#3152C2", "#5476E8")

# 底部操作按钮三态色（硬性约束：未调整全灰，调整后预览蓝/导出绿，预览中取消红）
COLOR_PREVIEW_ACTIVE = ("#E5484D", "#E5484D")
COLOR_PREVIEW_HOVER = ("#CC383D", "#D13B40")
COLOR_SUCCESS = ("#2EA043", "#2EA043")
COLOR_SUCCESS_HOVER = ("#268A38", "#278C3A")
COLOR_BTN_IDLE = ("#D2D2D2", "#454545")
COLOR_BTN_IDLE_HOVER = ("#C4C4C4", "#4F4F4F")
COLOR_BTN_IDLE_TEXT = ("#8A8A8A", "#8C8C8C")

# 状态徽章与告警色
COLOR_AMBER = ("#C68A00", "#D9A21B")
COLOR_BADGE_HDR_BG = ("#E3F5EC", "#1F3A2C")
COLOR_BADGE_HDR_TEXT = ("#1F8050", "#30A46C")
COLOR_BADGE_SDR_BG = ("#F0F0F0", "#2E2E2E")
COLOR_BADGE_SDR_TEXT = ("#6B6B6B", "#9A9A9A")


def init_theme():
    """初始化 CustomTkinter 主题：默认跟随系统，覆写为中性灰浅/深双色板。"""
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")

    theme = ctk.ThemeManager.theme

    theme["CTk"]["fg_color"] = list(COLOR_WINDOW_BG)
    theme["CTk"]["top_fg_color"] = list(COLOR_WINDOW_BG)
    theme["CTk"]["bg_color"] = list(COLOR_WINDOW_BG)

    theme["CTkToplevel"]["fg_color"] = list(COLOR_WINDOW_BG)
    theme["CTkToplevel"]["bg_color"] = list(COLOR_WINDOW_BG)

    theme["CTkFrame"]["fg_color"] = list(COLOR_CARD_BG)
    theme["CTkFrame"]["top_fg_color"] = list(COLOR_SIDEBAR_BG)
    theme["CTkFrame"]["border_color"] = list(COLOR_BORDER)

    theme["CTkLabel"]["text_color"] = list(COLOR_TEXT_PRIMARY)

    theme["CTkButton"]["fg_color"] = list(COLOR_ACCENT)
    theme["CTkButton"]["hover_color"] = list(COLOR_ACCENT_HOVER)
    theme["CTkButton"]["text_color"] = ["#FFFFFF", "#FFFFFF"]
    theme["CTkButton"]["text_color_disabled"] = list(COLOR_BTN_IDLE_TEXT)
    theme["CTkButton"]["border_color"] = list(COLOR_BORDER)

    theme["CTkSlider"]["fg_color"] = list(COLOR_TRACK)
    theme["CTkSlider"]["progress_color"] = list(COLOR_ACCENT)
    theme["CTkSlider"]["button_color"] = list(COLOR_ACCENT)
    theme["CTkSlider"]["button_hover_color"] = list(COLOR_ACCENT_HOVER)

    theme["CTkEntry"]["fg_color"] = list(COLOR_CARD_BG)
    theme["CTkEntry"]["border_color"] = list(COLOR_BORDER_STRONG)
    theme["CTkEntry"]["text_color"] = list(COLOR_TEXT_PRIMARY)
    theme["CTkEntry"]["placeholder_text_color"] = list(COLOR_TEXT_SECONDARY)

    theme["CTkCheckBox"]["fg_color"] = list(COLOR_ACCENT)
    theme["CTkCheckBox"]["hover_color"] = list(COLOR_ACCENT_HOVER)
    theme["CTkCheckBox"]["checkmark_color"] = ["#FFFFFF", "#FFFFFF"]
    theme["CTkCheckBox"]["text_color"] = list(COLOR_TEXT_PRIMARY)
    theme["CTkCheckBox"]["border_color"] = list(COLOR_BORDER_STRONG)

    theme["CTkSwitch"]["fg_color"] = list(COLOR_SWITCH_TRACK)
    theme["CTkSwitch"]["progress_color"] = list(COLOR_ACCENT)
    theme["CTkSwitch"]["button_color"] = ["#FFFFFF", "#ECECEC"]
    theme["CTkSwitch"]["button_hover_color"] = ["#F5F5F5", "#FFFFFF"]
    theme["CTkSwitch"]["text_color"] = list(COLOR_TEXT_PRIMARY)

    theme["CTkSegmentedButton"]["fg_color"] = list(COLOR_SEG_BG)
    theme["CTkSegmentedButton"]["selected_color"] = list(COLOR_ACCENT)
    theme["CTkSegmentedButton"]["selected_hover_color"] = list(COLOR_ACCENT_HOVER)
    theme["CTkSegmentedButton"]["unselected_color"] = list(COLOR_SEG_BG)
    theme["CTkSegmentedButton"]["unselected_hover_color"] = list(COLOR_SEG_HOVER)
    theme["CTkSegmentedButton"]["text_color"] = list(COLOR_TEXT_PRIMARY)
    theme["CTkSegmentedButton"]["text_color_disabled"] = list(COLOR_BTN_IDLE_TEXT)

    theme["CTkScrollbar"]["fg_color"] = list(COLOR_WINDOW_BG)
    theme["CTkScrollbar"]["button_color"] = list(COLOR_BORDER)
    theme["CTkScrollbar"]["button_hover_color"] = list(COLOR_TEXT_SECONDARY)


def resolve_color(color):
    """将 (light, dark) 颜色元组解析为当前外观模式对应的单色字符串。"""
    if isinstance(color, (tuple, list)):
        mode = ctk.get_appearance_mode()
        return color[0] if mode == "Light" else color[1]
    return color


def theme_color(widget_key, color_key):
    """获取 CTk ThemeManager 中指定控件键在当前外观模式下的单色值。"""
    return resolve_color(ctk.ThemeManager.theme[widget_key][color_key])


# === 字体常量 ===
UI_FONT = ("Microsoft YaHei UI", 13)
UI_FONT_BOLD = ("Microsoft YaHei UI", 13, "bold")
UI_FONT_SMALL = ("Microsoft YaHei UI", 11)
UI_FONT_SMALL_BOLD = ("Microsoft YaHei UI", 11, "bold")
UI_FONT_TITLE = ("Microsoft YaHei UI", 15, "bold")
UI_FONT_HEADER = ("Microsoft YaHei UI", 16, "bold")
UI_FONT_MONO = ("Consolas", 12)
UI_FONT_SIDEBAR_TITLE = ("Microsoft YaHei UI", 11, "bold")
UI_FONT_SIDEBAR = ("Microsoft YaHei UI", 12, "bold")
UI_FONT_BADGE = ("Microsoft YaHei UI", 11, "bold")
UI_FONT_MODULE_TITLE = ("Microsoft YaHei UI", 14, "bold")

# === 应用版本号 ===
APP_VERSION = "v1.2.0"  # 发版时手动更新

# === 布局常量 ===
WINDOW_SIZE = "1020x710"
WINDOW_MIN_W = 920
WINDOW_MIN_H = 650
SIDEBAR_WIDTH = 236
