# -*- coding: utf-8 -*-
"""
高级会话管理与智能触发系统
功能：群聊触发模式、多模型路由、会话上下文管理、消息重要性评估
"""

import json
import time
import hashlib
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from collections import OrderedDict
from pathlib import Path


class TriggerMode:
    """触发模式枚举"""
    MENTION = 'mention'       # @提及触发
    PREFIX = 'prefix'         # 前缀触发
    FULL = 'full'             # 全量响应
    KEYWORD = 'keyword'       # 关键词触发
    AI_JUDGE = 'ai_judge'     # AI智能判断


class MessagePriority:
    """消息优先级"""
    HIGH = 3
    MEDIUM = 2
    LOW = 1


class SessionContext:
    """会话上下文类"""
    
    def __init__(self, session_id: str, user_id: str, channel: str = 'default'):
        self.session_id = session_id
        self.user_id = user_id
        self.channel = channel
        self.created_at = datetime.now()
        self.last_active = datetime.now()
        self.messages = []  # 有序消息列表
        self.metadata = {
            'model_used': None,
            'scenario': 'general',
            'token_count': 0,
            'compression_count': 0
        }
        self.is_expired = False
    
    def add_message(self, role: str, content: str, metadata: Dict = None):
        """添加消息到会话"""
        message = {
            'id': self._generate_message_id(),
            'role': role,  # 'user' or 'assistant'
            'content': content,
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata or {},
            'importance': self._calculate_message_importance(role, content)
        }
        
        self.messages.append(message)
        self.last_active = datetime.now()
        
        # 更新token计数（估算）
        self.metadata['token_count'] += len(content) // 4
    
    def _generate_message_id(self) -> str:
        """生成消息ID"""
        timestamp = str(time.time())
        return hashlib.md5(timestamp.encode()).hexdigest()[:12]
    
    def _calculate_message_importance(self, role: str, content: str) -> int:
        """计算消息重要性"""
        importance = MessagePriority.MEDIUM
        
        # 角色权重：用户消息通常更重要
        if role == 'user':
            importance += 1
        
        # 内容长度权重
        if len(content) > 200:
            importance += 1
        
        # 关键词检测
        important_keywords = ['重要', '紧急', '必须', '关键', 'error', 'bug', 'help', '救命']
        for keyword in important_keywords:
            if keyword.lower() in content.lower():
                importance += 1
                break
        
        # 问题检测
        if '?' in content or '？' in content:
            importance += 1
        
        # 代码块检测
        if '```' in content or 'def ' in content or 'function' in content:
            importance += 1
        
        return min(importance, MessagePriority.HIGH + 1)
    
    def compress(self, max_messages: int = 20, keep_high_priority: bool = True):
        """压缩会话上下文"""
        if len(self.messages) <= max_messages:
            return
        
        # 分离高优先级消息
        high_priority_msgs = [m for m in self.messages if m['importance'] >= MessagePriority.HIGH]
        other_msgs = [m for m in self.messages if m['importance'] < MessagePriority.HIGH]
        
        # 保留最近的消息
        if keep_high_priority:
            # 保留所有高优先级消息
            recent_other = other_msgs[-(max_messages - len(high_priority_msgs)):]
            self.messages = high_priority_msgs + recent_other
        else:
            self.messages = self.messages[-max_messages:]
        
        # 排序保持时间顺序
        self.messages.sort(key=lambda x: x['timestamp'])
        
        self.metadata['compression_count'] += 1
    
    def get_context_messages(self, max_tokens: int = 4096) -> List[Dict]:
        """获取用于API调用的上下文消息"""
        messages = []
        total_tokens = 0
        
        # 从后向前遍历，保留最近的消息
        for msg in reversed(self.messages):
            msg_tokens = len(msg['content']) // 4
            if total_tokens + msg_tokens > max_tokens:
                break
            
            messages.insert(0, {
                'role': msg['role'],
                'content': msg['content']
            })
            total_tokens += msg_tokens
        
        return messages
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'channel': self.channel,
            'created_at': self.created_at.isoformat(),
            'last_active': self.last_active.isoformat(),
            'message_count': len(self.messages),
            'metadata': self.metadata,
            'is_expired': self.is_expired
        }
    
    def save_to_file(self, base_path: str):
        """持久化存储到文件"""
        file_path = Path(base_path) / 'sessions' / (self.session_id + '.json')
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'channel': self.channel,
            'created_at': self.created_at.isoformat(),
            'last_active': self.last_active.isoformat(),
            'messages': self.messages,
            'metadata': self.metadata,
            'is_expired': self.is_expired
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    @staticmethod
    def load_from_file(file_path: str) -> 'SessionContext':
        """从文件加载会话"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        ctx = SessionContext(
            data['session_id'],
            data['user_id'],
            data.get('channel', 'default')
        )
        ctx.created_at = datetime.fromisoformat(data['created_at'])
        ctx.last_active = datetime.fromisoformat(data['last_active'])
        ctx.messages = data.get('messages', [])
        ctx.metadata = data.get('metadata', {})
        ctx.is_expired = data.get('is_expired', False)
        
        return ctx


class SmartTriggerManager:
    """智能触发管理器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.trigger_modes = {
            TriggerMode.MENTION: True,
            TriggerMode.PREFIX: True,
            TriggerMode.FULL: False,
            TriggerMode.KEYWORD: True,
            TriggerMode.AI_JUDGE: True
        }
        self.prefix = '/'  # 默认前缀
        self.keywords = ['openclaw', '助手', 'AI', 'help', '帮助', 'bot']
        self.mention_patterns = ['@openclaw', '@助手', '@bot']
        
        # AI判断配置
        self.ai_judge_config = {
            'min_length': 5,
            'max_length': 500,
            'question_marks': ['?', '?', '吗', '什么', '怎么', '如何', '为什么', '哪里', '何时'],
            'action_words': ['请', '能', '可以', '帮我', '需要']
        }
    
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
    
    def should_respond(self, message: Dict, is_group: bool = True) -> bool:
        """判断是否应该响应消息"""
        content = message.get('content', '')
        mentioned = message.get('mentioned', False)
        sender = message.get('sender', '')
        
        # 私聊场景 - 默认响应
        if not is_group:
            return True
        
        # 1. @提及模式
        if self.trigger_modes[TriggerMode.MENTION] and mentioned:
            return True
        
        # 2. 前缀触发模式
        if self.trigger_modes[TriggerMode.PREFIX]:
            if content.startswith(self.prefix):
                return True
        
        # 3. 关键词触发模式
        if self.trigger_modes[TriggerMode.KEYWORD]:
            content_lower = content.lower()
            for keyword in self.keywords:
                if keyword.lower() in content_lower:
                    return True
        
        # 4. AI智能判断模式
        if self.trigger_modes[TriggerMode.AI_JUDGE]:
            return self._ai_judge_message(content)
        
        # 5. 全量响应模式（谨慎使用）
        if self.trigger_modes[TriggerMode.FULL]:
            return True
        
        return False
    
    def _ai_judge_message(self, content: str) -> bool:
        """AI智能判断是否响应"""
        # 长度检查
        if len(content) < self.ai_judge_config['min_length']:
            return False
        if len(content) > self.ai_judge_config['max_length']:
            return False
        
        # 问题检测
        for mark in self.ai_judge_config['question_marks']:
            if mark in content:
                return True
        
        # 动作词检测
        for word in self.ai_judge_config['action_words']:
            if word in content:
                return True
        
        # 排除纯表情或无意义内容
        if content.strip() in ['', '...', '。。。', '??', '？？']:
            return False
        
        return True
    
    def get_trigger_config(self) -> Dict:
        """获取触发配置"""
        return {
            'modes': self.trigger_modes.copy(),
            'prefix': self.prefix,
            'keywords': self.keywords.copy(),
            'ai_judge_config': self.ai_judge_config.copy()
        }


