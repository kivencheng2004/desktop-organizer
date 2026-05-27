"""
Windows开机自启动配置模块
"""
import os
import sys
import winreg
from pathlib import Path


def get_exe_path():
    """获取当前执行文件的路径"""
    if getattr(sys, 'frozen', False):
        # 如果是打包后的exe
        return sys.executable
    else:
        # 如果是脚本运行
        return sys.executable + ' "' + os.path.abspath(__file__).replace('autostart.py', 'main.py') + '"'


def add_to_startup():
    """添加到开机自启动"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )

        exe_path = get_exe_path()
        winreg.SetValueEx(key, "DeskCleanup", 0, winreg.REG_SZ, exe_path)
        winreg.CloseKey(key)

        return True, "已成功添加到开机自启动"
    except Exception as e:
        return False, f"添加自启动失败: {str(e)}"


def remove_from_startup():
    """从开机自启动中移除"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )

        try:
            winreg.DeleteValue(key, "DeskCleanup")
            winreg.CloseKey(key)
            return True, "已成功从开机自启动中移除"
        except FileNotFoundError:
            winreg.CloseKey(key)
            return True, "未设置开机自启动"
    except Exception as e:
        return False, f"移除自启动失败: {str(e)}"


def is_in_startup():
    """检查是否已设置开机自启动"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ
        )

        try:
            winreg.QueryValueEx(key, "DeskCleanup")
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except Exception:
        return False


if __name__ == "__main__":
    # 测试功能
    print(f"当前是否开机自启: {is_in_startup()}")

    if len(sys.argv) > 1:
        if sys.argv[1] == "add":
            success, msg = add_to_startup()
            print(msg)
        elif sys.argv[1] == "remove":
            success, msg = remove_from_startup()
            print(msg)
    else:
        print("使用方法:")
        print("  python autostart.py add     # 添加开机自启动")
        print("  python autostart.py remove  # 移除开机自启动")
