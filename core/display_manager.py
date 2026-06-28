# VisuMatch HDR 显示器管理模块
import os
import copy
from core.win_display import (
    get_all_display_config,
    get_monitor_rect_by_gdi_name,
    install_icc,
    uninstall_icc,
    cp_add_display_association,
    cp_remove_display_association,
    luid_from_dict,
)


class DisplayManager:
    def __init__(self):
        self.displays = {}  # human_display_config_map
        self.load_displays()

    def load_displays(self):
        '''加载所有显示器配置，返回 dict {display_key: config_dict}'''
        # 完全迁移原 __init__ 第 197-215 行逻辑：
        displays_config = get_all_display_config()
        hc = {}
        for itm in displays_config:
            product_id = itm["target"]["device_path"].split("#")[1]
            f_name = itm["target"].get("friendly_name") or "none"
            h_dname = f"{itm['path_index']}_{f_name}_{product_id}"
            hc[h_dname] = copy.deepcopy(itm)
            hc[h_dname]["monitor_rect"] = get_monitor_rect_by_gdi_name(
                itm["source"]["gdi_name"]
            )
            hc[h_dname]["color_work_status"] = "sdr"
            t = itm["target"]["device_path"].split("\\")[-1].split("#")[:-1]
            hc[h_dname]["pnp_device_id"] = "\\".join(t)

            if hc[h_dname]["target"]["advanced_color"]["enabled"]:
                hc[h_dname]["color_work_status"] = "hdr"
                if hc[h_dname]["target"]["advanced_color"]["wide_color_enforced"]:
                    hc[h_dname]["color_work_status"] = "sdr_acm"
        self.displays = hc
        return hc

    def set_icc(self, path, monitor_key):
        '''安装 ICC 并关联到指定显示器
        Args:
            path: ICC 文件完整路径
            monitor_key: 显示器标识（self.displays 的 key）
        '''
        install_icc(path)
        icc_name = os.path.basename(path)
        info = self.displays.get(monitor_key)
        luid = luid_from_dict(info["adapter_luid"])
        sid = info["source"]["id"]
        hdr = info["color_work_status"] == "hdr"
        cp_add_display_association(
            luid, sid, icc_name, set_as_default=True, associate_as_advanced_color=hdr
        )

    def clean_icc(self, name, monitor_key):
        '''卸载并删除指定 ICC
        Args:
            name: ICC 名称（不含 .icc 后缀）
            monitor_key: 显示器标识
        '''
        path = f"{name}.icc"
        info = self.displays.get(monitor_key)
        luid = luid_from_dict(info["adapter_luid"])
        sid = info["source"]["id"]
        hdr = info["color_work_status"] == "hdr"
        cp_remove_display_association(luid, sid, path, associate_as_advanced_color=hdr)
        uninstall_icc(path, force=True)
