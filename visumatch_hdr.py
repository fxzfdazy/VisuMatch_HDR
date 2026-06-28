# VisuMatch HDR — 基于 PCHIP 曲线拟合的 HDR 目视色彩匹配工具
# 衍生自 rwhc 项目 (https://github.com/forbxy/rwhc)，遵循 AGPL-3.0 许可证

"""VisuMatch HDR 应用入口。

启动后初始化 CustomTkinter 主题并打开主窗口。
业务逻辑见 core/，界面见 ui/，国际化见 i18n.py。
"""

from ui.theme import init_theme
from ui.main_window import MainWindow


def main():
    """初始化主题并启动主窗口事件循环。"""
    init_theme()
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
