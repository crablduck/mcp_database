# -*- coding: utf-8 -*-
"""
MCP数据库管理模块

该模块负责SQLite数据库的连接、查询、表结构管理等核心功能。
提供安全的数据库访问接口，支持只读模式和权限控制。
"""

import sqlite3
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from contextlib import contextmanager
from dataclasses import dataclass
from config import config


@dataclass
class TableInfo:
    """表信息数据类"""
    name: str
    columns: List[Dict[str, Any]]
    row_count: int
    indexes: List[Dict[str, Any]]


@dataclass
class QueryResult:
    """查询结果数据类"""
    columns: List[str]
    rows: List[Tuple]
    row_count: int
    execution_time: float
    query: str


class DatabaseManager:
    """数据库管理器类"""
    
    def __init__(self):
        self.database_path = config.database.database_path
        self.connection_timeout = config.database.connection_timeout
        self.query_timeout = config.database.query_timeout
        self.max_result_rows = config.security.max_result_rows
        self.read_only_mode = config.security.read_only_mode
        self.logger = logging.getLogger(__name__)
    
    @contextmanager
    def get_connection(self, read_only: bool = None):
        """获取数据库连接的上下文管理器"""
        if read_only is None:
            read_only = self.read_only_mode
        
        connection = None
        try:
            # 构建连接URI
            uri = f"file:{self.database_path}"
            if read_only:
                uri += "?mode=ro"
            
            connection = sqlite3.connect(
                uri,
                timeout=self.connection_timeout,
                uri=True
            )
            connection.row_factory = sqlite3.Row
            
            # 设置查询超时
            connection.execute(f"PRAGMA busy_timeout = {self.query_timeout * 1000}")
            
            yield connection
            
        except sqlite3.Error as e:
            self.logger.error(f"数据库连接错误: {e}")
            raise
        finally:
            if connection:
                connection.close()
    
    def validate_sql_query(self, query: str) -> bool:
        """验证SQL查询是否安全"""
        try:
            # 移除注释和多余空格
            cleaned_query = re.sub(r'--.*$', '', query, flags=re.MULTILINE)
            cleaned_query = re.sub(r'/\*.*?\*/', '', cleaned_query, flags=re.DOTALL)
            cleaned_query = cleaned_query.strip()
            
            if not cleaned_query:
                return False
            
            # 检查是否为允许的操作类型
            first_word = cleaned_query.split()[0].upper()
            if not config.is_operation_allowed(first_word):
                self.logger.warning(f"不允许的SQL操作: {first_word}")
                return False
            
            # 检查是否包含危险关键字
            dangerous_keywords = [
                'DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'CREATE',
                'TRUNCATE', 'REPLACE', 'ATTACH', 'DETACH'
            ]
            
            query_upper = cleaned_query.upper()
            for keyword in dangerous_keywords:
                if keyword in query_upper:
                    self.logger.warning(f"查询包含危险关键字: {keyword}")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"SQL验证错误: {e}")
            return False
    
    def get_table_list(self) -> List[str]:
        """获取数据库中所有表的列表"""
        try:
            with self.get_connection(read_only=True) as conn:
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
                tables = [row[0] for row in cursor.fetchall()]
                
                # 过滤禁止访问的表
                filtered_tables = [
                    table for table in tables 
                    if not config.is_table_forbidden(table)
                ]
                
                self.logger.info(f"获取到 {len(filtered_tables)} 个可访问的表")
                return filtered_tables
                
        except sqlite3.Error as e:
            self.logger.error(f"获取表列表失败: {e}")
            raise
    
    def get_table_info(self, table_name: str) -> TableInfo:
        """获取指定表的详细信息"""
        if config.is_table_forbidden(table_name):
            raise ValueError(f"表 '{table_name}' 被禁止访问")
        
        try:
            with self.get_connection(read_only=True) as conn:
                # 获取表结构信息
                cursor = conn.execute(f"PRAGMA table_info({table_name})")
                columns = []
                for row in cursor.fetchall():
                    columns.append({
                        'cid': row[0],
                        'name': row[1],
                        'type': row[2],
                        'notnull': bool(row[3]),
                        'default_value': row[4],
                        'primary_key': bool(row[5])
                    })
                
                # 获取行数
                cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
                row_count = cursor.fetchone()[0]
                
                # 获取索引信息
                cursor = conn.execute(f"PRAGMA index_list({table_name})")
                indexes = []
                for row in cursor.fetchall():
                    index_name = row[1]
                    # 获取索引详细信息
                    index_cursor = conn.execute(f"PRAGMA index_info({index_name})")
                    index_columns = [col[2] for col in index_cursor.fetchall()]
                    
                    indexes.append({
                        'name': index_name,
                        'unique': bool(row[2]),
                        'columns': index_columns
                    })
                
                return TableInfo(
                    name=table_name,
                    columns=columns,
                    row_count=row_count,
                    indexes=indexes
                )
                
        except sqlite3.Error as e:
            self.logger.error(f"获取表信息失败: {e}")
            raise
    
    def execute_query(self, query: str, limit: Optional[int] = None) -> QueryResult:
        """执行SQL查询"""
        import time
        
        # 验证查询安全性
        if not self.validate_sql_query(query):
            raise ValueError("不安全的SQL查询")
        
        # 应用行数限制
        if limit is None:
            limit = self.max_result_rows
        
        # 为查询添加LIMIT子句（如果没有的话）
        query_upper = query.upper().strip()
        if not re.search(r'\bLIMIT\s+\d+', query_upper):
            query += f" LIMIT {limit}"
        
        try:
            start_time = time.time()
            
            with self.get_connection(read_only=True) as conn:
                cursor = conn.execute(query)
                
                # 获取列名
                columns = [description[0] for description in cursor.description] if cursor.description else []
                
                # 获取查询结果
                rows = cursor.fetchall()
                
                execution_time = time.time() - start_time
                
                self.logger.info(f"查询执行成功，返回 {len(rows)} 行，耗时 {execution_time:.3f} 秒")
                
                return QueryResult(
                    columns=columns,
                    rows=[tuple(row) for row in rows],
                    row_count=len(rows),
                    execution_time=execution_time,
                    query=query
                )
                
        except sqlite3.Error as e:
            self.logger.error(f"查询执行失败: {e}")
            raise
    
    def get_table_sample_data(self, table_name: str, limit: int = 5) -> QueryResult:
        """获取表的示例数据"""
        if config.is_table_forbidden(table_name):
            raise ValueError(f"表 '{table_name}' 被禁止访问")
        
        query = f"SELECT * FROM {table_name} LIMIT {limit}"
        return self.execute_query(query, limit=limit)
    
    def get_database_schema(self) -> Dict[str, Any]:
        """获取数据库架构信息"""
        try:
            tables = self.get_table_list()
            schema = {
                'database_path': self.database_path,
                'table_count': len(tables),
                'tables': {}
            }
            
            for table_name in tables:
                try:
                    table_info = self.get_table_info(table_name)
                    schema['tables'][table_name] = {
                        'columns': table_info.columns,
                        'row_count': table_info.row_count,
                        'indexes': table_info.indexes
                    }
                except Exception as e:
                    self.logger.warning(f"获取表 {table_name} 信息失败: {e}")
                    continue
            
            return schema
            
        except Exception as e:
            self.logger.error(f"获取数据库架构失败: {e}")
            raise
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            with self.get_connection(read_only=True) as conn:
                cursor = conn.execute("SELECT 1")
                result = cursor.fetchone()
                return result[0] == 1
        except Exception as e:
            self.logger.error(f"数据库连接测试失败: {e}")
            return False


# 全局数据库管理器实例
db_manager = DatabaseManager()


if __name__ == "__main__":
    # 测试数据库管理器
    print("=== 数据库管理器测试 ===")
    
    # 测试连接
    if db_manager.test_connection():
        print("✓ 数据库连接测试通过")
        
        # 获取表列表
        try:
            tables = db_manager.get_table_list()
            print(f"✓ 发现 {len(tables)} 个表: {tables}")
            
            # 获取数据库架构
            schema = db_manager.get_database_schema()
            print(f"✓ 数据库架构获取成功，包含 {schema['table_count']} 个表")
            
        except Exception as e:
            print(f"✗ 测试失败: {e}")
    else:
        print("✗ 数据库连接测试失败")