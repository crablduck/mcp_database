#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP数据库查询服务器

基于模型上下文协议(MCP)的SQLite数据库查询服务器实现。
提供标准化的数据库访问接口，支持工具调用、资源访问和提示模板。
"""

import asyncio
import json
import logging
import sys
from typing import Any, Dict, List, Optional
from datetime import datetime

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    LoggingLevel, CallToolRequest, ReadResourceRequest, ListResourcesRequest,
    ListToolsRequest, Prompt, GetPromptRequest, ListPromptsRequest
)

from database_manager import db_manager, QueryResult, TableInfo
from config import config


# 配置日志
logging.basicConfig(
    level=getattr(logging, config.mcp.log_level, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(config.logging.log_file_path, encoding='utf-8')
    ] if config.logging.console_logging else [
        logging.FileHandler(config.logging.log_file_path, encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


class MCPDatabaseServer:
    """MCP数据库服务器类"""
    
    def __init__(self):
        self.server = Server(config.mcp.service_name)
        self.setup_handlers()
        logger.info(f"MCP数据库服务器初始化完成: {config.mcp.service_name} v{config.mcp.service_version}")
    
    def setup_handlers(self):
        """设置MCP协议处理器"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """列出所有可用的工具"""
            return [
                Tool(
                    name="query_database",
                    description="执行SQL查询并返回结果。支持SELECT和PRAGMA语句，自动应用安全限制。",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "要执行的SQL查询语句"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "结果行数限制（可选，默认1000行）",
                                "minimum": 1,
                                "maximum": config.security.max_result_rows
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="get_table_info",
                    description="获取指定表的详细信息，包括列定义、数据类型、索引等。",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "表名"
                            }
                        },
                        "required": ["table_name"]
                    }
                ),
                Tool(
                    name="list_tables",
                    description="列出数据库中所有可访问的表。",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                Tool(
                    name="get_table_sample",
                    description="获取指定表的示例数据（前几行）。",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "表名"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "返回的行数（默认5行）",
                                "minimum": 1,
                                "maximum": 50
                            }
                        },
                        "required": ["table_name"]
                    }
                ),
                Tool(
                    name="get_database_schema",
                    description="获取完整的数据库架构信息，包括所有表的结构。",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
            """处理工具调用"""
            try:
                logger.info(f"调用工具: {name}，参数: {arguments}")
                
                if name == "query_database":
                    return await self._handle_query_database(arguments)
                elif name == "get_table_info":
                    return await self._handle_get_table_info(arguments)
                elif name == "list_tables":
                    return await self._handle_list_tables(arguments)
                elif name == "get_table_sample":
                    return await self._handle_get_table_sample(arguments)
                elif name == "get_database_schema":
                    return await self._handle_get_database_schema(arguments)
                else:
                    raise ValueError(f"未知的工具: {name}")
                    
            except Exception as e:
                logger.error(f"工具调用失败 {name}: {e}")
                return [TextContent(
                    type="text",
                    text=f"错误: {str(e)}"
                )]
        
        @self.server.list_resources()
        async def handle_list_resources() -> List[Resource]:
            """列出所有可用的资源"""
            try:
                tables = db_manager.get_table_list()
                resources = []
                
                # 添加数据库架构资源
                resources.append(Resource(
                    uri="database://schema",
                    name="数据库架构",
                    description="完整的数据库架构信息，包括所有表的结构",
                    mimeType="application/json"
                ))
                
                # 为每个表添加资源
                for table in tables:
                    resources.append(Resource(
                        uri=f"database://table/{table}",
                        name=f"表: {table}",
                        description=f"表 {table} 的结构和示例数据",
                        mimeType="application/json"
                    ))
                
                return resources
                
            except Exception as e:
                logger.error(f"列出资源失败: {e}")
                return []
        
        @self.server.read_resource()
        async def handle_read_resource(uri: str) -> str:
            """获取指定资源的内容"""
            try:
                logger.info(f"获取资源: {uri}")
                
                if uri == "database://schema":
                    schema = db_manager.get_database_schema()
                    return json.dumps(schema, ensure_ascii=False, indent=2)
                
                elif uri.startswith("database://table/"):
                    table_name = uri.split("/")[-1]
                    table_info = db_manager.get_table_info(table_name)
                    sample_data = db_manager.get_table_sample_data(table_name, 5)
                    
                    resource_data = {
                        "table_name": table_info.name,
                        "columns": table_info.columns,
                        "row_count": table_info.row_count,
                        "indexes": table_info.indexes,
                        "sample_data": {
                            "columns": sample_data.columns,
                            "rows": sample_data.rows[:5]  # 限制示例数据
                        }
                    }
                    
                    return json.dumps(resource_data, ensure_ascii=False, indent=2)
                
                else:
                    raise ValueError(f"未知的资源URI: {uri}")
                    
            except Exception as e:
                logger.error(f"获取资源失败 {uri}: {e}")
                raise
        
        @self.server.list_prompts()
        async def handle_list_prompts() -> List[Prompt]:
            """列出所有可用的提示模板"""
            return [
                Prompt(
                    name="analyze_table",
                    description="分析指定表的数据结构和内容",
                    arguments=[
                        {
                            "name": "table_name",
                            "description": "要分析的表名",
                            "required": True
                        }
                    ]
                ),
                Prompt(
                    name="generate_query",
                    description="根据需求生成SQL查询语句",
                    arguments=[
                        {
                            "name": "requirement",
                            "description": "查询需求描述",
                            "required": True
                        },
                        {
                            "name": "table_name",
                            "description": "目标表名（可选）",
                            "required": False
                        }
                    ]
                ),
                Prompt(
                    name="database_summary",
                    description="生成数据库的整体摘要报告",
                    arguments=[]
                )
            ]
        
        @self.server.get_prompt()
        async def handle_get_prompt(name: str, arguments: Dict[str, str]) -> str:
            """获取指定提示模板的内容"""
            try:
                logger.info(f"获取提示模板: {name}，参数: {arguments}")
                
                if name == "analyze_table":
                    table_name = arguments.get("table_name")
                    if not table_name:
                        raise ValueError("缺少必需参数: table_name")
                    
                    table_info = db_manager.get_table_info(table_name)
                    sample_data = db_manager.get_table_sample_data(table_name, 3)
                    
                    prompt = f"""请分析以下数据库表的结构和内容：

