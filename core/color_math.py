# VisuMatch HDR 色彩数学模块
import numpy as np


def generate_pq_lut(target_len=4096):
    """生成 PQ 域恒等 LUT：input=PQ码值, output=同值（不调整）。
    非"PQ 编码曲线"，仅作为后续线性光域调整的输入基底。"""
    return np.linspace(0, 1, target_len)


# PQ (SMPTE ST 2084) 编解码常数
_PQ_M1 = 0.1593017578125
_PQ_M2 = 78.84375
_PQ_C1 = 0.8359375
_PQ_C2 = 18.8515625
_PQ_C3 = 18.6875
_PQ_PEAK = 10000.0  # PQ 参考峰值亮度 cd/m²


def pq_decode(pq):
    """PQ 码值 [0,1] → 线性光 [0,1]（相对 10000nit 峰值）"""
    pq = np.clip(np.asarray(pq, dtype=float), 0.0, 1.0)
    with np.errstate(divide='ignore', invalid='ignore'):
        Np = np.power(pq, 1.0 / _PQ_M2)
        L = np.power(np.maximum(Np - _PQ_C1, 0.0) / (_PQ_C2 - _PQ_C3 * Np), 1.0 / _PQ_M1)
    return np.where(pq <= 0, 0.0, L)


def pq_encode(linear):
    """线性光 [0,1] → PQ 码值 [0,1]"""
    linear = np.clip(np.asarray(linear, dtype=float), 0.0, 1.0)
    with np.errstate(divide='ignore', invalid='ignore'):
        Lm = np.power(linear, _PQ_M1)
        N = (_PQ_C1 + _PQ_C2 * Lm) / (1.0 + _PQ_C3 * Lm)
        pq = np.power(N, _PQ_M2)
    return np.where(linear <= 0, 0.0, pq)


# =============================================================================
# 数学工具类：PCHIP 单调三次插值 (保证色彩曲线平滑且无过冲)
# =============================================================================
class PchipInterpolator:
    def __init__(self, x, y):
        self.x = np.array(x, dtype=float)
        self.y = np.array(y, dtype=float)
        self.n = len(x)

        h = np.diff(self.x)
        # 避免除以零
        with np.errstate(divide='ignore', invalid='ignore'):
            delta = np.diff(self.y) / h
            delta[h == 0] = 0.0

        self.d = np.zeros(self.n)

        if self.n > 1:
            # 内部点导数：加权调和平均
            for i in range(1, self.n - 1):
                if delta[i-1] * delta[i] > 0:
                    w1 = 2 * h[i] + h[i-1]
                    w2 = h[i] + 2 * h[i-1]
                    self.d[i] = (w1 + w2) / (w1 / delta[i-1] + w2 / delta[i])
                else:
                    self.d[i] = 0.0

            # 端点导数：使用单边差分，但限制过冲
            self.d[0] = ((2 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1]) if self.n > 2 else delta[0]
            self.d[-1] = ((2 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2]) if self.n > 2 else delta[-1]

            # 单调性修正
            for i in range(self.n - 1):
                if delta[i] == 0:
                    self.d[i] = 0.0
                    self.d[i+1] = 0.0

    def __call__(self, x_new):
        x_new = np.array(x_new, dtype=float)
        # 查找区间索引
        indices = np.searchsorted(self.x, x_new) - 1
        indices = np.clip(indices, 0, self.n - 2)

        x_i = self.x[indices]
        y_i = self.y[indices]

        # [修复] 之前漏掉了 y_ip1 的定义
        y_ip1 = self.y[indices + 1]

        d_i = self.d[indices]
        d_ip1 = self.d[indices + 1]

        h = self.x[indices + 1] - x_i

        with np.errstate(divide='ignore', invalid='ignore'):
            t = (x_new - x_i) / h
            t[h == 0] = 0.0

        # 赫米特基函数
        h00 = (1 + 2*t) * (1 - t)**2
        h10 = t * (1 - t)**2
        h01 = t**2 * (3 - 2*t)
        h11 = t**2 * (t - 1)

        y_new = h00 * y_i + h10 * h * d_i + h01 * y_ip1 + h11 * h * d_ip1
        return y_new


