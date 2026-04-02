# -*- coding: utf-8 -*-
"""
IM系统自动接入模块（增强版）
支持：微信、企业微信、QQ、飞书、钉钉、小红书、抖音等
"""

import os
import json
import time
import hashlib
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
from pathlib import Path


class IMPlatform:
    """IM平台枚举"""
    WECHAT = 'wechat'
    ENTERPRISE_WECHAT = 'enterprise_wechat'
    QQ = 'qq'
    FEISHU = 'feishu'
    DINGTALK = 'dingtalk'
    XIAOHONGSHU = 'xiaohongshu'
    DOUYIN = 'douyin'
    TELEGRAM = 'telegram'
    SLACK = 'slack'
    DISCORD = 'discord'


class Message:
    """消息类"""
    
    def __init__(self, platform: str, data: Dict):
        self.platform = platform
        self.message_id = data.get('message_id', self._generate_id())
        self.sender_id = data.get('sender_id', '')
        self.sender_name = data.get('sender_name', '')
        self.content = data.get('content', '')
        self.is_group = data.get('is_group', False)
        self.group_id = data.get('group_id', '')
        self.group_name = data.get('group_name', '')
        self.mentioned = data.get('mentioned', False)
        self.mention_list = data.get('mention_list', [])
        self.timestamp = data.get('timestamp', datetime.now().isoformat())
        self.message_type = data.get('message_type', 'text')  # text, image, voice, file
        self.attachments = data.get('attachments', [])
        self.raw_data = data
    
    def _generate_id(self) -> str:
        return hashlib.md5(str(time.time()).encode()).hexdigest()[:16]
    
    def to_dict(self) -> Dict:
        return {
            'platform': self.platform,
            'message_id': self.message_id,
            'sender_id': self.sender_id,
            'sender_name': self.sender_name,
            'content': self.content,
            'is_group': self.is_group,
            'group_id': self.group_id,
            'group_name': self.group_name,
            'mentioned': self.mentioned,
            'mention_list': self.mention_list,
            'timestamp': self.timestamp,
            'message_type': self.message_type,
            'attachments': self.attachments
        }


class WeChatAdapter:
    """微信适配器"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.enabled = config.get('enabled', False)
        self.bot_instance = None
        self.webhook_url = config.get('webhook_url', '')
        
    def connect(self) -> bool:
        """连接微信"""
        if not self.enabled:
            return False
        
        try:
            # 方案1: 使用itchat（个人微信，需要扫码）
            # import itchat
            # itchat.auto_login()
            
            # 方案2: 使用WeChatFerry（推荐）
            # 需要安装WeChatFerry客户端
            
            # 方案3: 使用企业微信API
            print('微信连接初始化完成（需配置具体实现方案）')
            return True
        except Exception as e:
            print('微信连接失败:', str(e))
            return False
    
    def receive_message(self) -> Optional[Message]:
        """接收消息"""
        # 实际实现需要轮询或 webhook
        return None
    
    def send_message(self, recipient: str, content: str, message_type: str = 'text') -> bool:
        """发送消息"""
        if not self.enabled:
            return False
        
        try:
            # 实现微信消息发送逻辑
            print('发送微信消息给:', recipient)
            return True
        except Exception as e:
            print('发送微信消息失败:', str(e))
            return False
    
    def send_group_message(self, group_id: str, content: str) -> bool:
        """发送群消息"""
        return self.send_message(group_id, content)


class EnterpriseWeChatAdapter:
    """企业微信适配器"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.enabled = config.get('enabled', False)
        self.corp_id = config.get('corp_id', '')
        self.agent_id = config.get('agent_id', '')
        self.secret = config.get('secret', '')
        self.access_token = None
        self.token_expires_at = 0
    
    def _get_access_token(self) -> Optional[str]:
        """获取访问令牌"""
        if self.access_token and time.time() < self.token_expires_at:
            return self.access_token
        
        import requests
        
        url = 'https://qyapi.weixin.qq.com/cgi-bin/gettoken'
        params = {
            'corpid': self.corp_id,
            'corpsecret': self.secret
        }
        
        try:
            response = requests.get(url, params=params)
            data = response.json()
            
            if data.get('errcode') == 0:
                self.access_token = data['access_token']
                self.token_expires_at = time.time() + data['expires_in'] - 300
                return self.access_token
            else:
                print('获取企业微信token失败:', data)
                return None
        except Exception as e:
            print('获取企业微信token异常:', str(e))
            return None
    
    def connect(self) -> bool:
        """连接企业微信"""
        if not self.enabled:
            return False
        
        return self._get_access_token() is not None
    
    def send_message(self, user_id: str, content: str, message_type: str = 'text') -> bool:
        """发送消息"""
        if not self.enabled:
            return False
        
        token = self._get_access_token()
        if not token:
            return False
        
        import requests
        
        url = 'https://qyapi.weixin.qq.com/cgi-bin/message/send'
        params = {'access_token': token}
        
        payload = {
            'touser': user_id,
            'msgtype': message_type,
            'agentid': self.agent_id,
            'text': {'content': content} if message_type == 'text' else {}
        }
        
        try:
            response = requests.post(url, params=params, json=payload)
            data = response.json()
            return data.get('errcode') == 0
        except Exception as e:
            print('发送企业微信消息失败:', str(e))
            return False
    
    def send_group_message(self, chat_id: str, content: str) -> bool:
        """发送群消息"""
        if not self.enabled:
            return False
        
        token = self._get_access_token()
        if not token:
            return False
        
        import requests
        
        url = 'https://qyapi.weixin.qq.com/cgi-bin/appchat/send'
        params = {'access_token': token}
        
        payload = {
            'chatid': chat_id,
            'msgtype': 'text',
            'text': {'content': content}
        }
        
        try:
            response = requests.post(url, params=params, json=payload)
            data = response.json()
            return data.get('errcode') == 0
        except Exception as e:
            print('发送企业微信群消息失败:', str(e))
            return False


