# VisuMatch HDR

VisuMatch HDR —— Windows 11 下的 HDR 目视校色工具 —— a visual HDR color-matching tool for Windows

针对当前多数显示器开启 HDR 后 OSD 菜单被锁定、无法调节色温的痛点，我做了这款工具。它能在 HDR 模式下生成并加载自定义校色文件，让用户在无需专业校色仪器的情况下，仅凭肉眼即可对显示器的白平衡与色彩饱和度进行调整。

## 功能

- **亮度信息**：设置最小亮度（黑位）、峰值亮度（10% 窗口）、全屏亮度（100% 窗口）作为 HDR 元数据
- **全局白平衡 & 饱和度**：R/G/B 增益、全局饱和度、R/G/B 独立饱和度，基于 BT.2020 基底计算 3x3 XYZ 调整矩阵
- **灰阶曲线拟合**：在 0-1023 灰阶范围内添加任意控制点，使用 PCHIP 单调三次插值生成平滑无过冲的 1D LUT 曲线
- **实时预览**：生成临时 ICC 并立即应用到选中显示器，方便的随时调整色彩配置。
- **保存 ICC**：满意后可保存为独立 ICC 文件，并可选应用为系统默认配置文件

## 运行环境

- 建议win11 > 22h2
- Python 3.x
- 仅需第三方库：`numpy`、`customtkinter`

## 安装依赖

```bat
pip install -r requirements.txt
```

## 运行方式

在命令行执行：`python visumatch_hdr.py`

## 使用说明

1. 启动后左边选择目标显示器
2. 可切换 中文 / English
3. 调整「亮度信息」滑块设置 HDR 亮度元数据
4. 调整「白平衡」滑块调整色温，建议用身边的手机平板作为参考
5. 如果显示器有明显过饱和可调整「饱和度」滑块进行修正
6. 「灰阶曲线」功能针对灰平衡做的不好的显示器校准用，默认即可
7. 点击「预览」实时查看效果
8. 不满意可直接调整数值再次点击「预览」或 点击「取消预览」恢复默认状态。
9. 满意后点击「导出配置」保存 ICC 文件（可勾选「应用为默认色彩配置文件」）

> 注意：仅 HDR 显示器可操作。SDR 下操作区会禁用。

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
│   ├── components.py        # 可复用组件（滑块行/卡片/提醒条）
│   ├── theme.py             # 主题与字体配置
│   └── i18n.py              # 国际化（中英文）
├── data/
│   └── hdr_empty.icc        # 基础 ICC 模板
├── docs/
│   └── backend_api.md       # 后端接口说明文档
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

VisuMatch HDR —— Windows 11 下的 HDR 目视校色工具 —— a visual HDR color-matching tool for Windows

Most monitors lock their OSD menus when HDR is enabled, making it impossible to adjust color temperature. This tool addresses that by generating and loading a custom color profile under HDR mode, letting you adjust white balance and color saturation by eye — no calibration instrument required.

## Features

- **Luminance Info**: set minimum luminance (black level), peak luminance (10% window), and full-screen luminance (100% window) as HDR metadata
- **Global White Balance & Saturation**: R/G/B gains, global saturation, and per-channel R/G/B saturation, computing a 3x3 XYZ adjustment matrix based on the BT.2020 base
- **Grayscale Curve Fitting**: add arbitrary control points across the 0-1023 grayscale range; PCHIP monotonic cubic interpolation produces a smooth 1D LUT curve without overshoot
- **Real-time Preview**: generate a temporary ICC profile and apply it to the selected display instantly, so you can tweak the color profile on the fly
- **Export ICC**: once satisfied, export to a standalone ICC file, optionally applying it as the system default profile

## Requirements

- Windows 11 22H2 or later recommended
- Python 3.x
- Third-party libraries: `numpy`, `customtkinter`

## Installation

```bat
pip install -r requirements.txt
```

## Usage

Run from the command line: `python visumatch_hdr.py`

## How to Use

1. Select the target display on the left after launch
2. Switch between 中文 / English
3. Adjust the "Luminance Info" sliders to set HDR luminance metadata
4. Adjust the "White Balance" sliders to tune color temperature — a phone or tablet nearby makes a good reference
5. If the display looks obviously oversaturated, use the "Saturation" sliders to correct it
6. The "Grayscale Curve" feature is for displays with poor gray balance — leave it at default if not needed
7. Click "Preview" to see the effect in real time
8. Not satisfied? Adjust the values and click "Preview" again, or click "Cancel Preview" to restore the default state
9. When happy, click "Export" to save an ICC file (optionally check "Apply as default color profile")

> Note: only HDR displays can be operated on. Under SDR the operation area is disabled.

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
│   ├── components.py        # reusable components (slider row / card / banner)
│   ├── theme.py             # theme and font configuration
│   └── i18n.py              # internationalization (Chinese / English)
├── data/
│   └── hdr_empty.icc        # base ICC template
├── docs/
│   └── backend_api.md       # backend API documentation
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
