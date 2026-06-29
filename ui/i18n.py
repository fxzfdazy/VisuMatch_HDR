# VisuMatch HDR 国际化模块

# 默认中文，用户可通过侧边栏下拉框手动切换
LANG = "zh"

# 英文翻译表（key 为中文原文，value 为英文）
TRANSLATIONS = {
    "en": {
        "VisuMatch HDR": "VisuMatch HDR",
        "警告": "Warning",
        "请先选择显示器": "Please select a monitor first",
        "选择显示器:": "Select display:",

        # 模块标题（新布局，去掉序号前缀）
        "亮度信息": "Brightness Info",
        "白平衡": "White Balance",
        "饱和度": "Saturation",
        "灰阶曲线": "Grayscale Curve",

        # 滑块标签
        "最小亮度 (黑位):": "Min luminance (black):",
        "峰值亮度 (10%):": "Peak luminance (10%):",
        "全屏亮度 (100%):": "Full-frame luminance (100%):",
        "红色增益:": "Red Gain:",
        "绿色增益:": "Green Gain:",
        "蓝色增益:": "Blue Gain:",
        "全局饱和:": "Global Saturation:",
        "红色饱和:": "Red Saturation:",
        "绿色饱和:": "Green Saturation:",
        "蓝色饱和:": "Blue Saturation:",

        # 灰阶
        "针对特定亮度级别进行修正 (0=黑, 1023=白)。\n建议：修正中间灰(512)时，在附近(如256, 768)也添加点以锁定范围。": "Adjust specific luminance levels (0=black, 1023=white).\nTip: when fixing mid-gray (512), add nearby points (e.g. 256, 768) to lock the range.",
        "针对特定亮度级别进行修正 (0=黑, 1023=白)。": "Adjust specific luminance levels (0=black, 1023=white).",
        "灰阶": "Gray",
        "添加控制点": "Add control point",
        "输入灰阶级数 (1-1022):": "Enter gray level (1-1022):",
        "无法移除端点 (0 或 1023)。": "Cannot remove endpoints (0 or 1023).",
        "添加控制点 (+)": "Add Point (+)",
        "移除点 (-)": "Remove Point (-)",
        "选中点红色:": "Selected Red:",
        "选中点绿色:": "Selected Green:",
        "选中点蓝色:": "Selected Blue:",

        # 按钮
        "预览": "Preview",
        "取消预览": "Cancel Preview",
        "导出配置": "Export Profile",
        "保存并退出": "Save & Exit",
        "导出 ICC 文件": "Export ICC File",

        # 侧边栏
        "语言": "Language",
        "已检测显示器": "Detected Displays",
        "应用为默认色彩配置文件": "Apply as default color profile",

        # 状态
        "HDR": "HDR",
        "SDR": "SDR",

        # SDR 提醒（含换行符，与 main_window.py 中的 key 完全一致）
        "当前为 SDR 显示器\n校准功能仅在 HDR 模式下可用": "SDR display detected.\nCalibration is only available in HDR mode.",

        # 其他
        "成功": "Success",
        "ICC 已导出并应用为默认配置文件": "ICC exported and applied as default profile",
        "ICC 已导出": "ICC exported",
        "错误": "Error",
        "保存 ICC 文件失败，请查看日志": "Failed to export ICC file, please check the logs",
        "生成预览失败，请查看日志": "Failed to generate preview, please check the logs",
    }
}

def _(s):
    """翻译函数：根据当前 LANG 返回对应文案，未匹配则返回原文。"""
    if LANG == "zh":
        return s
    return TRANSLATIONS.get("en", {}).get(s, s)


def set_lang(lang):
    """设置全局语言变量。"""
    global LANG
    LANG = lang


def get_lang():
    """返回当前语言变量值。"""
    return LANG
