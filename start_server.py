#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP数据库查询服务启动脚本

该脚本用于启动MCP数据库查询服务器。
使用方法:
1. 确保已安装所需依赖: pip install -r requirements.txt
2. 运行此脚本: python start_server.py
3. 或直接运行主服务器: python mcp_database_server.py
"""

import sys
import os
import subprocess
from pathlib import Path


def check_dependencies():
    """检查依赖是否已安装"""
    try:
        import mcp
        print("✓ MCP库已安装")
    except ImportError:
        print("✗ MCP库未安装，请运行: pip install mcp")
        return False
    
    try:
        import sqlite3
        print("✓ SQLite3支持已就绪")
    except ImportError:
        print("✗ SQLite3支持不可用")
        return False
    
    return True


def check_database():
    """检查示例数据库是否存在"""
    db_path = Path("sample_data.db")
    if db_path.exists():
        print(f"✓ 示例数据库已存在: {db_path.absolute()}")
        return True
    else:
        print(f"✗ 示例数据库不存在: {db_path.absolute()}")
        print("请先运行: python create_sample_database.py")
        return False


def create_sample_database():
    """创建示例数据库"""
    print("正在创建示例数据库...")
    try:
        # 导入并运行数据库创建脚本
        from create_sample_database import create_sample_database, verify_database
        
        create_sample_database("sample_data.db")
        verify_database("sample_data.db")
        print("✓ 示例数据库创建成功")
        return True
    except Exception as e:
        print(f"✗ 创建示例数据库失败: {e}")
        return False


def start_mcp_server():
    """启动MCP服务器"""
    print("\n=== 启动MCP数据库查询服务器 ===")
    print("服务器将通过stdio与客户端通信")
    print("按 Ctrl+C 停止服务器")
    print("-" * 50)
    
    try:
        # 启动MCP服务器
        subprocess.run([sys.executable, "mcp_database_server.py"], check=True)
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except subprocess.CalledProcessError as e:
        print(f"\n服务器启动失败: {e}")
    except FileNotFoundError:
        print("\n找不到mcp_database_server.py文件")


def show_usage_info():
    """显示使用说明"""
    print("\n=== MCP数据库查询服务使用说明 ===")
    print("\n1. 服务器功能:")
    print("   - 查询数据库表结构")
    print("   - 执行SQL查询")
    print("   - 获取表样本数据")
    print("   - 列出所有表")
    print("   - 获取数据库架构")
    
    print("\n2. 可用工具:")
    print("   - query_database: 执行SQL查询")
    print("   - get_table_info: 获取表结构信息")
    print("   - list_tables: 列出所有表")
    print("   - get_table_sample: 获取表样本数据")
    print("   - get_database_schema: 获取完整数据库架构")
    
    print("\n3. 可用资源:")
    print("   - database://tables: 数据库表列表")
    print("   - database://schema: 数据库架构")
    print("   - database://table/{table_name}: 特定表信息")
    
    print("\n4. 客户端集成:")
    print("   - Claude Desktop: 在配置文件中添加此服务器")
    print("   - Cursor: 使用MCP协议连接")
    print("   - 其他支持MCP的AI工具")
    
    print("\n5. 配置文件:")
    print("   - config.py: 服务器配置")
    print("   - sample_data.db: 示例SQLite数据库")
    
    print("\n6. 安全特性:")
    print("   - SQL注入防护")
    print("   - 查询结果限制")
    print("   - 禁止危险操作")
    print("   - 表访问控制")


def main():
    """主函数"""
    print("=== MCP数据库查询服务启动器 ===")
    
    # 检查依赖
    print("\n1. 检查依赖...")
    if not check_dependencies():
        print("\n请先安装依赖: pip install -r requirements.txt")
        return
    
    # 检查数据库
    print("\n2. 检查数据库...")
    if not check_database():
        print("\n是否创建示例数据库? (y/n): ", end="")
        try:
            choice = input().lower().strip()
            if choice in ['y', 'yes', '是']:
                if not create_sample_database():
                    return
            else:
                print("请先创建数据库后再启动服务器")
                return
        except (EOFError, KeyboardInterrupt):
            print("\n操作已取消")
            return
    
    # 显示使用说明
    show_usage_info()
    
    # 启动服务器
    print("\n是否启动MCP服务器? (y/n): ", end="")
    try:
        choice = input().lower().strip()
        if choice in ['y', 'yes', '是']:
            start_mcp_server()
        else:
            print("\n服务器未启动。可以手动运行: python mcp_database_server.py")
    except (EOFError, KeyboardInterrupt):
        print("\n操作已取消")


if __name__ == "__main__":
    main()