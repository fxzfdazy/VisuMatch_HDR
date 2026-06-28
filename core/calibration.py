# VisuMatch HDR 校准流程模块
import os
import sys
import copy
import uuid
import tempfile
import logging
import traceback
from core.color_math import generate_pq_lut, compute_adjustment_matrix, compute_lut


class CalibrationSession:
    '''校准流程会话，封装预览、取消预览、保存 ICC。'''

    def __init__(self, display_manager, icc_handle, base_mhc2):
        '''Args:
            display_manager: DisplayManager 实例
            icc_handle: ICCProfile 实例（已加载 base ICC）
            base_mhc2: 基础 MHC2 数据（dict），将深拷贝作为基线
        '''
        self.dm = display_manager
        self.icc_handle = icc_handle
        self.base_mhc2 = copy.deepcopy(base_mhc2)
        self.MHC2 = copy.deepcopy(base_mhc2)
        self.visual_preview_icc_name = None

    def apply(self, params, monitor_key):
        '''应用校准预览：计算矩阵与 LUT，生成临时 ICC，安装到系统。
        Args:
            params: dict {
                'gains': (r_gain, g_gain, b_gain),
                'sats': (global_sat, r_sat, g_sat, b_sat),
                'peak_nits': float,
                'min_nits': float,
                'max_frame_nits': float,
                'gray_points': dict {level: [r_scale, g_scale, b_scale]}
            }
            monitor_key: 显示器标识（DisplayManager.displays 的 key）
        Returns:
            bool: 是否成功
        '''
        try:
            # 1. 获取全局参数
            p_nits = params['peak_nits']
            ff_nits = params['max_frame_nits']

            # 2. 计算合成矩阵 (饱和度 x 增益)
            base_matrix = self.base_mhc2.get("matrix")
            final_mat = compute_adjustment_matrix(params['gains'], params['sats'], base_matrix)

            # 3. 计算 1D LUT (灰阶曲线)
            base_luts = (
                self.base_mhc2.get("red_lut") if self.base_mhc2.get("red_lut") is not None else generate_pq_lut(),
                self.base_mhc2.get("green_lut") if self.base_mhc2.get("green_lut") is not None else generate_pq_lut(),
                self.base_mhc2.get("blue_lut") if self.base_mhc2.get("blue_lut") is not None else generate_pq_lut(),
            )
            final_lut_r, final_lut_g, final_lut_b = compute_lut(base_luts, params['gray_points'])
            lut_size = min(len(final_lut_r), len(final_lut_g), len(final_lut_b))

            # 4. 更新 MHC2 数据结构
            self.MHC2["matrix"] = final_mat.flatten().tolist()
            self.MHC2["red_lut"] = final_lut_r.tolist()
            self.MHC2["green_lut"] = final_lut_g.tolist()
            self.MHC2["blue_lut"] = final_lut_b.tolist()
            self.MHC2["entry_count"] = lut_size
            self.MHC2["peak_luminance"] = p_nits
            try:
                self.MHC2["min_luminance"] = params['min_nits']
            except Exception: pass

            # 5. 生成并应用 ICC (正确清理逻辑)
            old_preview_name = self.visual_preview_icc_name

            # 生成新文件
            temp_name = "Visual_Curve_" + str(uuid.uuid4())[:8]
            self.visual_preview_icc_name = temp_name

            temp_dir = tempfile.gettempdir()
            path = os.path.join(temp_dir, temp_name + ".icc")

            self.icc_handle.write_desc([{"lang": "en", "country": "US", "text": temp_name}])
            # HDR profile 遵循 Windows 官方校准工具惯例：lumi 三分量等值写入全屏亮度
            self.icc_handle.write_XYZType("lumi", [[ff_nits, ff_nits, ff_nits]])
            self.icc_handle.write_MHC2(self.MHC2)
            self.icc_handle.rebuild()
            self.icc_handle.save(path)

            # 应用新文件
            self.dm.set_icc(path, monitor_key)

            # 清理旧文件
            if old_preview_name:
                try:
                    self.dm.clean_icc(old_preview_name, monitor_key)
                    old_path = os.path.join(temp_dir, old_preview_name + ".icc")
                    if os.path.exists(old_path):
                        os.remove(old_path)
                except Exception as e:
                    logging.warning(f"Failed to clean old preview: {e}")

            x_vals = sorted(params['gray_points'].keys())
            logging.info(f"Applied Curve Calibration. Points: {len(x_vals)}, LUT Size: {lut_size}")

        except Exception as e:
            logging.error(f"Calibration error: {e}")
            traceback.print_exc()
            return False

        return True

    def clean_preview(self, monitor_key):
        '''清理预览 ICC：卸载并删除临时文件。'''
        if self.visual_preview_icc_name:
            try:
                self.dm.clean_icc(self.visual_preview_icc_name, monitor_key)
                # 确保同时删除物理文件
                temp_dir = tempfile.gettempdir()
                path = os.path.join(temp_dir, self.visual_preview_icc_name + ".icc")
                if os.path.exists(path):
                    os.remove(path)
            except Exception: pass
            self.visual_preview_icc_name = None

    def cancel(self, monitor_key):
        '''取消预览：清理预览 ICC，恢复 MHC2 为 base_mhc2。'''
        self.clean_preview(monitor_key)
        self.MHC2 = copy.deepcopy(self.base_mhc2)
        try:
            self.icc_handle.write_MHC2(self.MHC2)
        except Exception as e:
            logging.warning(f"Failed to restore visual calibration data: {e}")
        logging.info("Visual preview canceled.")

    def save(self, path, params, monitor_key, apply_as_default=True):
        '''保存 ICC 到指定路径。
        Args:
            path: 保存路径
            params: 校准参数（同 apply）
            monitor_key: 显示器标识
            apply_as_default: 是否应用为默认
        Returns:
            bool: 是否成功
        '''
        # 重新应用一次确保数据最新
        if not self.apply(params, monitor_key):
            return False
        filename = os.path.basename(path)
        desc = [{"lang": "en", "country": "US", "text": os.path.splitext(filename)[0]}]
        self.icc_handle.write_desc(desc)
        self.icc_handle.rebuild()
        self.icc_handle.save(path)

        self.clean_preview(monitor_key)
        if apply_as_default:
            self.dm.set_icc(path, monitor_key)
        return True
