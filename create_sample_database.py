#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建示例数据库

该脚本用于创建一个包含示例数据的SQLite数据库，用于测试MCP数据库查询服务。
包含用户、订单、产品等常见业务表。
"""

import sqlite3
import os
from datetime import datetime, timedelta
import random


def create_sample_database(db_path: str = "sample_data.db"):
    """创建示例数据库"""
    
    # 如果数据库文件已存在，先删除
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"已删除现有数据库文件: {db_path}")
    
    # 创建数据库连接
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 创建用户表
        cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) UNIQUE NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            age INTEGER,
            city VARCHAR(50),
            registration_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
        """)
        
        # 创建产品表
        cursor.execute("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL,
            category VARCHAR(50) NOT NULL,
            price DECIMAL(10, 2) NOT NULL,
            stock_quantity INTEGER DEFAULT 0,
            description TEXT,
            created_date DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # 创建订单表
        cursor.execute("""
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_amount DECIMAL(10, 2) NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            shipping_address TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)
        
        # 创建订单详情表
        cursor.execute("""
        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price DECIMAL(10, 2) NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
        """)
        
        # 创建日志表
        cursor.execute("""
        CREATE TABLE activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action VARCHAR(50) NOT NULL,
            description TEXT,
            ip_address VARCHAR(45),
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX idx_users_email ON users(email)")
        cursor.execute("CREATE INDEX idx_users_city ON users(city)")
        cursor.execute("CREATE INDEX idx_products_category ON products(category)")
        cursor.execute("CREATE INDEX idx_orders_user_id ON orders(user_id)")
        cursor.execute("CREATE INDEX idx_orders_date ON orders(order_date)")
        cursor.execute("CREATE INDEX idx_order_items_order_id ON order_items(order_id)")
        cursor.execute("CREATE INDEX idx_activity_logs_user_id ON activity_logs(user_id)")
        cursor.execute("CREATE INDEX idx_activity_logs_timestamp ON activity_logs(timestamp)")
        
        print("数据库表结构创建完成")
        
        # 插入示例用户数据
        users_data = [
            ('alice_wang', 'alice@example.com', '王小丽', 28, '北京'),
            ('bob_chen', 'bob@example.com', '陈大明', 35, '上海'),
            ('carol_li', 'carol@example.com', '李小红', 24, '广州'),
            ('david_zhang', 'david@example.com', '张伟', 31, '深圳'),
            ('emma_liu', 'emma@example.com', '刘美美', 27, '杭州'),
            ('frank_wu', 'frank@example.com', '吴强', 29, '成都'),
            ('grace_huang', 'grace@example.com', '黄丽娜', 26, '西安'),
            ('henry_zhou', 'henry@example.com', '周建华', 33, '南京'),
            ('iris_xu', 'iris@example.com', '徐静', 25, '武汉'),
            ('jack_sun', 'jack@example.com', '孙杰', 30, '重庆')
        ]
        
        cursor.executemany(
            "INSERT INTO users (username, email, full_name, age, city) VALUES (?, ?, ?, ?, ?)",
            users_data
        )
        
        # 插入示例产品数据
        products_data = [
            ('iPhone 15 Pro', '电子产品', 8999.00, 50, '最新款苹果手机，性能强劲'),
            ('MacBook Air M2', '电子产品', 9999.00, 30, '轻薄便携的笔记本电脑'),
            ('AirPods Pro', '电子产品', 1999.00, 100, '主动降噪无线耳机'),
            ('Nike Air Max', '服装鞋帽', 899.00, 80, '经典运动鞋，舒适透气'),
            ('Adidas T恤', '服装鞋帽', 299.00, 120, '纯棉运动T恤，多色可选'),
            ('Levi\'s 牛仔裤', '服装鞋帽', 599.00, 60, '经典款牛仔裤，修身版型'),
            ('《Python编程》', '图书', 89.00, 200, 'Python入门经典教程'),
            ('《数据结构与算法》', '图书', 128.00, 150, '计算机科学基础教材'),
            ('《机器学习实战》', '图书', 99.00, 100, '机器学习实践指南'),
            ('咖啡豆 500g', '食品', 158.00, 300, '精选阿拉比卡咖啡豆'),
            ('有机绿茶', '食品', 88.00, 250, '有机种植绿茶，清香回甘'),
            ('蜂蜜 1kg', '食品', 128.00, 180, '纯天然蜂蜜，营养丰富')
        ]
        
        cursor.executemany(
            "INSERT INTO products (name, category, price, stock_quantity, description) VALUES (?, ?, ?, ?, ?)",
            products_data
        )
        
        # 插入示例订单数据
        base_date = datetime.now() - timedelta(days=30)
        orders_data = []
        order_items_data = []
        
        for i in range(1, 21):  # 创建20个订单
            user_id = random.randint(1, 10)
            order_date = base_date + timedelta(days=random.randint(0, 30))
            status = random.choice(['pending', 'processing', 'shipped', 'delivered', 'cancelled'])
            
            # 随机选择1-3个产品
            num_items = random.randint(1, 3)
            selected_products = random.sample(range(1, 13), num_items)
            
            total_amount = 0
            order_items = []
            
            for product_id in selected_products:
                quantity = random.randint(1, 3)
                # 获取产品价格（这里简化处理，直接使用预定义价格）
                product_prices = [8999.00, 9999.00, 1999.00, 899.00, 299.00, 599.00, 89.00, 128.00, 99.00, 158.00, 88.00, 128.00]
                unit_price = product_prices[product_id - 1]
                
                total_amount += unit_price * quantity
                order_items.append((i, product_id, quantity, unit_price))
            
            orders_data.append((user_id, order_date.isoformat(), total_amount, status, f"地址{i}号"))
            order_items_data.extend(order_items)
        
        cursor.executemany(
            "INSERT INTO orders (user_id, order_date, total_amount, status, shipping_address) VALUES (?, ?, ?, ?, ?)",
            orders_data
        )
        
        cursor.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            order_items_data
        )
        
        # 插入示例活动日志数据
        activities = ['login', 'logout', 'view_product', 'add_to_cart', 'place_order', 'update_profile']
        logs_data = []
        
        for i in range(100):  # 创建100条日志记录
            user_id = random.randint(1, 10)
            action = random.choice(activities)
            description = f"用户执行了{action}操作"
            ip_address = f"192.168.1.{random.randint(1, 254)}"
            timestamp = (base_date + timedelta(days=random.randint(0, 30), 
                                             hours=random.randint(0, 23), 
                                             minutes=random.randint(0, 59))).isoformat()
            
            logs_data.append((user_id, action, description, ip_address, timestamp))
        
        cursor.executemany(
            "INSERT INTO activity_logs (user_id, action, description, ip_address, timestamp) VALUES (?, ?, ?, ?, ?)",
            logs_data
        )
        
        # 提交事务
        conn.commit()
        print(f"示例数据插入完成")
        
        # 显示统计信息
        tables = ['users', 'products', 'orders', 'order_items', 'activity_logs']
        print("\n=== 数据库统计信息 ===")
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"{table}: {count} 条记录")
        
        print(f"\n数据库文件已创建: {db_path}")
        print(f"文件大小: {os.path.getsize(db_path) / 1024:.2f} KB")
        
    except Exception as e:
        print(f"创建数据库时发生错误: {e}")
        conn.rollback()
        raise
    
    finally:
        conn.close()