class ModelRouter:
    """多模型自动路由"""
    
    def __init__(self):
        # 场景到模型的映射
        self.scenario_models = {
            'fast_response': ['gpt-4o-mini', 'qwen-turbo', 'bailing-fast', 'doubao-lite'],
            'complex_reasoning': ['o1-mini', 'claude-3-opus', 'qwen-max', 'gpt-4'],
            'code_generation': ['claude-3.5-sonnet', 'codegeex', 'marscode', 'copilot'],
            'multimodal': ['gpt-4o', 'qwen-vl', 'nvidia-vlm', 'gemini-pro-vision'],
            'chat': ['gpt-4o-mini', 'qwen-plus', 'claude-3-haiku'],
            'translation': ['qwen-turbo', 'gpt-4o-mini', 'deepseek'],
            'summary': ['qwen-max', 'claude-3-sonnet', 'gpt-4']
        }
        
        # 可用模型状态
        self.available_models = {}
        self.model_stats = {}  # 模型使用统计
    
    def register_model(self, model_name: str, capabilities: List[str], enabled: bool = True):
        """注册模型"""
        self.available_models[model_name] = {
            'enabled': enabled,
            'capabilities': capabilities,
            'avg_response_time': 0,
            'total_calls': 0
        }
        self.model_stats[model_name] = {'calls': 0, 'errors': 0}
    
    def route(self, scenario: str, prefer_model: str = None) -> str:
        """根据场景路由到最佳模型"""
        
        # 如果指定了首选模型且可用，直接使用
        if prefer_model and prefer_model in self.available_models:
            if self.available_models[prefer_model]['enabled']:
                self._record_call(prefer_model)
                return prefer_model
        
        # 获取场景对应的模型列表
        candidate_models = self.scenario_models.get(scenario, self.scenario_models['chat'])
        
        # 选择第一个可用的模型
        for model in candidate_models:
            if model in self.available_models and self.available_models[model]['enabled']:
                self._record_call(model)
                return model
        
        # 默认返回
        return 'qwen-turbo'
    
    def _record_call(self, model_name: str):
        """记录模型调用"""
        if model_name in self.model_stats:
            self.model_stats[model_name]['calls'] += 1
    
    def detect_scenario(self, message: str) -> str:
        """自动检测消息场景"""
        message_lower = message.lower()
        
        # 代码生成场景
        code_keywords = ['code', '代码', '编程', '写一个', 'function', 'def ', 'class ', 'import ', '```']
        if any(kw in message_lower for kw in code_keywords):
            return 'code_generation'
        
        # 多模态场景
        if '图片' in message or 'image' in message_lower or '图' in message:
            return 'multimodal'
        
        # 复杂推理场景
        reasoning_keywords = ['分析', '推理', '为什么', '原因', '逻辑', '证明', 'complex', 'reason']
        if any(kw in message_lower for kw in reasoning_keywords) and len(message) > 50:
            return 'complex_reasoning'
        
        # 翻译场景
        if '翻译' in message or 'translate' in message_lower:
            return 'translation'
        
        # 总结场景
        if '总结' in message or 'summarize' in message_lower or '摘要' in message:
            return 'summary'
        
        # 快速响应场景（短消息）
        if len(message) < 30:
            return 'fast_response'
        
        # 默认聊天场景
        return 'chat'
    
    def get_model_stats(self) -> Dict:
        """获取模型统计"""
        return self.model_stats.copy()
    
    def enable_model(self, model_name: str):
        """启用模型"""
        if model_name in self.available_models:
            self.available_models[model_name]['enabled'] = True
    
    def disable_model(self, model_name: str):
        """禁用模型"""
        if model_name in self.available_models:
            self.available_models[model_name]['enabled'] = False


