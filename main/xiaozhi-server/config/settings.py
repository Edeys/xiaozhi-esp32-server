import os
from config.config_loader import read_config, get_project_dir
from config.preflight_validator import validate_startup_config


default_config_file = "config.yaml"
config_file_valid = False


def check_config_file():
    global config_file_valid
    if config_file_valid:
        return
    """
    简化的配置检查，仅提示用户配置文件的使用情况
    """
    custom_config_file = get_project_dir() + "data/." + default_config_file
    validate_startup_config(require_custom_config=True)

    # 检查本地配置和智控台配置是否混用
    if os.path.exists(custom_config_file):
        old_config_origin = read_config(custom_config_file) or {}
        manager_api_url = old_config_origin.get("manager-api", {}).get("url", "")
        if manager_api_url and old_config_origin.get("selected_module") is not None:
            error_msg = "您的配置文件好像既包含智控台的配置又包含本地配置：\n"
            error_msg += "\n建议您：\n"
            error_msg += "1、将根目录的config_from_api.yaml文件复制到data下，重命名为.config.yaml\n"
            error_msg += "2、按教程配置好接口地址和密钥\n"
            raise ValueError(error_msg)
    config_file_valid = True