def verify_database(db_path: str = "sample_data.db"):
    """验证数据库内容"""
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("\n=== 数据库验证 ===")
        
        # 检查表结构
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        print(f"表数量: {len(tables)}")
        print(f"表列表: {', '.join(tables)}")
        
        # 检查索引
        cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")
        indexes = [row[0] for row in cursor.fetchall()]
        print(f"索引数量: {len(indexes)}")
        
        # 示例查询
        print("\n=== 示例查询 ===")
        
        # 查询用户统计
        cursor.execute("SELECT city, COUNT(*) as user_count FROM users GROUP BY city ORDER BY user_count DESC")
        print("用户城市分布:")
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]} 人")
        
        # 查询产品分类统计
        cursor.execute("SELECT category, COUNT(*) as product_count, AVG(price) as avg_price FROM products GROUP BY category")
        print("\n产品分类统计:")
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]} 个产品, 平均价格 ¥{row[2]:.2f}")
        
        # 查询订单状态统计
        cursor.execute("SELECT status, COUNT(*) as order_count, SUM(total_amount) as total_revenue FROM orders GROUP BY status")
        print("\n订单状态统计:")
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]} 个订单, 总金额 ¥{row[2]:.2f}")
        
        print("\n数据库验证完成！")
        return True
        
    except Exception as e:
        print(f"验证数据库时发生错误: {e}")
        return False
    
    finally:
        conn.close()


if __name__ == "__main__":
    print("=== 创建MCP数据库查询服务示例数据库 ===")
    
    db_path = "sample_data.db"
    
    # 创建数据库
    create_sample_database(db_path)
    
    # 验证数据库
    verify_database(db_path)
    
    print("\n示例数据库创建完成！可以使用以下命令启动MCP服务器:")
    print("python mcp_database_server.py")