class SessionManager:
    """会话管理器"""
    
    def __init__(self, base_path: str = 'D:\\openclaw\\data'):
        self.base_path = Path(base_path)
        self.sessions: OrderedDict[str, SessionContext] = OrderedDict()
        self.stats = {
            'session_total': 0,
            'session_created': 0,
            'session_expired': 0,
            'message_total': 0,
            'message_by_channel': {},
            'message_by_model': {}
        }
        
        # 加载已有会话
        self._load_sessions()
    
    def _load_sessions(self):
        """加载持久化的会话"""
        sessions_dir = self.base_path / 'sessions'
        if not sessions_dir.exists():
            sessions_dir.mkdir(parents=True, exist_ok=True)
            return
        
        for file_path in sessions_dir.glob('*.json'):
            try:
                ctx = SessionContext.load_from_file(str(file_path))
                if not ctx.is_expired:
                    self.sessions[ctx.session_id] = ctx
                    self.stats['session_total'] += 1
            except Exception as e:
                print('加载会话失败:', str(e))
    
    def create_session(self, user_id: str, channel: str = 'default') -> SessionContext:
        """创建新会话"""
        session_id = hashlib.md5((user_id + str(time.time())).encode()).hexdigest()
        
        ctx = SessionContext(session_id, user_id, channel)
        self.sessions[session_id] = ctx
        
        # 更新统计
        self.stats['session_total'] += 1
        self.stats['session_created'] += 1
        
        if channel not in self.stats['message_by_channel']:
            self.stats['message_by_channel'][channel] = 0
        
        return ctx
    
    def get_session(self, session_id: str) -> Optional[SessionContext]:
        """获取会话"""
        return self.sessions.get(session_id)
    
    def get_or_create_session(self, user_id: str, channel: str = 'default') -> SessionContext:
        """获取或创建会话"""
        # 查找用户的最新会话
        for ctx in reversed(list(self.sessions.values())):
            if ctx.user_id == user_id and ctx.channel == channel and not ctx.is_expired:
                return ctx
        
        # 创建新会话
        return self.create_session(user_id, channel)
    
    def add_message(self, session_id: str, role: str, content: str, model: str = None):
        """添加消息到会话"""
        ctx = self.sessions.get(session_id)
        if not ctx:
            return
        
        ctx.add_message(role, content)
        
        # 更新统计
        self.stats['message_total'] += 1
        if ctx.channel in self.stats['message_by_channel']:
            self.stats['message_by_channel'][ctx.channel] += 1
        
        if model:
            if model not in self.stats['message_by_model']:
                self.stats['message_by_model'][model] = 0
            self.stats['message_by_model'][model] += 1
        
        # 自动压缩
        if len(ctx.messages) > 30:
            ctx.compress(max_messages=20)
        
        # 持久化
        ctx.save_to_file(self.base_path)
    
    def expire_session(self, session_id: str):
        """使会话过期"""
        ctx = self.sessions.get(session_id)
        if ctx:
            ctx.is_expired = True
            ctx.save_to_file(self.base_path)
            self.stats['session_expired'] += 1
    
    def cleanup_expired_sessions(self, max_age_hours: int = 24):
        """清理过期会话"""
        now = datetime.now()
        expired_ids = []
        
        for session_id, ctx in self.sessions.items():
            age = now - ctx.last_active
            if age > timedelta(hours=max_age_hours):
                ctx.is_expired = True
                ctx.save_to_file(self.base_path)
                expired_ids.append(session_id)
                self.stats['session_expired'] += 1
        
        # 从内存中移除
        for session_id in expired_ids:
            del self.sessions[session_id]
            self.stats['session_total'] -= 1
        
        return len(expired_ids)
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return self.stats.copy()
    
    def get_session_list(self) -> List[Dict]:
        """获取会话列表"""
        return [ctx.to_dict() for ctx in self.sessions.values()]
    
    def get_session_detail(self, session_id: str) -> Optional[Dict]:
        """获取会话详情"""
        ctx = self.sessions.get(session_id)
        if ctx:
            return ctx.to_dict()
        return None


