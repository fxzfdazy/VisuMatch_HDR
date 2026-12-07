# VisuMatch HDR
 Windows 下的 HDR 目视校色工具 —— a visual HDR color-matching tool for Windows
![VisuMatch HDR](docs/assets/screenshot.png)

针对当前多数显示器开启 HDR 后 OSD 菜单被锁定、无法调节色温的痛点，我做了这款工具。它能在 HDR 模式下生成并加载自定义校色文件，让用户在无需专业校色仪器的情况下，仅凭肉眼即可对显示器的白平衡与色彩饱和度进行调整。

## 功能

- **亮度信息**：直接输入最小亮度（黑位）、峰值亮度（10% 窗口）、全屏亮度（100% 窗口）作为 HDR 元数据（0–10000 nit）
- **全局白平衡 & 饱和度**：可单独调整 R/G/B 白平衡增益（自动防高光削波归一化）、全局饱和度及 R/G/B 独立通道饱和度
- **灰阶曲线**：默认停用防误触，开启后可在 0-1023 灰阶范围内添加任意控制点，实时预览平滑的 PCHIP 校准曲线
- **主题与语言**：支持自动跟随系统 / 浅色 / 深色中性灰主题，以及中英文实时切换
- **实时预览**：生成临时 ICC 并立即应用到选中显示器，方便随时调整色彩配置
- **保存 ICC**：满意后可保存为独立 ICC 文件，并可选应用为系统默认配置文件

## 运行环境

- 建议 Windows 11 22H2 及以上
- Python 3.x
- 第三方库：`numpy`、`customtkinter`、`Pillow`

## 安装依赖

```bat
pip install -r requirements.txt
```

## 运行方式

在命令行执行：`python visumatch_hdr.py`

## 使用说明

1. 启动后在左侧选择目标显示器
2. 左下角可切换主题（自动 / 浅色 / 深色）与语言（中文 / English）
3. 在顶部「亮度信息」填写显示器 HDR 亮度元数据（0–10000 nit）
4. 调整「白平衡」滑块调整色温，建议用身边的手机或平板白场作为参考
5. 如果显示器有明显过饱和可调整「饱和度」滑块进行修正：整体偏艳优先调「全局」，单色偏艳再微调 R/G/B（注：采用亮度守恒的 2D 色度投影，严格锁死白点与画面亮度；受 Windows MHC2 仅支持 3×3 线性矩阵限制，单通道调节时另两通道会有极轻微的几何联动，属正常现象）
6. 「灰阶曲线」默认停用，仅在显示器灰平衡不佳时打开「启用曲线」开关调整
7. 点击「预览」实时查看效果
8. 不满意可直接调整数值再次点击「更新预览」，或点击「取消预览」恢复默认状态
9. 满意后点击「导出 ICC…」保存 ICC 文件（可勾选「导出后设为系统默认」）

> 注意：仅 HDR 显示器可操作。SDR 显示器下主区域会显示引导卡片，可一键打开 Windows 显示设置并在开启 HDR 后点击「重新检测」。

## 文件结构

```
VisuMatch_HDR/
├── visumatch_hdr.py         # 主程序入口
├── core/                    # 业务层（色彩数学/显示器/校准/底层IO）
│   ├── color_math.py        # 色彩数学（PCHIP/PQ/矩阵/LUT）
│   ├── display_manager.py   # 显示器管理与 ICC 安装/卸载
│   ├── calibration.py       # 校准流程编排（预览/取消/保存）
│   ├── icc_rw.py            # ICC profile 读写模块
│   └── win_display.py       # Windows 显示器与 ICC 管理（ctypes）
├── ui/                      # 界面层（CustomTkinter）
│   ├── main_window.py       # 主窗口构建与事件绑定
│   ├── components.py        # 可复用组件（滑块行/亮度输入/卡片/曲线图）
│   ├── theme.py             # 主题与字体配置
│   └── i18n.py              # 国际化（中英文）
├── data/
│   └── hdr_empty.icc        # 基础 ICC 模板
├── docs/
│   └── project/             # 项目文档（架构 / 接口）
├── requirements.txt         # Python 依赖清单
├── .gitignore
├── LICENSE                  # AGPL-3.0 许可证
└── README.md
```

## 来源与许可证

