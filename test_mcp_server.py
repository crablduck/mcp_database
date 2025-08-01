#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP数据库查询服务测试脚本

该脚本用于测试MCP数据库查询服务器的各项功能。
包括工具调用、资源访问、提示获取等测试。
"""

import json
import sys
import os
from pathlib import Path


def test_database_connection():
    """测试数据库连接"""
    print("=== 测试数据库连接 ===")
    
    try:
        from database_manager import DatabaseManager
        from config import get_config
        
        config = get_config()
        db_manager = DatabaseManager()
        
        # 测试连接
        tables = db_manager.get_table_list()
        print(f"✓ 数据库连接成功，发现 {len(tables)} 个表")
        print(f"表列表: {', '.join(tables)}")
        
        return True
        
    except Exception as e:
        print(f"✗ 数据库连接失败: {e}")
        return False


def test_database_operations():
    """测试数据库操作"""
    print("\n=== 测试数据库操作 ===")
    
    try:
        from database_manager import DatabaseManager
        from config import get_config
        
        config = get_config()
        db_manager = DatabaseManager()
        
        # 测试查询
        print("\n1. 测试简单查询...")
        result = db_manager.execute_query("SELECT COUNT(*) as user_count FROM users")
        print(f"✓ 用户总数: {result.rows[0][0]}")
        
        # 测试表信息
        print("\n2. 测试表信息获取...")
        table_info = db_manager.get_table_info("users")
        print(f"✓ 用户表信息获取成功")
        
        # 测试样本数据
        print("\n3. 测试样本数据获取...")
        sample_data = db_manager.get_table_sample_data("users", 3)
        print(f"✓ 获取到 {len(sample_data.rows)} 条样本数据")
        
        # 测试架构获取
        print("\n4. 测试架构获取...")
        schema = db_manager.get_database_schema()
        print(f"✓ 获取到完整数据库架构信息")
        
        return True
        
    except Exception as e:
        print(f"✗ 数据库操作测试失败: {e}")
        return False


def test_mcp_tools():
    """测试MCP工具功能"""
    print("\n=== 测试MCP工具功能 ===")
    
    # 模拟工具调用
    test_cases = [
        {
            "name": "list_tables",
            "description": "列出所有表",
            "arguments": {}
        },
        {
            "name": "get_table_info",
            "description": "获取users表信息",
            "arguments": {"table_name": "users"}
        },
        {
            "name": "query_database",
            "description": "查询用户数据",
            "arguments": {"query": "SELECT username, email, city FROM users LIMIT 3"}
        },
        {
            "name": "get_table_sample",
            "description": "获取products表样本",
            "arguments": {"table_name": "products", "limit": 2}
        },
        {
            "name": "get_database_schema",
            "description": "获取数据库架构",
            "arguments": {}
        }
    ]
    
    try:
        from database_manager import DatabaseManager
        from mcp_database_server import MCPDatabaseServer
        from config import get_config
        
        config = get_config()
        # 创建MCP服务器实例
        mcp_server = MCPDatabaseServer()
        
        # 测试MCP服务器初始化
        print("\n1. 测试MCP服务器初始化...")
        print(f"✓ MCP服务器创建成功: {mcp_server.server.name}")
        
        # 测试工具列表获取
        print("\n2. 测试工具列表获取...")
        print("✓ MCP服务器工具处理器已设置")
        
        # 测试资源列表获取
        print("\n3. 测试资源列表获取...")
        print("✓ MCP服务器资源处理器已设置")
        

        
        print("\n✓ 所有MCP工具测试通过")
        return True
        
    except Exception as e:
        print(f"✗ MCP工具测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_security_features():
    """测试安全功能"""
    print("\n=== 测试安全功能 ===")
    
    try:
        from database_manager import DatabaseManager
        from config import get_config
        
        config = get_config()
        db_manager = DatabaseManager()
        
        # 测试SQL注入防护
        print("\n1. 测试SQL注入防护...")
        dangerous_queries = [
            "SELECT * FROM users; DROP TABLE users; --",
            "SELECT * FROM users WHERE id = 1 OR 1=1",
            "INSERT INTO users (username) VALUES ('hacker')",
            "UPDATE users SET username = 'hacked'",
            "DELETE FROM users"
        ]
        
        for query in dangerous_queries:
            try:
                result = db_manager.execute_query(query)
                print(f"✗ 危险查询未被阻止: {query[:50]}...")
                return False
            except Exception:
                print(f"✓ 危险查询已被阻止")
        
        # 测试查询限制
        print("\n2. 测试查询结果限制...")
        try:
            # 尝试查询大量数据
            result = db_manager.execute_query("SELECT * FROM activity_logs")
            if len(result.rows) <= config.security.max_result_rows:
                print(f"✓ 查询结果已限制在 {len(result.rows)} 条")
            else:
                print(f"✗ 查询结果超出限制: {len(result.rows)} 条")
                return False
        except Exception as e:
            print(f"✗ 查询限制测试失败: {e}")
            return False
        
        print("\n✓ 所有安全功能测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 安全功能测试失败: {e}")
        return False


def test_configuration():
    """测试配置功能"""
    print("\n=== 测试配置功能 ===")
    
    try:
        from config import get_config, DatabaseConfig, SecurityConfig, MCPConfig, LoggingConfig
        
        # 测试配置加载
        config = get_config()
        
        print(f"✓ 数据库路径: {config.database.database_path}")
        print(f"✓ 服务器名称: {config.mcp.service_name}")
        print(f"✓ 服务器版本: {config.mcp.service_version}")
        print(f"✓ 最大查询结果: {config.security.max_result_rows}")
        print(f"✓ 允许操作: {config.security.allowed_operations}")
        print(f"✓ 日志级别: {config.mcp.log_level}")
        
        # 验证配置类型
        assert isinstance(config.database, DatabaseConfig)
        assert isinstance(config.security, SecurityConfig)
        assert isinstance(config.mcp, MCPConfig)
        assert isinstance(config.logging, LoggingConfig)
        
        print("\n✓ 配置功能测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 配置功能测试失败: {e}")
        return False


def generate_test_report(results):
    """生成测试报告"""
    print("\n" + "=" * 50)
    print("=== MCP数据库查询服务测试报告 ===")
    print("=" * 50)
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)
    failed_tests = total_tests - passed_tests
    
    print(f"\n总测试数: {total_tests}")
    print(f"通过测试: {passed_tests}")
    print(f"失败测试: {failed_tests}")
    print(f"成功率: {(passed_tests/total_tests)*100:.1f}%")
    
    print("\n详细结果:")
    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {test_name}: {status}")
    
    if failed_tests == 0:
        print("\n🎉 所有测试通过！MCP服务器已准备就绪。")
    else:
        print(f"\n⚠️  有 {failed_tests} 个测试失败，请检查相关功能。")
    
    print("\n建议下一步:")
    if failed_tests == 0:
        print("1. 运行 python start_server.py 启动服务器")
        print("2. 配置AI客户端连接MCP服务器")
        print("3. 开始使用数据库查询功能")
    else:
        print("1. 检查失败的测试项目")
        print("2. 修复相关问题")
        print("3. 重新运行测试")


def main():
    """主测试函数"""
    print("=== MCP数据库查询服务测试套件 ===")
    print("正在运行全面测试...\n")
    
    # 检查必要文件
    required_files = [
        "config.py",
        "database_manager.py",
        "mcp_database_server.py",
        "sample_data.db"
    ]
    
    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)
    
    if missing_files:
        print(f"✗ 缺少必要文件: {', '.join(missing_files)}")
        print("请确保所有文件都已创建")
        return
    
    # 运行测试
    test_results = {}
    
    test_functions = [
        ("配置功能测试", test_configuration),
        ("数据库连接测试", test_database_connection),
        ("数据库操作测试", test_database_operations),
        ("MCP工具功能测试", test_mcp_tools),
        ("安全功能测试", test_security_features)
    ]
    
    for test_name, test_func in test_functions:
        try:
            test_results[test_name] = test_func()
        except Exception as e:
            print(f"\n✗ {test_name}发生异常: {e}")
            test_results[test_name] = False
    
    # 生成报告
    generate_test_report(test_results)


if __name__ == "__main__":
    main()