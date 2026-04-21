#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Adam Server API Python Demo
演示基于 JWT 的完整 API 调用流程：
1. 用户登录获取 JWT token
2. 提交 agent 任务
3. 监控任务状态
4. 发送继续消息
5. 判断任务是否完全结束
"""

# ==================== 配置常量 ====================
# 请在这里填写您的配置信息

# 服务器配置
SERVER_URL = "https://sidereus-ai.com"  # 修改为您的服务器地址
DEV_SERVER_URL = "https://dev.sidereus-ai.com"

# 登录凭证
USERNAME = "admin"  # 修改为您的用户名
PASSWORD = "E=m*c^2+!"  # 修改为您的密码
DEV_USERNAME = "admin"
DEV_PASSWORD = "admin666"

# 任务配置
DEFAULT_TOOLBOX = "SPONGE"  # 默认工具箱
DEFAULT_WORKSPACE_ID = None  # 默认工作空间ID，None表示个人空间

# 超时配置
MAX_WAIT_TIME = 12 * 60 * 60 * 1  # 任务完成最大等待时间（秒）
CHECK_INTERVAL = 5   # 状态检查间隔（秒）

# 演示任务配置
DEMO_TASK_MESSAGE = "帮我准备PDB 4B1Y的分子动力学模拟文件；"
DEMO_CONTINUE_MESSAGES = [
    "继续",
    "继续",
    "继续",
    "继续",
    "继续",
    "继续",
    "继续",
]

# 任务完成判断配置
COMPLETION_KEYWORDS = [
    "任务完成", "完成了", "finished", "done", "结束了",
    "已完成", "执行完毕", "处理完成", "全部完成"
]  # 用于判断任务是否完成的关键词

# ==================== 代码实现 ====================

import requests
import time
import json
import os
from typing import Optional, Dict, Any, List


class AdamAPIClient:
    """Adam API 客户端封装类"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.jwt_token: Optional[str] = None
        self.session = requests.Session()
        
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头，包含 JWT token"""
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        if self.jwt_token:
            headers['Authorization'] = f'Bearer {self.jwt_token}'
        return headers
    
    def login(self, username: str, password: str) -> Dict[str, Any]:
        """
        用户登录获取 JWT token
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            登录响应数据
        """
        url = f"{self.base_url}/api/login"
        data = {
            "username": username,
            "password": password
        }
        
        response = self.session.post(url, json=data, headers=self._get_headers())
        response.raise_for_status()
        
        result = response.json()
        if result.get('success') and result.get('jwt'):
            self.jwt_token = result['jwt']
            print(f"✅ 登录成功！用户: {result.get('nickname', username)}")
        else:
            raise Exception(f"登录失败: {result.get('message', '未知错误')}")
            
        return result
    
    def get_user_info(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        url = f"{self.base_url}/api/me"
        response = self.session.get(url, headers=self._get_headers())
        response.raise_for_status()
        
        result = response.json()
        if result.get('success'):
            print(f"📋 用户信息: {result.get('nickname')} (tier: {result.get('tier', 'basic')})")
        return result
    
    def upload_file(self, file_path: str, task_id: Optional[str] = None) -> Dict[str, Any]:
        """
        上传文件
        
        Args:
            file_path: 本地文件路径
            task_id: 任务ID，可选
            
        Returns:
            文件上传响应
        """
        url = f"{self.base_url}/api/upload"
        
        if not os.path.exists(file_path):
            raise Exception(f"文件不存在: {file_path}")
            
        try:
            with open(file_path, 'rb') as file:
                files = {'file': file}
                data = {}
                if task_id:
                    data['taskId'] = task_id
                    
                response = self.session.post(url, files=files, data=data, 
                                          headers={'Authorization': f'Bearer {self.jwt_token}'})
                response.raise_for_status()
                
                result = response.json()
                if result.get('success'):
                    file_info = result.get('file', {})
                    print(f"📁 文件上传成功！")
                    if task_id:
                        print(f"   关联任务ID: {task_id}")
                    print(f"   文件ID: {file_info.get('id')}")
                    print(f"   文件名: {file_info.get('name')}")
                    print(f"   文件大小: {file_info.get('size')} bytes")
                    print(f"   文件类型: {file_info.get('type')}")
                    return result
                else:
                    raise Exception(f"文件上传失败: {result.get('message', '未知错误')}")
                    
        except Exception as e:
            if "413" in str(e):
                raise Exception("文件过大，超过服务器限制")
            raise e

    def create_agent_task(self, message: str, toolbox: str = DEFAULT_TOOLBOX, 
                         workspace_id: Optional[int] = DEFAULT_WORKSPACE_ID, 
                         file_ids: Optional[List[str]] = None,
                         llm_model: str = "default") -> Dict[str, Any]:
        """
        创建新的 agent 任务
        
        Args:
            message: 任务消息内容
            toolbox: 工具箱名称，默认使用 DEFAULT_TOOLBOX
            workspace_id: 工作空间ID，可选
            file_ids: 文件ID列表，可选
            llm_model: LLM模型名称，默认为 "default"
            
        Returns:
            任务创建响应
        """
        url = f"{self.base_url}/api/message"
        data = {
            "message": message,
            "toolbox": toolbox,
            "llm_model": llm_model
        }
        
        if workspace_id:
            data["workspace_id"] = workspace_id
        if file_ids:
            data["fileIds"] = file_ids
            
        response = self.session.post(url, json=data, headers=self._get_headers())
        response.raise_for_status()
        
        result = response.json()
        if result.get('success'):
            task_id = result.get('taskId')
            print(f"🚀 任务创建成功！任务ID: {task_id}")
        else:
            raise Exception(f"任务创建失败: {result.get('message', '未知错误')}")
            
        return result
    
    def get_task_detail(self, task_id: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        获取任务详情和状态
        
        Args:
            task_id: 任务ID
            limit: 限制返回的消息数量
            
        Returns:
            任务详情
        """
        url = f"{self.base_url}/api/task/{task_id}"
        params = {}
        if limit:
            params['limit'] = limit
            
        response = self.session.get(url, params=params, headers=self._get_headers())
        response.raise_for_status()
        
        result = response.json()
        if not result.get('success'):
            raise Exception(f"获取任务详情失败: {result.get('message', '未知错误')}")
            
        return result
    
    def send_continue_message(self, task_id: str, message: str, 
                             toolbox: Optional[str] = None,
                             file_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        在现有任务中发送继续消息
        
        Args:
            task_id: 任务ID
            message: 消息内容
            toolbox: 工具箱名称，可选
            file_ids: 文件ID列表，可选
            
        Returns:
            消息发送响应
        """
        url = f"{self.base_url}/api/message/{task_id}"
        data = {
            "message": message
        }
        
        if toolbox:
            data["toolbox"] = toolbox
        if file_ids:
            data["fileIds"] = file_ids
            
        response = self.session.post(url, json=data, headers=self._get_headers())
        response.raise_for_status()
        
        result = response.json()
        if result.get('success'):
            print(f"💬 继续消息发送成功")
        else:
            raise Exception(f"发送消息失败: {result.get('message', '未知错误')}")
            
        return result
    
    def is_task_thinking(self, task_id: str) -> bool:
        """
        检查任务是否还在思考中
        
        Args:
            task_id: 任务ID
            
        Returns:
            True 如果任务还在思考中，False 如果已完成
        """
        detail = self.get_task_detail(task_id)
        return detail.get('isThinking', False)
    
    def get_latest_assistant_message(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取最新的助手消息
        
        Args:
            task_id: 任务ID
            
        Returns:
            最新的助手消息，如果没有则返回 None
        """
        messages = self.get_task_messages(task_id)
        for msg in reversed(messages):
            if msg.get('role') == 'assistant':
                return msg
        return None
    
    def is_task_really_completed(self, task_id: str) -> bool:
        """
        通过消息内容智能判断任务是否真正完成
        
        Args:
            task_id: 任务ID
            
        Returns:
            True 如果任务真正完成，False 如果还可以继续
        """
        # 首先检查是否还在思考中
        if self.is_task_thinking(task_id):
            return False
            
        # 获取最新的助手消息
        latest_msg = self.get_latest_assistant_message(task_id)
        if not latest_msg:
            return False
            
        content = latest_msg.get('content', '').lower()
        
        # 检查是否包含完成关键词
        for keyword in COMPLETION_KEYWORDS:
            if keyword.lower() in content:
                return True
                
        # 检查消息长度，如果太短可能还没完成
        if len(content.strip()) < 50:
            return False
            
        # 检查是否包含问题或需要进一步处理的迹象
        question_indicators = ['?', '？', '需要', '还需要', '是否', '要不要', '怎么样']
        for indicator in question_indicators:
            if indicator in content:
                return False
                
        # 默认认为已完成
        return True
    
    def wait_for_task_completion(self, task_id: str, max_wait_time: int = MAX_WAIT_TIME, 
                               check_interval: int = CHECK_INTERVAL) -> Dict[str, Any]:
        """
        等待任务完成
        
        Args:
            task_id: 任务ID
            max_wait_time: 最大等待时间（秒）
            check_interval: 检查间隔（秒）
            
        Returns:
            最终任务详情
        """
        print(f"⏳ 等待任务完成，最大等待时间: {max_wait_time}秒")
        
        start_time = time.time()
        last_print_time = 0
        print_interval = 10 * 60  # 每10分钟(600秒)打印一次
        
        while time.time() - start_time < max_wait_time:
            try:
                detail = self.get_task_detail(task_id)
                is_thinking = detail.get('isThinking', False)
                
                if not is_thinking:
                    print(f"✅ 任务已完成！")
                    return detail
                    
                current_time = time.time()
                if current_time - last_print_time >= print_interval:
                    print(f"🤔 任务仍在执行中...")
                    last_print_time = current_time
                    
                time.sleep(check_interval)
                
            except Exception as e:
                print(f"❌ 检查任务状态时出错: {e}")
                time.sleep(check_interval)
                
        print(f"⏰ 等待超时，任务可能仍在执行中")
        return self.get_task_detail(task_id)
    
    def smart_wait_and_interact(self, task_id: str, continue_messages: List[str], 
                               max_wait_time: int = MAX_WAIT_TIME) -> Dict[str, Any]:
        """
        智能等待并进行多轮交互，循环发送继续消息直到任务真正完成
        
        Args:
            task_id: 任务ID
            continue_messages: 继续消息列表
            max_wait_time: 每轮最大等待时间
            
        Returns:
            最终任务详情
        """
        message_index = 0
        round_count = 0
        
        while True:
            # 等待当前任务完成
            print(f"⏳ 第{round_count + 1}轮：等待任务执行完成...")
            self.wait_for_task_completion(task_id, max_wait_time)
            
            # 智能判断是否真正完成
            if self.is_task_really_completed(task_id):
                print(f"✅ 智能检测：任务已真正完成！结束交互。")
                break
                
            # 获取最新消息内容用于判断
            latest_msg = self.get_latest_assistant_message(task_id)
            if latest_msg:
                content = latest_msg.get('content', '')
                print(f"📝 最新助手回复预览: {content[:100]}...")
            
            # 循环发送继续消息
            continue_msg = continue_messages[message_index % len(continue_messages)]
            print(f"💬 发送继续消息 (第{round_count + 1}轮, 消息{message_index + 1}): {continue_msg}")
            
            try:
                self.send_continue_message(task_id, continue_msg)
                message_index += 1
                round_count += 1
            except Exception as e:
                print(f"❌ 发送继续消息失败: {e}")
                break
                
        # 获取最终任务详情
        final_detail = self.get_task_detail(task_id)
        print(f"🎯 总共进行了 {round_count} 轮交互")
        return final_detail
    
    def get_task_messages(self, task_id: str) -> List[Dict[str, Any]]:
        """获取任务的所有消息"""
        detail = self.get_task_detail(task_id)
        return detail.get('messages', [])
    
    def print_task_messages(self, task_id: str):
        """打印任务的所有消息"""
        messages = self.get_task_messages(task_id)
        print(f"\n📨 任务 {task_id} 的消息历史:")
        print("=" * 50)
        
        for msg in messages:
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')
            created_at = msg.get('created_at', '')
            
            if role == 'user':
                print(f"👤 用户 ({created_at}):")
            elif role == 'assistant':
                print(f"🤖 助手 ({created_at}):")
            else:
                print(f"🔧 {role} ({created_at}):")
                
            print(f"   {content[:200]}{'...' if len(content) > 200 else ''}")
            print("-" * 30)


def demo_file_upload_workflow():
    """演示文件上传的完整工作流程"""
    
    # 创建客户端
    client = AdamAPIClient(DEV_SERVER_URL)
    
    try:
        # 1. 登录获取 JWT
        print("🔐 步骤1: 用户登录")
        login_result = client.login(USERNAME, PASSWORD)
        
        # 2. 获取用户信息
        print("\n👤 步骤2: 获取用户信息")
        user_info = client.get_user_info()
        
        # 3. 使用现有的PDB文件
        print("\n📝 步骤3: 使用现有的PDB文件")
        demo_file_path = "demo_protein.pdb"
        if not os.path.exists(demo_file_path):
            raise Exception(f"PDB文件不存在: {demo_file_path}")
        print(f"   使用现有PDB文件: {demo_file_path}")
        
        # 4. 上传文件（不关联任务）
        print("\n📁 步骤4: 上传现有PDB文件")
        upload_result = client.upload_file(demo_file_path)
        file_id = upload_result['file']['id']
        
        # 5. 创建 agent 任务并关联文件
        print("\n🚀 步骤5: 创建 agent 任务并关联上传的文件")
        task_message = f"请分析这个蛋白质结构文件，告诉我它的基本信息"
        task_result = client.create_agent_task(task_message, file_ids=[file_id])
        task_id = task_result['taskId']
        
        # 6. 等待任务完成
        print("\n⏳ 步骤6: 等待任务完成")
        final_detail = client.wait_for_task_completion(task_id)
        
        # 7. 打印任务结果
        print("\n📋 步骤7: 任务执行结果")
        client.print_task_messages(task_id)
        
        print("\n🎉 文件上传演示流程成功结束！")
        
    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


def demo_complete_workflow():
    """演示完整的工作流程"""
    
    # 创建客户端
    client = AdamAPIClient(DEV_SERVER_URL)
    
    try:
        # 1. 登录获取 JWT
        print("🔐 步骤1: 用户登录")
        login_result = client.login(DEV_USERNAME, DEV_PASSWORD)
        
        # 2. 获取用户信息
        print("\n👤 步骤2: 获取用户信息")
        user_info = client.get_user_info()
        
        # 3. 创建 agent 任务
        print("\n🚀 步骤3: 创建 agent 任务")
        task_result = client.create_agent_task(DEMO_TASK_MESSAGE)
        task_id = task_result['taskId']
        
        # 4. 智能等待并进行多轮交互
        print("\n🧠 步骤4: 智能监控任务状态并进行多轮交互")
        final_detail = client.smart_wait_and_interact(task_id, DEMO_CONTINUE_MESSAGES)
        
        # 5. 打印最终结果
        print("\n📋 步骤5: 最终任务结果")
        client.print_task_messages(task_id)
        
        print("\n🎉 完整演示流程成功结束！")
        
    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()




if __name__ == "__main__":
    print("🎯 Adam Server API Python Demo")
    print("=" * 50)
    
    # 让用户选择演示类型
    print("请选择演示类型:")
    print("1. 完整工作流程演示（默认）")
    print("2. 文件上传演示")
    
    try:
        choice = input("请输入选择 (1-2, 默认为1): ").strip()
        
        if choice == "2":
            print("\n🚀 运行文件上传演示...")
            demo_file_upload_workflow()
        else:
            print("\n🚀 运行完整工作流程演示...")
            demo_complete_workflow()
            
    except KeyboardInterrupt:
        print("\n\n👋 演示已取消")
    except Exception as e:
        print(f"\n❌ 演示出错: {e}")
        import traceback
        traceback.print_exc()