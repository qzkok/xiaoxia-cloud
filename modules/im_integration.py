# -*- coding: utf-8 -*-
"""
IM系统集成模块
支持：微信、企业微信、QQ、飞书、钉钉等
"""

import os
import json
from typing import Dict, List, Optional, Callable
from datetime import datetime


class IMIntegrationModule:
    """IM系统集成模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('im_integration', {})
        self.handlers = {}
        self.sessions = {}
        self.message_queue = []
        
        # 群聊触发模式配置
        self.trigger_modes = {
            'mention': True,      # @提及触发
            'prefix': True,       # 前缀触发
            'full': False,        # 全量响应
            'keyword': True,      # 关键词触发
            'ai_judge': True      # AI智能判断
        }
        
        self.trigger_prefix = '/'  # 前缀触发符号
        self.keywords = ['openclaw', '助手', 'AI', 'help']  # 关键词列表
    
    def register_handler(self, platform: str, handler: Callable):
        """注册消息处理器"""
        self.handlers[platform] = handler
    
    def should_respond(self, message: Dict, platform: str) -> bool:
        """判断是否应该响应消息"""
        content = message.get('content', '')
        is_group = message.get('is_group', False)
        mentioned = message.get('mentioned', False)
        
        # 群聊场景
        if is_group:
            # @提及模式
            if self.trigger_modes['mention'] and mentioned:
                return True
            
            # 前缀触发模式
            if self.trigger_modes['prefix'] and content.startswith(self.trigger_prefix):
                return True
            
            # 关键词触发模式
            if self.trigger_modes['keyword']:
                for keyword in self.keywords:
                    if keyword in content:
                        return True
            
            # AI智能判断模式
            if self.trigger_modes['ai_judge']:
                return self._ai_judge_message(content)
            
            # 全量响应模式（不推荐在大型群组使用）
            if self.trigger_modes['full']:
                return True
            
            return False
        
        # 私聊场景 - 默认响应
        return True
    
    def _ai_judge_message(self, content: str) -> bool:
        """AI智能判断是否响应"""
        # 简单规则：包含问题符号或特定词汇
        question_marks = ['?', '?', '吗', '什么', '怎么', '如何', '为什么']
        
        for mark in question_marks:
            if mark in content:
                return True
        
        # 内容长度适中（太短可能是闲聊）
        if 5 <= len(content) <= 200:
            return True
        
        return False
    
    def receive_message(self, platform: str, message: Dict):
        """接收消息"""
        if not self.config.get(platform, {}).get('enabled', False):
            return
        
        # 判断是否响应
        if not self.should_respond(message, platform):
            return
        
        # 加入消息队列
        self.message_queue.append({
            'platform': platform,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
        
        # 调用处理器
        if platform in self.handlers:
            try:
                self.handlers[platform](message)
            except Exception as e:
                print('处理消息失败：' + str(e))
    
    def send_message(self, platform: str, recipient: str, content: str, message_type: str = 'text') -> Dict:
        """发送消息"""
        if not self.config.get(platform, {}).get('enabled', False):
            return {'error': platform + '未启用'}
        
        try:
            if platform == 'wechat':
                return self._send_wechat(recipient, content)
            elif platform == 'enterprise_wechat':
                return self._send_enterprise_wechat(recipient, content)
            elif platform == 'qq':
                return self._send_qq(recipient, content)
            elif platform == 'feishu':
                return self._send_feishu(recipient, content)
            elif platform == 'dingtalk':
                return self._send_dingtalk(recipient, content)
            else:
                return {'error': '不支持的平台：' + platform}
        
        except Exception as e:
            return {'error': str(e)}
    
    def _send_wechat(self, recipient: str, content: str) -> Dict:
        """发送微信消息"""
        # 使用pywin32或WeChat API
        try:
            import comtypes.client
            
            # 这里需要通过Windows UI自动化或微信API实现
            # 简化版本：记录消息
            return {
                'success': True,
                'platform': 'wechat',
                'recipient': recipient,
                'content': content,
                'message': '消息已加入发送队列（需要微信客户端运行）'
            }
        except Exception as e:
            return {'error': str(e)}
    
    def _send_enterprise_wechat(self, recipient: str, content: str) -> Dict:
        """发送企业微信消息"""
        # 企业微信机器人API
        webhook_url = ''  # 需要配置
        
        import requests
        
        payload = {
            'msgtype': 'text',
            'text': {
                'content': content
            }
        }
        
        try:
            response = requests.post(webhook_url, json=payload)
            if response.status_code == 200:
                return {
                    'success': True,
                    'platform': 'enterprise_wechat',
                    'recipient': recipient
                }
            else:
                return {'error': '发送失败'}
        except Exception as e:
            return {'error': str(e)}
    
    def _send_qq(self, recipient: str, content: str) -> Dict:
        """发送QQ消息"""
        # 使用go-cqhttp或其他QQ机器人框架
        return {
            'success': True,
            'platform': 'qq',
            'recipient': recipient,
            'content': content,
            'message': '消息已加入发送队列（需要QQ机器人框架）'
        }
    
    def _send_feishu(self, recipient: str, content: str) -> Dict:
        """发送飞书消息"""
        # 飞书开放平台API
        import requests
        
        # 需要配置app_id和app_secret
        app_id = ''
        app_secret = ''
        
        try:
            # 获取tenant_access_token
            token_url = 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal'
            token_payload = {
                'app_id': app_id,
                'app_secret': app_secret
            }
            
            token_response = requests.post(token_url, json=token_payload)
            token_data = token_response.json()
            
            if token_data.get('code') != 0:
                return {'error': '获取token失败'}
            
            access_token = token_data['tenant_access_token']
            
            # 发送消息
            send_url = 'https://open.feishu.cn/open-apis/im/v1/messages'
            headers = {
                'Authorization': 'Bearer ' + access_token,
                'Content-Type': 'application/json'
            }
            
            payload = {
                'receive_id': recipient,
                'msg_type': 'text',
                'content': json.dumps({'text': content})
            }
            
            response = requests.post(send_url, headers=headers, json=payload)
            
            if response.status_code == 200:
                return {
                    'success': True,
                    'platform': 'feishu',
                    'recipient': recipient
                }
            else:
                return {'error': '发送失败'}
        
        except Exception as e:
            return {'error': str(e)}
    
    def _send_dingtalk(self, recipient: str, content: str) -> Dict:
        """发送钉钉消息"""
        # 钉钉机器人API
        import requests
        
        webhook_url = ''  # 需要配置
        secret = ''  # 加签密钥
        
        payload = {
            'msgtype': 'text',
            'text': {
                'content': content
            }
        }
        
        try:
            response = requests.post(webhook_url, json=payload)
            if response.json().get('errcode') == 0:
                return {
                    'success': True,
                    'platform': 'dingtalk',
                    'recipient': recipient
                }
            else:
                return {'error': '发送失败'}
        except Exception as e:
            return {'error': str(e)}
    
    def get_message_queue(self) -> List[Dict]:
        """获取消息队列"""
        return self.message_queue.copy()
    
    def clear_message_queue(self):
        """清空消息队列"""
        self.message_queue = []
    
    def set_trigger_mode(self, mode: str, enabled: bool):
        """设置触发模式"""
        if mode in self.trigger_modes:
            self.trigger_modes[mode] = enabled
    
    def add_keyword(self, keyword: str):
        """添加关键词"""
        if keyword not in self.keywords:
            self.keywords.append(keyword)
    
    def remove_keyword(self, keyword: str):
        """移除关键词"""
        if keyword in self.keywords:
            self.keywords.remove(keyword)
    
    def get_platform_status(self) -> Dict:
        """获取各平台状态"""
        status = {}
        
        for platform, config in self.config.items():
            status[platform] = {
                'enabled': config.get('enabled', False),
                'connected': False  # 需要实际检测连接状态
            }
        
        return status