本工具从 [rwhc](https://github.com/forbxy/rwhc) 项目（AGPL-3.0）衍生而来，作为独立可维护的工具。

基于 AGPL-3.0 许可证要求，本项目继续采用 AGPL-3.0 开源。详见 [LICENSE](LICENSE)

原作者：forbxy / hack3r41  
衍生维护：fxzfdazy

---

# VisuMatch HDR
Windows 下的 HDR 目视校色工具 —— a visual HDR color-matching tool for Windows

Most monitors lock their OSD menus when HDR is enabled, making it impossible to adjust color temperature. This tool addresses that by generating and loading a custom color profile under HDR mode, letting you adjust white balance and color saturation by eye — no calibration instrument required.

## Features

- **Luminance Info**: directly enter minimum luminance (black level), peak luminance (10% window), and full-screen luminance (100% window) as HDR metadata (0–10000 nit)
- **Global White Balance & Saturation**: adjustable R/G/B white balance gains (auto-normalized to prevent highlight clipping), global saturation, and per-channel R/G/B saturation
- **Grayscale Curve**: disabled by default to prevent accidental edits; enable to add arbitrary control points across 0-1023 with a live PCHIP curve preview
- **Themes & Languages**: neutral-gray Auto (System) / Light / Dark themes and instant Chinese / English switching
- **Real-time Preview**: generate a temporary ICC profile and apply it to the selected display instantly, so you can tweak the color profile on the fly
- **Save ICC**: once satisfied, save to a standalone ICC file, optionally applying it as the system default profile

## Requirements

- Windows 11 22H2 or later recommended
- Python 3.x
- Third-party libraries: `numpy`, `customtkinter`, `Pillow`

## Installation

```bat
pip install -r requirements.txt
```

## Usage

Run from the command line: `python visumatch_hdr.py`

## How to Use

1. Select the target display on the left after launch
2. Switch Theme (Auto / Light / Dark) and Language (中文 / English) at the bottom-left
3. Enter your display's HDR luminance metadata in "Luminance Info" (0–10000 nit)
4. Adjust the "White Balance" sliders to tune color temperature — a phone or tablet white screen nearby makes a good reference
5. If the display looks obviously oversaturated, use the "Saturation" sliders to correct it: start with "Global" for overall oversaturation, then fine-tune R/G/B if a single primary stands out (note: uses luminance-preserving 2D chromaticity projection that locks both white point and luminance; because Windows MHC2 uses a 3×3 linear matrix rather than a 3D LUT, adjusting one channel introduces slight geometric coupling on the other two, which is expected)
6. "Grayscale Curve" is disabled by default — toggle "Enable Curve" only if your display needs gray balance correction
7. Click "Preview" to see the effect in real time
8. Not satisfied? Adjust the values and click "Update Preview", or click "Cancel Preview" to restore the default state
9. When happy, click "Export ICC…" to save an ICC file (optionally check "Set as system default on export")

> Note: only HDR displays can be calibrated. Under SDR, a guide card is shown with shortcuts to open Windows Display Settings and redetect displays after enabling HDR.

## File Structure

```
VisuMatch_HDR/
├── visumatch_hdr.py         # main entry point
├── core/                    # business layer (color math / display / calibration / low-level IO)
│   ├── color_math.py        # color math (PCHIP / PQ / matrix / LUT)
│   ├── display_manager.py   # display management and ICC install/uninstall
│   ├── calibration.py       # calibration flow orchestration (preview / cancel / save)
│   ├── icc_rw.py            # ICC profile read/write module
│   └── win_display.py       # Windows display and ICC management (ctypes)
├── ui/                      # UI layer (CustomTkinter)
│   ├── main_window.py       # main window construction and event binding
│   ├── components.py        # reusable components (slider row / luminance input / card / curve view)
│   ├── theme.py             # theme and font configuration
│   └── i18n.py              # internationalization (Chinese / English)
├── data/
│   └── hdr_empty.icc        # base ICC template
├── docs/
│   └── project/             # project docs (architecture / API)
├── requirements.txt         # Python dependencies
├── .gitignore
├── LICENSE                  # AGPL-3.0 license
└── README.md
```

## Origin & License

This tool is derived from the [rwhc](https://github.com/forbxy/rwhc) project (AGPL-3.0) as a standalone, maintainable tool.

As required by AGPL-3.0, this project continues to be open-sourced under AGPL-3.0. See [LICENSE](LICENSE) for details

Original authors: forbxy / hack3r41  
Derived maintainer: fxzfdazy
