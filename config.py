# -*- coding: utf-8 -*-
"""
MCP数据库查询服务配置文件

该模块包含服务的所有配置参数，包括数据库连接、权限设置、日志配置等。
"""

import os
from typing import Dict, List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class DatabaseConfig(BaseSettings):
    """数据库配置类"""
    
    # SQLite数据库文件路径
    database_path: str = Field(default="./sample_data.db", description="SQLite数据库文件路径")
    
    # 连接超时设置（秒）
    connection_timeout: int = Field(default=30, description="数据库连接超时时间")
    
    # 查询超时设置（秒）
    query_timeout: int = Field(default=60, description="查询执行超时时间")
    
    # 最大连接数
    max_connections: int = Field(default=10, description="最大数据库连接数")
    
    class Config:
        env_prefix = "DB_"


class SecurityConfig(BaseSettings):
    """安全配置类"""
    
    # 是否启用只读模式
    read_only_mode: bool = Field(default=True, description="是否启用只读模式")
    
    # 允许的SQL操作类型
    allowed_operations: List[str] = Field(
        default=["SELECT", "PRAGMA"], 
        description="允许的SQL操作类型"
    )
    
    # 禁止的表名模式
    forbidden_tables: List[str] = Field(
        default=["sqlite_master", "sqlite_sequence"], 
        description="禁止访问的表名模式"
    )
    
    # 最大查询结果行数
    max_result_rows: int = Field(default=1000, description="最大查询结果行数")
    
    # 管理员用户列表
    admin_users: List[str] = Field(default=["admin"], description="管理员用户列表")
    
    class Config:
        env_prefix = "SECURITY_"


class MCPConfig(BaseSettings):
    """MCP服务配置类"""
    
    # 服务名称
    service_name: str = Field(default="MCP Database Query Service", description="服务名称")
    
    # 服务版本
    service_version: str = Field(default="1.0.0", description="服务版本")
    
    # 服务描述
    service_description: str = Field(
        default="基于MCP协议的SQLite数据库查询服务", 
        description="服务描述"
    )
    
    # 是否启用调试模式
    debug_mode: bool = Field(default=False, description="是否启用调试模式")
    
    # 日志级别
    log_level: str = Field(default="INFO", description="日志级别")
    
    class Config:
        env_prefix = "MCP_"


class LoggingConfig(BaseSettings):
    """日志配置类"""
    
    # 日志文件路径
    log_file_path: str = Field(default="./logs/mcp_database.log", description="日志文件路径")
    
    # 日志文件最大大小（MB）
    max_file_size: int = Field(default=10, description="日志文件最大大小（MB）")
    
    # 保留的日志文件数量
    backup_count: int = Field(default=5, description="保留的日志文件数量")
    
    # 是否启用控制台日志
    console_logging: bool = Field(default=True, description="是否启用控制台日志")
    
    class Config:
        env_prefix = "LOG_"


class AppConfig:
    """应用程序主配置类"""
    
    def __init__(self):
        self.database = DatabaseConfig()
        self.security = SecurityConfig()
        self.mcp = MCPConfig()
        self.logging = LoggingConfig()
    
    def get_database_url(self) -> str:
        """获取数据库连接URL"""
        return f"sqlite:///{self.database.database_path}"
    
    def is_admin_user(self, username: str) -> bool:
        """检查是否为管理员用户"""
        return username in self.security.admin_users
    
    def is_operation_allowed(self, operation: str) -> bool:
        """检查SQL操作是否被允许"""
        return operation.upper() in self.security.allowed_operations
    
    def is_table_forbidden(self, table_name: str) -> bool:
        """检查表是否被禁止访问"""
        return table_name.lower() in [t.lower() for t in self.security.forbidden_tables]


# 全局配置实例
config = AppConfig()


def get_config() -> AppConfig:
    """获取全局配置实例"""
    return config


# 配置验证函数
def validate_config() -> bool:
    """验证配置是否有效"""
    try:
        # 检查数据库文件是否存在
        if not os.path.exists(config.database.database_path):
            print(f"警告: 数据库文件不存在: {config.database.database_path}")
            return False
        
        # 检查日志目录是否存在，不存在则创建
        log_dir = os.path.dirname(config.logging.log_file_path)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        return True
    except Exception as e:
        print(f"配置验证失败: {e}")
        return False


if __name__ == "__main__":
    # 配置测试
    print("=== MCP数据库查询服务配置 ===")
    print(f"服务名称: {config.mcp.service_name}")
    print(f"服务版本: {config.mcp.service_version}")
    print(f"数据库路径: {config.database.database_path}")
    print(f"只读模式: {config.security.read_only_mode}")
    print(f"允许的操作: {config.security.allowed_operations}")
    print(f"配置验证: {'通过' if validate_config() else '失败'}")