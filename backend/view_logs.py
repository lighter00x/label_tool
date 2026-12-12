#!/usr/bin/env python3
"""日志查看工具 - 实时显示应用日志"""
import os
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from app.config import settings

LOG_DIR = settings.logs_path


def print_header():
    """打印标题"""
    print("\n" + "=" * 80)
    print("📋 日志查看工具 (Log Viewer)")
    print("=" * 80)


def list_log_files():
    """列出所有日志文件"""
    if not LOG_DIR.exists():
        print("❌ 日志目录不存在: logs/")
        return []

    log_files = sorted(LOG_DIR.glob("*.log"), reverse=True)
    if not log_files:
        print("❌ 没有日志文件")
        return []

    print("\n📂 可用的日志文件:")
    for i, log_file in enumerate(log_files, 1):
        file_size = log_file.stat().st_size / 1024  # KB
        print(f"  {i}. {log_file.name:<40} ({file_size:>8.2f} KB)")

    return log_files


def view_log_file(log_file: Path, tail_lines: int = 50):
    """查看日志文件的最后N行"""
    if not log_file.exists():
        print(f"❌ 日志文件不存在: {log_file}")
        return

    print(f"\n📄 查看: {log_file.name}")
    print(f"⏱️  最后 {tail_lines} 行\n")
    print("-" * 80)

    try:
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            # 显示最后N行
            start_line = max(0, len(lines) - tail_lines)
            for i, line in enumerate(lines[start_line:], start_line + 1):
                # 彩色输出
                if "ERROR" in line or "✗" in line:
                    print(f"\033[91m{line}\033[0m", end="")  # 红色
                elif "WARNING" in line or "⚠" in line:
                    print(f"\033[93m{line}\033[0m", end="")  # 黄色
                elif "✓" in line:
                    print(f"\033[92m{line}\033[0m", end="")  # 绿色
                else:
                    print(line, end="")

    except Exception as e:
        print(f"❌ 读取日志失败: {e}")

    print("-" * 80)


def tail_log_file(log_file: Path, lines: int = 20):
    """实时跟踪日志文件"""
    print(f"\n📡 实时跟踪: {log_file.name} (按 Ctrl+C 停止)\n")
    print("-" * 80)

    try:
        with open(log_file, "r", encoding="utf-8") as f:
            # 移动到文件末尾
            f.seek(0, 2)

            while True:
                line = f.readline()
                if not line:
                    # 如果没有新行，继续等待
                    import time
                    time.sleep(0.1)
                    continue

                # 彩色输出
                if "ERROR" in line or "✗" in line:
                    print(f"\033[91m{line}\033[0m", end="")  # 红色
                elif "WARNING" in line or "⚠" in line:
                    print(f"\033[93m{line}\033[0m", end="")  # 黄色
                elif "✓" in line:
                    print(f"\033[92m{line}\033[0m", end="")  # 绿色
                else:
                    print(line, end="")

    except KeyboardInterrupt:
        print("\n\n⏹️  已停止日志跟踪")
    except Exception as e:
        print(f"❌ 错误: {e}")


def search_logs(keyword: str):
    """搜索日志文件中的关键词"""
    if not LOG_DIR.exists():
        print("❌ 日志目录不存在: logs/")
        return

    print(f"\n🔍 搜索关键词: '{keyword}'\n")
    print("-" * 80)

    found_count = 0
    for log_file in LOG_DIR.glob("*.log"):
        with open(log_file, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                if keyword.lower() in line.lower():
                    print(f"{log_file.name}:{line_num} -> {line.rstrip()}")
                    found_count += 1

    print("-" * 80)
    print(f"\n找到 {found_count} 条匹配结果")


def main():
    """主函数"""
    os.system("clear" if os.name == "posix" else "cls")
    print_header()

    log_files = list_log_files()

    if not log_files:
        sys.exit(1)

    # 显示菜单
    print("\n🎯 选项:")
    print("  1. 查看最新日志文件 (最后50行)")
    print("  2. 选择日志文件查看")
    print("  3. 实时跟踪日志文件")
    print("  4. 搜索日志")
    print("  0. 退出")

    choice = input("\n请选择 (0-4): ").strip()

    if choice == "1":
        view_log_file(log_files[0])
    elif choice == "2":
        try:
            file_idx = int(input("请输入文件编号: ")) - 1
            if 0 <= file_idx < len(log_files):
                view_log_file(log_files[file_idx])
            else:
                print("❌ 无效的文件编号")
        except ValueError:
            print("❌ 请输入有效的数字")
    elif choice == "3":
        try:
            file_idx = int(input("请输入文件编号: ")) - 1
            if 0 <= file_idx < len(log_files):
                tail_log_file(log_files[file_idx])
            else:
                print("❌ 无效的文件编号")
        except ValueError:
            print("❌ 请输入有效的数字")
    elif choice == "4":
        keyword = input("请输入搜索关键词: ").strip()
        if keyword:
            search_logs(keyword)
    elif choice == "0":
        print("👋 再见!")
    else:
        print("❌ 无效的选择")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 已退出")
