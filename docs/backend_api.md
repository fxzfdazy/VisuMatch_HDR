# VisuMatch HDR 后端接口说明文档

本文档描述 VisuMatch_HDR 项目 `core/` 业务层与 `ui/i18n.py` 国际化层的公共接口，供 UI 层（`ui/`）或第三方调用方集成使用。UI 层通过 `CalibrationSession` / `DisplayManager` 调用硬件与色彩操作，`icc_rw` / `win_display` 作为底层基础设施位于 `core/` 内。

## 目录

- [架构概览](#架构概览)
- [模块依赖关系](#模块依赖关系)
- [core/color_math.py — 色彩数学](#corecolor_mathpy--色彩数学)
- [core/display_manager.py — 显示器管理](#coredisplay_managerpy--显示器管理)
- [core/calibration.py — 校准流程](#corecalibrationpy--校准流程)
- [ui/i18n.py — 国际化](#uii18npy--国际化)
- [数据结构说明](#数据结构说明)
- [典型调用流程](#典型调用流程)

---

## 架构概览

```
┌─────────────────────────────────────────┐
│  visumatch_hdr.py (入口)                │
│    └─ ui/main_window.py (MainWindow)    │
│         └─ ui/components.py (UI 组件)   │
│              └─ ui/theme.py (主题)      │
├─────────────────────────────────────────┤
│  core/calibration.py (CalibrationSession)│  ← 业务编排层
│       ├─ core/color_math.py (色彩数学)  │
│       └─ core/display_manager.py (显示器)│
├─────────────────────────────────────────┤
│  core/icc_rw.py (ICC 读写)  core/win_display.py   │  ← 底层硬件/文件
└─────────────────────────────────────────┘
```

**分层规则**：
- `core/` 不依赖任何 UI 模块（tkinter / customtkinter），含业务编排与底层基础设施
- `ui/` 通过 `CalibrationSession` / `DisplayManager` 调用硬件与色彩操作
- `ui/i18n.py` 仅依赖 UI 层，无外部第三方依赖

---

## 模块依赖关系

| 模块 | 依赖 |
|------|------|
| `ui/i18n.py` | 无 |
| `core/color_math.py` | `numpy` |
| `core/display_manager.py` | `core.win_display`（项目内置） |
| `core/calibration.py` | `core.color_math`, `core.display_manager`, `core.icc_rw` |
| `core/icc_rw.py` | `numpy` |
| `core/win_display.py` | `ctypes` |
| `ui/theme.py` | `customtkinter` |
| `ui/components.py` | `customtkinter`, `tkinter`, `ui.theme` |
| `ui/main_window.py` | 全部 `core/*`, `ui/*` |

---

## core/color_math.py — 色彩数学

纯函数模块，无状态，无副作用。所有计算均基于 SMPTE ST 2084 (PQ) 与 BT.2020 标准。

### 常数

| 名称 | 值 | 说明 |
|------|-----|------|
| `_PQ_M1` | 0.1593017578125 | PQ 解码指数常数 1 |
| `_PQ_M2` | 78.84375 | PQ 解码指数常数 2 |
| `_PQ_C1` | 0.8359375 | PQ 解码常数 C1 |
| `_PQ_C2` | 18.8515625 | PQ 解码常数 C2 |
| `_PQ_C3` | 18.6875 | PQ 解码常数 C3 |
| `_PQ_PEAK` | 10000.0 | PQ 参考峰值亮度（cd/m²） |

### 函数

#### `generate_pq_lut(target_len=4096) -> np.ndarray`

生成 PQ 域恒等 LUT（输入=输出），作为后续线性光域调整的输入基底。

- **参数**：`target_len` (int) — LUT 长度，默认 4096
- **返回**：`np.ndarray`，从 0 到 1 的等差数列，长度 `target_len`
- **用途**：当基础 ICC 无 LUT 数据时生成默认基底

#### `pq_decode(pq) -> np.ndarray`

PQ 码值 [0,1] → 线性光 [0,1]（相对 10000nit 峰值）。

- **参数**：`pq` (array_like) — PQ 码值，范围 [0,1]
- **返回**：`np.ndarray` — 线性光值，范围 [0,1]
- **公式**：`L = ((N^(-1/M2) - C1) / (C2 - C3*N^(-1/M2)))^(1/M1)`，其中 `N` 为输入 PQ 值

#### `pq_encode(linear) -> np.ndarray`

线性光 [0,1] → PQ 码值 [0,1]。

- **参数**：`linear` (array_like) — 线性光值，范围 [0,1]
- **返回**：`np.ndarray` — PQ 码值，范围 [0,1]
- **公式**：`N = ((C1 + C2*L^M1) / (1 + C3*L^M1))^M2`，其中 `L` 为输入线性光值

### 类：`PchipInterpolator`

PCHIP (Piecewise Cubic Hermite Interpolating Polynomial) 单调三次插值，保证色彩曲线平滑且无过冲。

#### `__init__(self, x, y)`
- **参数**：
  - `x` (array_like) — 控制点 x 坐标（如灰阶等级 0, 512, 1023）
  - `y` (array_like) — 控制点 y 值（如 RGB 缩放系数）
- **算法**：
  - 内部点导数：Fritsch-Carlson 加权调和平均
  - 端点导数：单边差分
  - 单调性修正：相邻点斜率为 0 时强制导数为 0

#### `__call__(self, x_new) -> np.ndarray`
- **参数**：`x_new` (array_like) — 待插值的 x 坐标
- **返回**：`np.ndarray` — 插值结果，形状与 `x_new` 一致

### 函数：`compute_adjustment_matrix(gains, sats, base_matrix) -> np.ndarray`

计算合成矩阵（饱和度 × 增益）并与基础矩阵组合，返回 3×3 XYZ 调整矩阵。

- **参数**：
  - `gains` (tuple) — `(r_gain, g_gain, b_gain)`，RGB 增益，典型范围 [0.5, 1.5]
  - `sats` (tuple) — `(global_sat, r_sat, g_sat, b_sat)`，全局饱和度与通道饱和度
  - `base_matrix` (np.ndarray 或 None) — 基础 3×3 矩阵，None 则用单位矩阵
- **返回**：`np.ndarray` — 3×3 最终调整矩阵
- **计算流程**：
  1. `gain_mat = diag(r_gain, g_gain, b_gain)`
  2. `sat_mat` — 基于 BT.2020 亮度系数 (Lr=0.2627, Lg=0.6780, Lb=0.0593) 的饱和度矩阵
  3. `rgb_adjustment = gain_mat @ sat_mat`
  4. `xyz_adjustment = bt2020_to_xyz @ rgb_adjustment @ xyz_to_bt2020`（基变换）
  5. `final_mat = xyz_adjustment @ base_matrix`
- **注意**：矩阵顺序为 `xyz_adjustment @ base_matrix`（用户调整在基础校准之后应用）

### 函数：`compute_lut(base_luts, gray_points) -> tuple`

计算 1D LUT（灰阶曲线），使用线性光域缩放保证滑块各亮度段灵敏度一致。

- **参数**：
  - `base_luts` (tuple) — `(base_lut_r, base_lut_g, base_lut_b)`，三个基础 LUT（np.ndarray 或 list，None 用默认 PQ LUT）
  - `gray_points` (dict) — `{level: [r_scale, g_scale, b_scale]}`，灰阶控制点
- **返回**：`tuple` — `(final_lut_r, final_lut_g, final_lut_b)`，三个 np.ndarray，已裁剪到 [0,1]
- **计算流程**：
  1. 三通道 LUT 长度对齐（取最小长度）
  2. PCHIP 插值生成 r_curve / g_curve / b_curve
  3. `linear = pq_decode(base_lut)` — 解码到线性光域
  4. `final = pq_encode(linear * curve)` — 线性光域缩放后编码回 PQ
  5. `np.clip(final, 0.0, 1.0)` — 裁剪防止溢出

---

## core/display_manager.py — 显示器管理

封装 Windows 显示器配置查询与 ICC profile 安装/卸载。

### 类：`DisplayManager`

#### `__init__(self)`
- 初始化并自动调用 `load_displays()` 加载所有显示器配置
- **属性**：`self.displays` (dict) — `{display_key: config_dict}`

#### `load_displays(self) -> dict`

加载所有显示器配置，返回人类可读 key 映射的配置字典。

- **返回**：`dict` — `{display_key: config_dict}`
- **display_key 格式**：`"{path_index}_{friendly_name}_{product_id}"`
- **config_dict 结构**：原始 `win_display.get_all_display_config()` 返回值基础上附加：
  - `monitor_rect` — 显示器矩形区域
  - `color_work_status` — 颜色工作状态，三选一：
    - `"sdr"` — SDR 模式
    - `"hdr"` — HDR 模式（advanced_color.enabled=True）
    - `"sdr_acm"` — SDR + 高级颜色模式（wide_color_enforced=True）
  - `pnp_device_id` — PNP 设备 ID

#### `set_icc(self, path, monitor_key)`

安装 ICC 文件并关联为指定显示器的默认配置文件。

- **参数**：
  - `path` (str) — ICC 文件完整路径
  - `monitor_key` (str) — `self.displays` 的 key
- **行为**：
  1. `install_icc(path)` — 安装到系统
  2. `cp_add_display_association(...)` — 关联到显示器，`set_as_default=True`
  3. HDR 显示器自动 `associate_as_advanced_color=True`

#### `clean_icc(self, name, monitor_key)`

卸载并删除指定 ICC。

- **参数**：
  - `name` (str) — ICC 名称（**不含** `.icc` 后缀）
  - `monitor_key` (str) — 显示器标识
- **行为**：`cp_remove_display_association` + `uninstall_icc(force=True)`

---

## core/calibration.py — 校准流程

校准流程编排层，封装应用预览、取消预览、保存 ICC 的完整生命周期。不依赖 UI。

### 类：`CalibrationSession`

#### `__init__(self, display_manager, icc_handle, base_mhc2)`

- **参数**：
  - `display_manager` (DisplayManager) — 显示器管理器实例
  - `icc_handle` (ICCProfile) — 已加载基础 ICC 的 ICCProfile 实例
  - `base_mhc2` (dict) — 基础 MHC2 数据，将深拷贝作为基线
- **属性**：
  - `self.dm` — DisplayManager 引用
  - `self.icc_handle` — ICCProfile 引用
  - `self.base_mhc2` — 基线 MHC2（深拷贝，不可变基线）
  - `self.MHC2` — 当前工作 MHC2（apply 时更新，cancel 时恢复为 base_mhc2）
  - `self.visual_preview_icc_name` — 当前预览 ICC 名称，None 表示无预览

#### `apply(self, params, monitor_key) -> bool`

应用校准预览：计算矩阵与 LUT，生成临时 ICC，安装到系统。

- **参数**：
  - `params` (dict) — 校准参数，结构见 [params 数据结构](#params-数据结构)
  - `monitor_key` (str) — 目标显示器标识
- **返回**：`bool` — True 成功，False 失败（异常已记录到日志）
- **流程**：
  1. `compute_adjustment_matrix(gains, sats, base_matrix)` 计算最终矩阵
  2. `compute_lut(base_luts, gray_points)` 计算三通道 LUT
  3. 更新 `self.MHC2`（matrix / red_lut / green_lut / blue_lut / entry_count / peak_luminance / min_luminance）
  4. 生成临时 ICC：`write_desc` + `write_XYZType("lumi", [[ff_nits]*3])` + `write_MHC2` + `rebuild` + `save`
  5. `dm.set_icc(path, monitor_key)` 安装
  6. 清理旧预览 ICC（如有）
- **lumi 写入惯例**：三分量等值写入全屏亮度 `[[ff_nits, ff_nits, ff_nits]]`，遵循 Windows 官方 HDR 校准工具惯例

#### `clean_preview(self, monitor_key)`

清理预览 ICC：卸载并删除临时文件。

- **参数**：`monitor_key` (str) — 显示器标识
- **行为**：若 `visual_preview_icc_name` 非空，则 `dm.clean_icc` + 删除临时文件，置空 `visual_preview_icc_name`

#### `cancel(self, monitor_key)`

取消预览：清理预览 ICC，恢复 MHC2 为 base_mhc2。

- **参数**：`monitor_key` (str)
- **流程**：`clean_preview` → `self.MHC2 = deepcopy(self.base_mhc2)` → `icc_handle.write_MHC2(self.MHC2)`

#### `save(self, path, params, monitor_key, apply_as_default=True) -> bool`

保存 ICC 到指定路径（可选应用为默认）。

- **参数**：
  - `path` (str) — 保存路径
  - `params` (dict) — 校准参数
  - `monitor_key` (str) — 显示器标识
  - `apply_as_default` (bool) — 是否应用为系统默认 profile，默认 True
- **返回**：`bool` — True 成功，False 失败
- **流程**：
  1. `self.apply(params, monitor_key)` — 重新应用确保数据最新
  2. `write_desc`（用文件名作为描述）
  3. `rebuild` + `save(path)`
  4. `clean_preview(monitor_key)` — 清理预览
  5. `if apply_as_default: dm.set_icc(path, monitor_key)`

---

## ui/i18n.py — 国际化

轻量国际化模块，中英文双语支持。

### 模块变量

- `LANG` (str) — 当前语言，`"zh"`（默认）或 `"en"`

### 函数

#### `_(s) -> str`

翻译函数，根据当前 `LANG` 返回对应文案。

- **参数**：`s` (str) — 中文原文
- **返回**：`str` — `LANG="zh"` 时返回原文；`LANG="en"` 时返回英文翻译，未匹配则返回原文

#### `set_lang(lang)`

设置全局语言。

- **参数**：`lang` (str) — `"zh"` 或 `"en"`

#### `get_lang() -> str`

返回当前语言。

- **返回**：`str` — `"zh"` 或 `"en"`

---

## 数据结构说明

### params 数据结构

`CalibrationSession.apply()` / `save()` 的 `params` 参数：

```python
{
    'gains': (r_gain, g_gain, b_gain),       # RGB 增益，float，典型 [0.5, 1.5]
    'sats': (global_sat, r_sat, g_sat, b_sat), # 饱和度，float，global [0.5,1.2]，通道 [0.0,1.5]
    'peak_nits': float,                       # 峰值亮度（10% 窗口），典型 100-4000
    'min_nits': float,                        # 最小亮度（黑位），典型 0-0.5
    'max_frame_nits': float,                  # 全屏亮度（100%），典型 100-1500
    'gray_points': {                          # 灰阶控制点
        0:    [r_scale, g_scale, b_scale],    # 必须包含端点 0
        512:  [r_scale, g_scale, b_scale],    # 可选中间点
        1023: [r_scale, g_scale, b_scale],    # 必须包含端点 1023
    },
}
```

### MHC2 数据结构

ICC profile 中的 MHC2 (Multi-Process Element) 数据：

```python
{
    'matrix': [m0, m1, ..., m8],   # 3×3 矩阵展平为 9 元素 list
    'red_lut': [v0, v1, ...],      # 红通道 LUT，长度 = entry_count
    'green_lut': [v0, v1, ...],    # 绿通道 LUT
    'blue_lut': [v0, v1, ...],     # 蓝通道 LUT
    'entry_count': int,            # LUT 长度，典型 4096
    'peak_luminance': float,       # 峰值亮度（cd/m²）
    'min_luminance': float,        # 最小亮度（cd/m²）
}
```

### config_dict 结构（DisplayManager.displays 的 value）

```python
{
    # 原始 win_display 返回字段
    'path_index': int,
    'source': {'id': ..., 'gdi_name': ..., ...},
    'target': {
        'device_path': str,
        'friendly_name': str,
        'advanced_color': {'enabled': bool, 'wide_color_enforced': bool},
        ...
    },
    'adapter_luid': {...},
    # 附加字段
    'monitor_rect': tuple,         # (x, y, w, h)
    'color_work_status': str,      # "sdr" / "hdr" / "sdr_acm"
    'pnp_device_id': str,
}
```

---

## 典型调用流程

### 流程 1：应用预览

```python
from core.display_manager import DisplayManager
from core.calibration import CalibrationSession
from core.icc_rw import ICCProfile

dm = DisplayManager()
icc_handle = ICCProfile("data/hdr_empty.icc")
base_mhc2 = icc_handle.read_all()["MHC2"]
session = CalibrationSession(dm, icc_handle, base_mhc2)

monitor_key = list(dm.displays.keys())[0]
params = {
    'gains': (1.0, 1.0, 1.0),
    'sats': (1.0, 1.0, 1.0, 1.0),
    'peak_nits': 600.0,
    'min_nits': 0.005,
    'max_frame_nits': 400.0,
    'gray_points': {0: [1,1,1], 1023: [1,1,1]},
}
session.apply(params, monitor_key)
```

### 流程 2：取消预览

```python
session.cancel(monitor_key)
# 等价于：clean_preview + MHC2 恢复为 base_mhc2 + write_MHC2
```

### 流程 3：保存 ICC 文件

```python
session.save(
    path="output/my_profile.icc",
    params=params,
    monitor_key=monitor_key,
    apply_as_default=True,
)
```

### 流程 4：切换语言

```python
from ui.i18n import set_lang, _
set_lang("en")
print(_("VisuMatch HDR"))  # 输出 "VisuMatch HDR"
print(_("警告"))           # 输出 "Warning"
```

---

## 版本与合规

- **许可证**：AGPL-3.0
- **衍生声明**：本项目衍生自 [rwhc](https://github.com/forbxy/rwhc)，文件头保留原项目链接
- **色彩标准**：SMPTE ST 2084 (PQ)、BT.2020、ICC.1:2010 (MHC2 tag)
- **数学逻辑**：PCHIP 单调性修正（Fritsch-Carlson）、线性光域 LUT 缩放
