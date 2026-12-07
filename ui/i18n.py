# VisuMatch HDR 国际化模块

# 默认中文，用户可通过侧边栏分段按钮手动切换
LANG = "zh"

# 英文翻译表（key 为中文原文，value 为英文）
TRANSLATIONS = {
    "en": {
        "VisuMatch HDR": "VisuMatch HDR",
        "HDR 目视校色": "Visual HDR Calibration",
        "警告": "Warning",
        "请先选择显示器": "Please select a monitor first",

        # 侧边栏
        "显示器": "Displays",
        "显示器 {n}": "Display {n}",
        "主显示器": "Primary",
        "预览中": "Previewing",
        "主题": "Theme",
        "自动": "Auto",
        "浅色": "Light",
        "深色": "Dark",
        "Language": "Language",

        # 顶部状态栏
        "HDR": "HDR",
        "SDR": "SDR",
        "未修改": "Unmodified",
        "{n} 项修改 · 未预览": "{n} changed · Not previewed",
        "● 预览中": "● Previewing",
        "● 预览中 · 有新修改": "● Previewing · Unapplied changes",
        "↺ 全部重置": "↺ Reset All",
        "重置": "Reset",

        # 模块标题与提示
        "亮度信息": "Luminance Info",
        "HDR 亮度元数据，按显示器规格填写（0–10000 nit）": "HDR luminance metadata per display spec (0–10000 nit)",
        "最低亮度": "Min Luminance",
        "黑位": "Black level",
        "峰值亮度": "Peak Luminance",
        "10% 窗口": "10% window",
        "全屏亮度": "Full-screen",
        "100% 窗口": "100% window",
        "全屏亮度高于峰值亮度": "Full-screen exceeds peak luminance",
        "最低亮度不低于有效亮度": "Min luminance is not below active luminance",

        "白平衡": "White Balance",
        "建议对照手机/平板白场": "Match against a reference screen",
        "提示：双击任意参数标签可恢复默认值": "Tip: double-click any label to reset to default",
        "饱和度": "Saturation",
        "显示器过饱和时再调": "Adjust if display is oversaturated",
        "全局": "Global",
        "R 红色": "R Red",
        "G 绿色": "G Green",
        "B 蓝色": "B Blue",

        # 灰阶曲线
        "灰阶曲线": "Grayscale Curve",
        "高级": "Advanced",
        "已停用": "Disabled",
        "已修改": "Modified",
        "修正各亮度级别的灰平衡，多数显示器无需调整": "Fine-tune gray balance across luminance levels; optional for most displays",
        "启用曲线": "Enable Curve",
        "重置曲线": "Reset Curve",
        "灰阶 {lvl}": "Gray {lvl}",
        "＋ 添加控制点": "+ Add Point",
        "添加": "Add",
        "取消": "Cancel",
        "端点不可删除": "Endpoint locked",
        "删除此点": "Delete Point",
        "输入 1-1022": "1-1022",

        # SDR 引导卡片
        "此显示器未开启 HDR": "HDR is not enabled on this display",
        "VisuMatch 通过 Windows HDR 色彩管理（MHC2）工作。\n请在系统设置中为该显示器打开「使用 HDR」，然后点击重新检测。": "VisuMatch works via Windows HDR color management (MHC2).\nEnable 'Use HDR' for this display in Windows Settings, then click Redetect.",
        "打开 Windows 显示设置": "Open Windows Display Settings",
        "重新检测": "Redetect",
        "未检测到可用显示器": "No displays detected",

        # 底部操作栏与状态提示
        "导出后设为系统默认": "Set as system default on export",
        "取消预览": "Cancel Preview",
        "预览": "Preview",
        "更新预览": "Update Preview",
        "导出 ICC…": "Export ICC…",
        "导出 ICC 文件": "Export ICC File",
        "打开所在文件夹": "Open Folder",
        "仅 HDR 显示器可校色": "Calibration is only available on HDR displays",
        "调整任意参数后即可预览效果": "Adjust any parameter to preview",
        "参数已修改，点击「预览」在显示器上查看效果": "Parameters modified — click Preview to apply",
        "预览已应用到 {name}，关闭程序时会自动撤销": "Preview active on {name}; auto-reverted on exit",
        "预览后参数又有改动，点击「更新预览」同步到显示器": "Changes made since preview — click Update Preview",
        "已撤销上一台显示器的预览": "Reverted preview on previous display",
        "已导出 {filename} 并设为系统默认": "Exported {filename} and set as system default",
        "已导出 {filename}": "Exported {filename}",
        "生成预览失败，请查看日志": "Failed to generate preview; check logs",
        "保存 ICC 文件失败，请查看日志": "Failed to export ICC file; check logs",
        "错误": "Error",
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