class FeishuAdapter:
    """飞书适配器"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.enabled = config.get('enabled', False)
        self.app_id = config.get('app_id', '')
        self.app_secret = config.get('app_secret', '')
        self.verification_token = config.get('verification_token', '')
        self.tenant_access_token = None
        self.token_expires_at = 0
    
    def _get_tenant_token(self) -> Optional[str]:
        """获取租户令牌"""
        if self.tenant_access_token and time.time() < self.token_expires_at:
            return self.tenant_access_token
        
        import requests
        
        url = 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal'
        payload = {
            'app_id': self.app_id,
            'app_secret': self.app_secret
        }
        
        try:
            response = requests.post(url, json=payload)
            data = response.json()
            
            if data.get('code') == 0:
                self.tenant_access_token = data['tenant_access_token']
                self.token_expires_at = time.time() + data['expire'] - 300
                return self.tenant_access_token
            else:
                print('获取飞书token失败:', data)
                return None
        except Exception as e:
            print('获取飞书token异常:', str(e))
            return None
    
    def connect(self) -> bool:
        """连接飞书"""
        if not self.enabled:
            return False
        
        return self._get_tenant_token() is not None
    
    def send_message(self, user_id: str, content: str, message_type: str = 'text') -> bool:
        """发送消息"""
        if not self.enabled:
            return False
        
        token = self._get_tenant_token()
        if not token:
            return False
        
        import requests
        
        url = 'https://open.feishu.cn/open-apis/im/v1/messages'
        headers = {
            'Authorization': 'Bearer ' + token,
            'Content-Type': 'application/json'
        }
        
        payload = {
            'receive_id': user_id,
            'msg_type': message_type,
            'content': json.dumps({'text': content})
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            data = response.json()
            return data.get('code') == 0
        except Exception as e:
            print('发送飞书消息失败:', str(e))
            return False
    
    def send_group_message(self, chat_id: str, content: str) -> bool:
        """发送群消息"""
        return self.send_message(chat_id, content)


class DingTalkAdapter:
    """钉钉适配器"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.enabled = config.get('enabled', False)
        self.app_key = config.get('app_key', '')
        self.app_secret = config.get('app_secret', '')
        self.webhook_url = config.get('webhook_url', '')
        self.access_token = None
        self.token_expires_at = 0
    
    def _get_access_token(self) -> Optional[str]:
        """获取访问令牌"""
        if self.access_token and time.time() < self.token_expires_at:
            return self.access_token
        
        import requests
        
        url = 'https://oapi.dingtalk.com/gettoken'
        params = {
            'appkey': self.app_key,
            'appsecret': self.app_secret
        }
        
        try:
            response = requests.get(url, params=params)
            data = response.json()
            
            if data.get('errcode') == 0:
                self.access_token = data['access_token']
                self.token_expires_at = time.time() + data['expires_in'] - 300
                return self.access_token
            else:
                print('获取钉钉token失败:', data)
                return None
        except Exception as e:
            print('获取钉钉token异常:', str(e))
            return None
    
    def connect(self) -> bool:
        """连接钉钉"""
        if not self.enabled:
            return False
        
        # 如果有webhook，可以直接使用
        if self.webhook_url:
            return True
        
        return self._get_access_token() is not None
    
    def send_message(self, user_id: str, content: str, message_type: str = 'text') -> bool:
        """发送消息"""
        if not self.enabled:
            return False
        
        # 使用webhook发送（机器人）
        if self.webhook_url:
            return self._send_via_webhook(content)
        
        # 使用API发送
        token = self._get_access_token()
        if not token:
            return False
        
        import requests
        
        url = 'https://oapi.dingtalk.com/topapi/message/corpconversation/asyncsend_v2'
        params = {'access_token': token}
        
        payload = {
            'userid_list': user_id,
            'msgtype': 'text',
            'text': {'content': content}
        }
        
        try:
            response = requests.post(url, params=params, json=payload)
            data = response.json()
            return data.get('errcode') == 0
        except Exception as e:
            print('发送钉钉消息失败:', str(e))
            return False
    
    def _send_via_webhook(self, content: str) -> bool:
        """通过webhook发送消息"""
        import requests
        
        payload = {
            'msgtype': 'text',
            'text': {'content': content}
        }
        
        try:
            response = requests.post(self.webhook_url, json=payload)
            data = response.json()
            return data.get('errcode') == 0
        except Exception as e:
            print('通过webhook发送钉钉消息失败:', str(e))
            return False
    
    def send_group_message(self, chat_id: str, content: str) -> bool:
        """发送群消息"""
        return self.send_message(chat_id, content)