class AdvancedConversationSystem:
    """高级对话系统（整合所有功能）"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.trigger_manager = SmartTriggerManager(config)
        self.model_router = ModelRouter()
        self.session_manager = SessionManager()
        
        # 初始化默认模型
        self._init_default_models()
    
    def _init_default_models(self):
        """初始化默认模型"""
        default_models = [
            ('gpt-4o-mini', ['chat', 'fast_response', 'multimodal']),
            ('gpt-4o', ['multimodal', 'complex_reasoning']),
            ('o1-mini', ['complex_reasoning']),
            ('claude-3.5-sonnet', ['code_generation', 'complex_reasoning']),
            ('claude-3-opus', ['complex_reasoning']),
            ('qwen-turbo', ['fast_response', 'chat', 'translation']),
            ('qwen-max', ['complex_reasoning', 'summary']),
            ('qwen-vl', ['multimodal']),
            ('bailing-fast', ['fast_response']),
            ('doubao-lite', ['fast_response', 'chat']),
            ('codegeex', ['code_generation']),
            ('marscode', ['code_generation']),
            ('gemini-pro-vision', ['multimodal'])
        ]
        
        for model_name, capabilities in default_models:
            self.model_router.register_model(model_name, capabilities)
    
    def process_message(self, message: Dict, is_group: bool = True) -> Dict:
        """处理消息（完整流程）"""
        start_time = time.time()
        
        # 1. 触发判断
        if not self.trigger_manager.should_respond(message, is_group):
            return {
                'respond': False,
                'reason': '不满足触发条件'
            }
        
        # 2. 获取或创建会话
        user_id = message.get('user_id', 'unknown')
        channel = message.get('channel', 'default')
        session = self.session_manager.get_or_create_session(user_id, channel)
        
        # 3. 检测场景并路由模型
        content = message.get('content', '')
        scenario = self.model_router.detect_scenario(content)
        selected_model = self.model_router.route(scenario)
        
        # 4. 添加用户消息到会话
        self.session_manager.add_message(session.session_id, 'user', content)
        
        # 5. 调用AI模型（这里需要集成实际的AI模块）
        # response = await ai_module.call(selected_model, context_messages)
        
        response_time = (time.time() - start_time) * 1000
        
        return {
            'respond': True,
            'session_id': session.session_id,
            'scenario': scenario,
            'model': selected_model,
            'response_time_ms': round(response_time, 2),
            'context_length': len(session.messages)
        }
    
    def get_system_status(self) -> Dict:
        """获取系统状态"""
        return {
            'trigger_config': self.trigger_manager.get_trigger_config(),
            'session_stats': self.session_manager.get_stats(),
            'model_stats': self.model_router.get_model_stats(),
            'active_sessions': len(self.session_manager.sessions)
        }


# 测试代码
if __name__ == '__main__':
    print('高级会话管理系统测试')
    print('=' * 50)
    
    system = AdvancedConversationSystem()
    
    # 测试触发判断
    test_messages = [
        {'content': '你好', 'mentioned': False},
        {'content': '@openclaw 你好', 'mentioned': True},
        {'content': '/help', 'mentioned': False},
        {'content': 'openclaw帮我写个代码', 'mentioned': False},
        {'content': '今天天气不错', 'mentioned': False}
    ]
    
    print('\n触发判断测试:')
    for msg in test_messages:
        result = system.trigger_manager.should_respond(msg, is_group=True)
        print('  消息:', msg['content'][:20], '-> 响应:', result)
    
    # 测试场景检测
    print('\n场景检测测试:')
    test_contents = [
        '帮我写一个Python函数',
        '分析这个数据的趋势',
        '翻译这句话到英文',
        '总结一下这篇文章',
        '你好啊'
    ]
    
    for content in test_contents:
        scenario = system.model_router.detect_scenario(content)
        model = system.model_router.route(scenario)
        print('  内容:', content[:15], '-> 场景:', scenario, '-> 模型:', model)
    
    print('\n系统状态:')
    status = system.get_system_status()
    print('  活跃会话:', status['active_sessions'])
    print('  触发模式:', status['trigger_config']['modes'])
    
    print('\n' + '=' * 50)
    print('测试完成！')