表名: {table_info.name}
总行数: {table_info.row_count}

列定义:
"""
                    for col in table_info.columns:
                        prompt += f"- {col['name']} ({col['type']}){'[主键]' if col['primary_key'] else ''}{'[非空]' if col['notnull'] else ''}\n"
                    
                    if table_info.indexes:
                        prompt += "\n索引:\n"
                        for idx in table_info.indexes:
                            prompt += f"- {idx['name']} ({'唯一' if idx['unique'] else '普通'}): {', '.join(idx['columns'])}\n"
                    
                    prompt += f"\n示例数据 (前{len(sample_data.rows)}行):\n"
                    prompt += f"列名: {', '.join(sample_data.columns)}\n"
                    for i, row in enumerate(sample_data.rows, 1):
                        prompt += f"第{i}行: {', '.join(str(v) for v in row)}\n"
                    
                    prompt += "\n请提供对这个表的分析，包括数据特征、可能的用途和查询建议。"
                    
                    return prompt
                
                elif name == "generate_query":
                    requirement = arguments.get("requirement")
                    table_name = arguments.get("table_name")
                    
                    if not requirement:
                        raise ValueError("缺少必需参数: requirement")
                    
                    prompt = f"""请根据以下需求生成SQL查询语句：

需求描述: {requirement}
"""
                    
                    if table_name:
                        table_info = db_manager.get_table_info(table_name)
                        prompt += f"\n目标表: {table_name}\n"
                        prompt += "表结构:\n"
                        for col in table_info.columns:
                            prompt += f"- {col['name']} ({col['type']})\n"
                    else:
                        tables = db_manager.get_table_list()
                        prompt += f"\n可用表: {', '.join(tables)}\n"
                    
                    prompt += "\n请生成符合需求的SQL查询语句，确保语法正确且高效。"
                    
                    return prompt
                
                elif name == "database_summary":
                    schema = db_manager.get_database_schema()
                    
                    prompt = f"""请为以下数据库生成摘要报告：

数据库路径: {schema['database_path']}
表数量: {schema['table_count']}