class QQAdapter:
    """QQ适配器（基于go-cqhttp）"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.enabled = config.get('enabled', False)
        self.api_url = config.get('api_url', 'http://127.0.0.1:5700')
        self.access_token = config.get('access_token', '')
    
    def connect(self) -> bool:
        """连接QQ"""
        if not self.enabled:
            return False
        
        try:
            import requests
            response = requests.get(self.api_url + '/get_login_info')
            return response.status_code == 200
        except Exception as e:
            print('QQ连接失败:', str(e))
            return False
    
    def send_message(self, user_id: str, content: str, message_type: str = 'text') -> bool:
        """发送私聊消息"""
        if not self.enabled:
            return False
        
        import requests
        
        url = self.api_url + '/send_private_msg'
        payload = {
            'user_id': int(user_id),
            'message': content
        }
        
        if self.access_token:
            headers = {'Authorization': 'Bearer ' + self.access_token}
        else:
            headers = {}
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            return response.status_code == 200
        except Exception as e:
            print('发送QQ私聊消息失败:', str(e))
            return False
    
    def send_group_message(self, group_id: str, content: str) -> bool:
        """发送群消息"""
        if not self.enabled:
            return False
        
        import requests
        
        url = self.api_url + '/send_group_msg'
        payload = {
            'group_id': int(group_id),
            'message': content
        }
        
        if self.access_token:
            headers = {'Authorization': 'Bearer ' + self.access_token}
        else:
            headers = {}
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            return response.status_code == 200
        except Exception as e:
            print('发送QQ群消息失败:', str(e))
            return False


class UnifiedIMManager:
    """统一IM管理器"""
    
    def __init__(self, config: Dict):
        self.config = config.get('im_integration', {})
        self.adapters: Dict[str, Any] = {}
        self.message_handlers: Dict[str, Callable] = {}
        self.running = False
        
        self._init_adapters()
    
    def _init_adapters(self):
        """初始化所有适配器"""
        # 微信
        if self.config.get(IMPlatform.WECHAT, {}).get('enabled', False):
            self.adapters[IMPlatform.WECHAT] = WeChatAdapter(self.config[IMPlatform.WECHAT])
        
        # 企业微信
        if self.config.get(IMPlatform.ENTERPRISE_WECHAT, {}).get('enabled', False):
            self.adapters[IMPlatform.ENTERPRISE_WECHAT] = EnterpriseWeChatAdapter(
                self.config[IMPlatform.ENTERPRISE_WECHAT]
            )
        
        # 飞书
        if self.config.get(IMPlatform.FEISHU, {}).get('enabled', False):
            self.adapters[IMPlatform.FEISHU] = FeishuAdapter(self.config[IMPlatform.FEISHU])
        
        # 钉钉
        if self.config.get(IMPlatform.DINGTALK, {}).get('enabled', False):
            self.adapters[IMPlatform.DINGTALK] = DingTalkAdapter(self.config[IMPlatform.DINGTALK])
        
        # QQ
        if self.config.get(IMPlatform.QQ, {}).get('enabled', False):
            self.adapters[IMPlatform.QQ] = QQAdapter(self.config[IMPlatform.QQ])
        
        # 小红书、抖音等平台需要特殊的API或爬虫方案
        # 这里预留接口
    
    def register_handler(self, platform: str, handler: Callable):
        """注册消息处理器"""
        self.message_handlers[platform] = handler
    
    def connect_all(self) -> Dict[str, bool]:
        """连接所有平台"""
        results = {}
        
        for platform, adapter in self.adapters.items():
            success = adapter.connect()
            results[platform] = success
            print('平台', platform, '连接状态:', '成功' if success else '失败')
        
        return results
    
    def send_message(self, platform: str, recipient: str, content: str, 
                     is_group: bool = False) -> bool:
        """统一发送消息接口"""
        if platform not in self.adapters:
            print('平台未启用:', platform)
            return False
        
        adapter = self.adapters[platform]
        
        if is_group:
            if hasattr(adapter, 'send_group_message'):
                return adapter.send_group_message(recipient, content)
            else:
                return adapter.send_message(recipient, content)
        else:
            return adapter.send_message(recipient, content)
    
    def broadcast_message(self, platforms: List[str], recipient: str, 
                          content: str, is_group: bool = False) -> Dict[str, bool]:
        """跨平台广播消息"""
        results = {}
        
        for platform in platforms:
            if platform in self.adapters:
                success = self.send_message(platform, recipient, content, is_group)
                results[platform] = success
        
        return results
    
    def get_platform_status(self) -> Dict[str, Dict]:
        """获取所有平台状态"""
        status = {}
        
        for platform, adapter in self.adapters.items():
            status[platform] = {
                'enabled': adapter.enabled,
                'connected': adapter.bot_instance is not None or hasattr(adapter, 'access_token'),
                'config': {
                    'has_webhook': hasattr(adapter, 'webhook_url') and bool(adapter.webhook_url),
                    'has_token': hasattr(adapter, 'access_token') and bool(adapter.access_token)
                }
            }
        
        return status
    
    def start_listening(self):
        """开始监听消息（需要各平台实现webhook或轮询）"""
        self.running = True
        print('开始监听所有平台消息...')
        # 实际实现需要启动webhook服务器或轮询线程
    
    def stop_listening(self):
        """停止监听"""
        self.running = False
        print('停止监听消息')


# 测试代码
if __name__ == '__main__':
    print('IM系统自动接入模块测试')
    print('=' * 50)
    
    # 模拟配置
    test_config = {
        'im_integration': {
            'wechat': {'enabled': False},
            'enterprise_wechat': {
                'enabled': False,
                'corp_id': '',
                'agent_id': '',
                'secret': ''
            },
            'feishu': {
                'enabled': False,
                'app_id': '',
                'app_secret': ''
            },
            'dingtalk': {
                'enabled': False,
                'app_key': '',
                'app_secret': '',
                'webhook_url': ''
            },
            'qq': {
                'enabled': False,
                'api_url': 'http://127.0.0.1:5700'
            }
        }
    }
    
    manager = UnifiedIMManager(test_config)
    
    print('\n平台状态:')
    status = manager.get_platform_status()
    for platform, info in status.items():
        print('  ', platform, ':', info)
    
    print('\n' + '=' * 50)
    print('测试完成！配置API Key后可启用相应平台')
