#!/usr/bin/env python3
"""
ATPS平台环境验证脚本
验证所有服务是否正常运行
"""

import sys
import time
from typing import Dict, Tuple
import psycopg2
from neo4j import GraphDatabase
import redis
import pika
import requests
from colorama import init, Fore, Style

# 初始化colorama
init(autoreset=True)

class ServiceChecker:
    """服务检查器"""
    
    def __init__(self):
        self.results = {}
    
    def print_header(self):
        """打印检查头部"""
        print("\n" + "="*60)
        print(Fore.CYAN + Style.BRIGHT + "  ATPS Platform Environment Verification")
        print("="*60 + "\n")
    
    def print_result(self, service: str, status: bool, message: str = ""):
        """打印检查结果"""
        icon = "✓" if status else "✗"
        color = Fore.GREEN if status else Fore.RED
        status_text = "OK" if status else "FAILED"
        
        print(f"{color}{icon} {service:.<40} {status_text}{Style.RESET_ALL}")
        if message:
            print(f"  {Fore.YELLOW}→ {message}{Style.RESET_ALL}")
        
        self.results[service] = status
    
    def check_postgres(self) -> Tuple[bool, str]:
        """检查PostgreSQL连接"""
        try:
            conn = psycopg2.connect(
                host="localhost",
                port=5432,
                database="atps_db",
                user="atps_user",
                password="atps_password_2025"
            )
            cursor = conn.cursor()
            
            # 检查版本
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]
            
            # 检查表是否存在
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_schema = 'public';
            """)
            table_count = cursor.fetchone()[0]
            
            # 检查pgvector扩展
            cursor.execute("""
                SELECT COUNT(*) FROM pg_extension 
                WHERE extname = 'vector';
            """)
            has_vector = cursor.fetchone()[0] > 0
            
            cursor.close()
            conn.close()
            
            if table_count < 10:
                return False, f"仅发现{table_count}个表，预期至少10个"
            if not has_vector:
                return False, "pgvector扩展未安装"
            
            return True, f"PostgreSQL {version.split()[1]}, {table_count}个表"
        
        except Exception as e:
            return False, str(e)
    
    def check_neo4j(self) -> Tuple[bool, str]:
        """检查Neo4j连接"""
        try:
            driver = GraphDatabase.driver(
                "bolt://localhost:7687",
                auth=("neo4j", "atps_neo4j_2025")
            )
            
            with driver.session() as session:
                # 检查版本
                result = session.run("CALL dbms.components() YIELD name, versions")
                record = result.single()
                version = record["versions"][0]
                
                # 检查节点数量
                result = session.run("MATCH (n) RETURN count(n) as count")
                node_count = result.single()["count"]
                
                # 检查GDS插件
                result = session.run("""
                    CALL dbms.procedures() 
                    YIELD name 
                    WHERE name STARTS WITH 'gds.'
                    RETURN count(name) as count
                """)
                gds_count = result.single()["count"]
            
            driver.close()
            
            if node_count < 5:
                return False, f"仅有{node_count}个节点，初始化可能未完成"
            if gds_count == 0:
                return False, "GDS插件未安装"
            
            return True, f"Neo4j {version}, {node_count}个节点, {gds_count}个GDS过程"
        
        except Exception as e:
            return False, str(e)
    
    def check_redis(self) -> Tuple[bool, str]:
        """检查Redis连接"""
        try:
            client = redis.Redis(
                host='localhost',
                port=6379,
                password='atps_redis_2025',
                decode_responses=True
            )
            
            # 测试连接
            client.ping()
            
            # 获取信息
            info = client.info()
            version = info['redis_version']
            used_memory = info['used_memory_human']
            
            # 测试读写
            client.set('test_key', 'test_value')
            value = client.get('test_key')
            client.delete('test_key')
            
            if value != 'test_value':
                return False, "读写测试失败"
            
            return True, f"Redis {version}, 内存使用: {used_memory}"
        
        except Exception as e:
            return False, str(e)
    
    def check_rabbitmq(self) -> Tuple[bool, str]:
        """检查RabbitMQ连接"""
        try:
            credentials = pika.PlainCredentials('atps_user', 'atps_rabbitmq_2025')
            parameters = pika.ConnectionParameters(
                'localhost',
                5672,
                '/',
                credentials
            )
            
            connection = pika.BlockingConnection(parameters)
            channel = connection.channel()
            
            # 声明一个测试队列
            channel.queue_declare(queue='test_queue', durable=True)
            channel.queue_delete(queue='test_queue')
            
            connection.close()
            
            # 检查管理API
            response = requests.get(
                'http://localhost:15672/api/overview',
                auth=('atps_user', 'atps_rabbitmq_2025'),
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                version = data.get('rabbitmq_version', 'Unknown')
                return True, f"RabbitMQ {version}"
            else:
                return True, "AMQP OK, Management API未响应"
        
        except Exception as e:
            return False, str(e)
    
    def check_directories(self) -> Tuple[bool, str]:
        """检查必要的目录结构"""
        import os
        
        required_dirs = [
            './data/uploads',
            './data/pdfs',
            './data/markdowns',
            './logs',
            './scripts'
        ]
        
        missing = []
        for dir_path in required_dirs:
            if not os.path.exists(dir_path):
                try:
                    os.makedirs(dir_path, exist_ok=True)
                except Exception:
                    missing.append(dir_path)
        
        if missing:
            return False, f"无法创建目录: {', '.join(missing)}"
        
        return True, f"{len(required_dirs)}个必要目录已就绪"
    
    def check_python_packages(self) -> Tuple[bool, str]:
        """检查Python依赖包"""
        required_packages = {
            'psycopg2': 'PostgreSQL驱动',
            'neo4j': 'Neo4j驱动',
            'redis': 'Redis客户端',
            'fastapi': 'Web框架',
            'pydantic': '数据验证',
            'sqlalchemy': 'ORM',
            'celery': '任务队列',
            'paddleocr': 'OCR引擎',
            'rdkit': '化学计算',
        }
        
        missing = []
        for package, description in required_packages.items():
            try:
                __import__(package)
            except ImportError:
                missing.append(f"{package} ({description})")
        
        if missing:
            return False, f"缺少: {', '.join(missing)}"
        
        return True, f"{len(required_packages)}个核心包已安装"
    
    def run_all_checks(self):
        """运行所有检查"""
        self.print_header()
        
        print(Fore.CYAN + "正在检查基础设施服务...\n")
        
        # 数据库检查
        status, msg = self.check_postgres()
        self.print_result("PostgreSQL数据库", status, msg)
        
        status, msg = self.check_neo4j()
        self.print_result("Neo4j图数据库", status, msg)
        
        # 缓存和消息队列
        status, msg = self.check_redis()
        self.print_result("Redis缓存", status, msg)
        
        status, msg = self.check_rabbitmq()
        self.print_result("RabbitMQ消息队列", status, msg)
        
        # 环境检查
        print(Fore.CYAN + "\n正在检查应用环境...\n")
        
        status, msg = self.check_directories()
        self.print_result("目录结构", status, msg)
        
        status, msg = self.check_python_packages()
        self.print_result("Python依赖包", status, msg)
        
        # 总结
        self.print_summary()
    
    def print_summary(self):
        """打印检查总结"""
        print("\n" + "="*60)
        
        total = len(self.results)
        passed = sum(1 for v in self.results.values() if v)
        failed = total - passed
        
        if failed == 0:
            print(Fore.GREEN + Style.BRIGHT + 
                  f"  ✓ 所有检查通过！({passed}/{total})" + Style.RESET_ALL)
            print("\n  " + Fore.CYAN + "🚀 环境已就绪，可以开始开发！")
            print("\n  下一步：")
            print("    1. 复制 .env.example 为 .env 并配置Gemini API密钥")
            print("    2. 运行 'python -m pytest tests/' 执行单元测试")
            print("    3. 运行 'python main.py' 启动API服务器")
        else:
            print(Fore.RED + Style.BRIGHT + 
                  f"  ✗ {failed}项检查失败 ({passed}/{total}通过)" + Style.RESET_ALL)
            print("\n  " + Fore.YELLOW + "请先解决上述问题后再继续。")
        
        print("="*60 + "\n")
        
        return failed == 0


def main():
    """主函数"""
    checker = ServiceChecker()
    success = checker.run_all_checks()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