表详情:
"""
                    
                    for table_name, table_data in schema['tables'].items():
                        prompt += f"\n表: {table_name}\n"
                        prompt += f"- 行数: {table_data['row_count']}\n"
                        prompt += f"- 列数: {len(table_data['columns'])}\n"
                        prompt += f"- 索引数: {len(table_data['indexes'])}\n"
                        
                        col_types = {}
                        for col in table_data['columns']:
                            col_type = col['type']
                            col_types[col_type] = col_types.get(col_type, 0) + 1
                        
                        prompt += f"- 列类型分布: {', '.join(f'{k}({v})' for k, v in col_types.items())}\n"
                    
                    prompt += "\n请提供数据库的整体分析，包括数据规模、结构特点和使用建议。"
                    
                    return prompt
                
                else:
                    raise ValueError(f"未知的提示模板: {name}")
                    
            except Exception as e:
                logger.error(f"获取提示模板失败 {name}: {e}")
                raise
    
    async def _handle_query_database(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """处理数据库查询工具调用"""
        query = arguments.get("query")
        limit = arguments.get("limit")
        
        if not query:
            raise ValueError("缺少必需参数: query")
        
        result = db_manager.execute_query(query, limit)
        
        # 格式化查询结果
        response = f"查询执行成功！\n\n"
        response += f"执行时间: {result.execution_time:.3f} 秒\n"
        response += f"返回行数: {result.row_count}\n\n"
        
        if result.columns:
            response += "结果:\n"
            response += "| " + " | ".join(result.columns) + " |\n"
            response += "|" + "---|" * len(result.columns) + "\n"
            
            for row in result.rows:
                response += "| " + " | ".join(str(v) if v is not None else "NULL" for v in row) + " |\n"
        else:
            response += "查询执行完成，无返回结果。\n"
        
        return [TextContent(type="text", text=response)]
    
    async def _handle_get_table_info(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """处理获取表信息工具调用"""
        table_name = arguments.get("table_name")
        
        if not table_name:
            raise ValueError("缺少必需参数: table_name")
        
        table_info = db_manager.get_table_info(table_name)
        
        response = f"表信息: {table_info.name}\n\n"
        response += f"总行数: {table_info.row_count}\n\n"
        
        response += "列定义:\n"
        response += "| 列名 | 类型 | 非空 | 默认值 | 主键 |\n"
        response += "|------|------|------|--------|------|\n"
        
        for col in table_info.columns:
            response += f"| {col['name']} | {col['type']} | {'是' if col['notnull'] else '否'} | {col['default_value'] or 'NULL'} | {'是' if col['primary_key'] else '否'} |\n"
        
        if table_info.indexes:
            response += "\n索引信息:\n"
            response += "| 索引名 | 类型 | 列 |\n"
            response += "|--------|------|-----|\n"
            
            for idx in table_info.indexes:
                response += f"| {idx['name']} | {'唯一' if idx['unique'] else '普通'} | {', '.join(idx['columns'])} |\n"
        
        return [TextContent(type="text", text=response)]
    
    async def _handle_list_tables(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """处理列出表工具调用"""
        tables = db_manager.get_table_list()
        
        response = f"数据库中共有 {len(tables)} 个可访问的表:\n\n"
        
        for i, table in enumerate(tables, 1):
            try:
                table_info = db_manager.get_table_info(table)
                response += f"{i}. **{table}** - {table_info.row_count} 行，{len(table_info.columns)} 列\n"
            except Exception as e:
                response += f"{i}. **{table}** - 信息获取失败: {e}\n"
        
        return [TextContent(type="text", text=response)]
    
    async def _handle_get_table_sample(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """处理获取表示例数据工具调用"""
        table_name = arguments.get("table_name")
        limit = arguments.get("limit", 5)
        
        if not table_name:
            raise ValueError("缺少必需参数: table_name")
        
        result = db_manager.get_table_sample_data(table_name, limit)
        
        response = f"表 {table_name} 的示例数据 (前 {result.row_count} 行):\n\n"
        
        if result.columns and result.rows:
            response += "| " + " | ".join(result.columns) + " |\n"
            response += "|" + "---|" * len(result.columns) + "\n"
            
            for row in result.rows:
                response += "| " + " | ".join(str(v) if v is not None else "NULL" for v in row) + " |\n"
        else:
            response += "表为空或无法访问。\n"
        
        return [TextContent(type="text", text=response)]
    
    async def _handle_get_database_schema(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """处理获取数据库架构工具调用"""
        schema = db_manager.get_database_schema()
        
        response = f"数据库架构信息\n\n"
        response += f"数据库路径: {schema['database_path']}\n"
        response += f"表数量: {schema['table_count']}\n\n"
        
        for table_name, table_data in schema['tables'].items():
            response += f"## 表: {table_name}\n"
            response += f"- 行数: {table_data['row_count']}\n"
            response += f"- 列数: {len(table_data['columns'])}\n"
            
            response += "- 列定义:\n"
            for col in table_data['columns']:
                flags = []
                if col['primary_key']:
                    flags.append('PK')
                if col['notnull']:
                    flags.append('NOT NULL')
                flag_str = f" ({', '.join(flags)})" if flags else ""
                response += f"  - {col['name']}: {col['type']}{flag_str}\n"
            
            if table_data['indexes']:
                response += "- 索引:\n"
                for idx in table_data['indexes']:
                    idx_type = "唯一索引" if idx['unique'] else "普通索引"
                    response += f"  - {idx['name']} ({idx_type}): {', '.join(idx['columns'])}\n"
            
            response += "\n"
        
        return [TextContent(type="text", text=response)]
    
    async def run(self):
        """运行MCP服务器"""
        # 测试数据库连接
        if not db_manager.test_connection():
            logger.error("数据库连接失败，服务器无法启动")
            return
        
        logger.info("数据库连接测试通过")
        logger.info(f"服务器启动: {config.mcp.service_name} v{config.mcp.service_version}")
        logger.info(f"数据库路径: {config.database.database_path}")
        logger.info(f"只读模式: {config.security.read_only_mode}")
        
        # 使用stdio传输运行服务器
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name=config.mcp.service_name,
                    server_version=config.mcp.service_version,
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )


async def main():
    """主函数"""
    try:
        # 验证配置
        from config import validate_config
        if not validate_config():
            logger.error("配置验证失败，请检查配置文件")
            return
        
        # 创建并运行服务器
        server = MCPDatabaseServer()
        await server.run()
        
    except KeyboardInterrupt:
        logger.info("服务器被用户中断")
    except Exception as e:
        logger.error(f"服务器运行错误: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())