def compute_adjustment_matrix(gains, sats, base_matrix):
    """计算合成矩阵 (饱和度 x 增益) 并与 base_matrix 组合。

    参数：
      gains: tuple (r_gain, g_gain, b_gain)
      sats: tuple (global_sat, r_sat, g_sat, b_sat)
      base_matrix: np.ndarray 3x3 或 None
    """
    gr, gg, gb = gains
    global_sat = sats[0]
    sr = global_sat * sats[1]
    sg = global_sat * sats[2]
    sb = global_sat * sats[3]
    gain_mat = np.array([[gr, 0, 0], [0, gg, 0], [0, 0, gb]])
    Lr, Lg, Lb = 0.2627, 0.6780, 0.0593  # BT.2020
    sat_mat = np.array([
        [Lr + sr*(1-Lr),  Lg*(1-sr),      Lb*(1-sr)],
        [Lr*(1-sg),       Lg + sg*(1-Lg), Lb*(1-sg)],
        [Lr*(1-sb),       Lg*(1-sb),      Lb + sb*(1-Lb)]
    ])
    bt2020_to_xyz = np.array([
        [0.6369580483012914, 0.14461690358620832, 0.16888097516417210],
        [0.2627002120112671, 0.67799807151887080, 0.05930171646986196],
        [0.0000000000000000, 0.02807269304908743, 1.06098505771079100],
    ])
    xyz_to_bt2020 = np.linalg.inv(bt2020_to_xyz)
    if base_matrix is not None:
        base_matrix = np.array(base_matrix, dtype=float).reshape(3, 3)
    else:
        base_matrix = np.eye(3)
    rgb_adjustment = gain_mat @ sat_mat
    xyz_adjustment = bt2020_to_xyz @ rgb_adjustment @ xyz_to_bt2020
    final_mat = xyz_adjustment @ base_matrix
    return final_mat


def compute_lut(base_luts, gray_points):
    """计算 1D LUT (灰阶曲线)。

    参数：
      base_luts: tuple (base_lut_r, base_lut_g, base_lut_b) 三个 np.ndarray 或 list
      gray_points: dict {int_level: [r_scale, g_scale, b_scale]}
    """
    base_lut_r = np.array(base_luts[0] if base_luts[0] is not None else generate_pq_lut(), dtype=float)
    base_lut_g = np.array(base_luts[1] if base_luts[1] is not None else generate_pq_lut(), dtype=float)
    base_lut_b = np.array(base_luts[2] if base_luts[2] is not None else generate_pq_lut(), dtype=float)
    lut_size = min(len(base_lut_r), len(base_lut_g), len(base_lut_b))
    base_lut_r = base_lut_r[:lut_size]
    base_lut_g = base_lut_g[:lut_size]
    base_lut_b = base_lut_b[:lut_size]
    x_vals = sorted(gray_points.keys())
    r_scales_pts = [gray_points[x][0] for x in x_vals]
    g_scales_pts = [gray_points[x][1] for x in x_vals]
    b_scales_pts = [gray_points[x][2] for x in x_vals]
    target_x = np.linspace(0, 1023, lut_size)
    r_curve = PchipInterpolator(x_vals, r_scales_pts)(target_x)
    g_curve = PchipInterpolator(x_vals, g_scales_pts)(target_x)
    b_curve = PchipInterpolator(x_vals, b_scales_pts)(target_x)
    linear_r = pq_decode(base_lut_r)
    linear_g = pq_decode(base_lut_g)
    linear_b = pq_decode(base_lut_b)
    final_lut_r = pq_encode(linear_r * r_curve)
    final_lut_g = pq_encode(linear_g * g_curve)
    final_lut_b = pq_encode(linear_b * b_curve)
    final_lut_r = np.clip(final_lut_r, 0.0, 1.0)
    final_lut_g = np.clip(final_lut_g, 0.0, 1.0)
    final_lut_b = np.clip(final_lut_b, 0.0, 1.0)
    return (final_lut_r, final_lut_g, final_lut_b)
