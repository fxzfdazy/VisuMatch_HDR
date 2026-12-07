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

# ITU-R BT.2020 (D65) → CIE XYZ 标准基变换矩阵
_BT2020_TO_XYZ = np.array([
    [0.6369580483012914, 0.14461690358620832, 0.16888097516417210],
    [0.2627002120112671, 0.67799807151887080, 0.05930171646986196],
    [0.0000000000000000, 0.02807269304908743, 1.06098505771079100],
])
_XYZ_TO_BT2020 = np.linalg.inv(_BT2020_TO_XYZ)
_BT2020_LUMA = _BT2020_TO_XYZ[1]  # (Lr, Lg, Lb) 与 XYZ Y 行严格一致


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
    @staticmethod
    def _edge_slope(h0, h1, m0, m1):
        """Fritsch-Carlson 端点导数：单边差分 + 保形防过冲裁剪。"""
        d = ((2.0 * h0 + h1) * m0 - h0 * m1) / (h0 + h1)
        if np.sign(d) != np.sign(m0):
            return 0.0
        if (np.sign(m0) != np.sign(m1)) and (abs(d) > abs(3.0 * m0)):
            return 3.0 * m0
        return d

    def __init__(self, x, y):
        self.x = np.array(x, dtype=float)
        self.y = np.array(y, dtype=float)
        self.n = len(x)

        h = np.diff(self.x)
        with np.errstate(divide='ignore', invalid='ignore'):
            delta = np.diff(self.y) / h
            delta[h == 0] = 0.0

        self.d = np.zeros(self.n)

        if self.n == 2:
            self.d[0] = delta[0]
            self.d[1] = delta[0]
        elif self.n > 2:
            # 内部点导数：加权调和平均（异号置零保证极值不越界）
            for i in range(1, self.n - 1):
                if delta[i - 1] * delta[i] > 0:
                    w1 = 2.0 * h[i] + h[i - 1]
                    w2 = h[i] + 2.0 * h[i - 1]
                    self.d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
                else:
                    self.d[i] = 0.0

            # 端点导数：单边差分 + Fritsch-Carlson 防过冲裁剪
            self.d[0] = self._edge_slope(h[0], h[1], delta[0], delta[1])
            self.d[-1] = self._edge_slope(h[-1], h[-2], delta[-1], delta[-2])

            # 平台区间端点斜率归零，保持单调性
            for i in range(self.n - 1):
                if delta[i] == 0:
                    self.d[i] = 0.0
                    self.d[i + 1] = 0.0

    def __call__(self, x_new):
        x_new = np.array(x_new, dtype=float)
        if self.n == 1:
            return np.full_like(x_new, self.y[0], dtype=float)

        indices = np.searchsorted(self.x, x_new) - 1
        indices = np.clip(indices, 0, self.n - 2)

        x_i = self.x[indices]
        y_i = self.y[indices]
        y_ip1 = self.y[indices + 1]

        d_i = self.d[indices]
        d_ip1 = self.d[indices + 1]

        h = self.x[indices + 1] - x_i

        with np.errstate(divide='ignore', invalid='ignore'):
            t = (x_new - x_i) / h
            t[h == 0] = 0.0

        h00 = (1.0 + 2.0 * t) * (1.0 - t) ** 2
        h10 = t * (1.0 - t) ** 2
        h01 = t ** 2 * (3.0 - 2.0 * t)
        h11 = t ** 2 * (t - 1.0)

        return h00 * y_i + h10 * h * d_i + h01 * y_ip1 + h11 * h * d_ip1


def _build_saturation_matrix_rgb(global_sat, r_sat, g_sat, b_sat):
    """构建线性 BT.2020 RGB 空间的分通道饱和度矩阵（严格锁死 D65 白点）。

    将 R/G/B 三原色分别沿「白点 ↔ 原色」恒色相线缩放并求解白点守恒列权：
    - sr == sg == sb 时退化为经典亮度守恒全局饱和度矩阵（含全 0 灰度）；
    - 分通道独立调节时，仅改变对应原色饱和度，不偏移白点也不污染其余原色色度。
    """
    Lr, Lg, Lb = _BT2020_LUMA
    sr = max(0.0, float(global_sat) * float(r_sat))
    sg = max(0.0, float(global_sat) * float(g_sat))
    sb = max(0.0, float(global_sat) * float(b_sat))

    # 全零直接返回标准 BT.2020 灰度矩阵
    if sr < 1e-6 and sg < 1e-6 and sb < 1e-6:
        return np.array([[Lr, Lg, Lb], [Lr, Lg, Lb], [Lr, Lg, Lb]], dtype=float)

    # 非全零时避免单通道归零导致其余通道列权塌缩为 0
    sr_eff = max(sr, 0.02)
    sg_eff = max(sg, 0.02)
    sb_eff = max(sb, 0.02)

    # 每列为对应原色沿白点方向缩放后的目标向量（保持该原色主波长与初始亮度）
    P = np.array([
        [Lr + sr_eff * (1.0 - Lr), Lg * (1.0 - sg_eff),      Lb * (1.0 - sb_eff)],
        [Lr * (1.0 - sr_eff),      Lg + sg_eff * (1.0 - Lg), Lb * (1.0 - sb_eff)],
        [Lr * (1.0 - sr_eff),      Lg * (1.0 - sg_eff),      Lb + sb_eff * (1.0 - Lb)],
    ], dtype=float)

    # 求解列缩放权重 w，使 M @ [1, 1, 1]^T == [1, 1, 1]^T（D65 白点严格不变）
    w = np.linalg.solve(P, np.ones(3, dtype=float))
    return P * w


def compute_adjustment_matrix(gains, sats, base_matrix):
    """计算合成矩阵 (白平衡增益 x 饱和度) 并与 base_matrix 组合。

    参数：
      gains: tuple (r_gain, g_gain, b_gain)
      sats: tuple (global_sat, r_sat, g_sat, b_sat)
      base_matrix: np.ndarray 3x3 或 None
    """
    gr, gg, gb = float(gains[0]), float(gains[1]), float(gains[2])
    # 白平衡增益超过 1.0 时按最大值归一化，防止 HDR 高光区单通道削波与亮部偏色
    max_gain = max(gr, gg, gb)
    if max_gain > 1.0:
        gr /= max_gain
        gg /= max_gain
        gb /= max_gain
    gain_mat = np.array([[gr, 0.0, 0.0], [0.0, gg, 0.0], [0.0, 0.0, gb]], dtype=float)

    sat_mat = _build_saturation_matrix_rgb(sats[0], sats[1], sats[2], sats[3])

    if base_matrix is not None:
        base_matrix = np.array(base_matrix, dtype=float).reshape(3, 3)
    else:
        base_matrix = np.eye(3)

    rgb_adjustment = gain_mat @ sat_mat
    xyz_adjustment = _BT2020_TO_XYZ @ rgb_adjustment @ _XYZ_TO_BT2020
    return xyz_adjustment @ base_matrix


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
