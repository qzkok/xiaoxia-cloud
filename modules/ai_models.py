# -*- coding: utf-8 -*-
"""
AI大模型集成模块
支持：Tavily, Claude, 千问，百灵，火山，英伟达，Google AI等
"""

import json
import aiohttp
from typing import Dict, List, Optional, Any


class AIModelsModule:
    """AI模型集成模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('ai_models', {})
        self.session = None
        self.headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'openclaw/1.0.0'
        }
        self.model_routes = {}
        self._setup_model_routing()
    
    def _setup_model_routing(self):
        """设置模型路由机制"""
        self.model_routes = {
            'fast_response': ['gpt-4o-mini', 'qwen-turbo', 'bailing-fast'],
            'complex_reasoning': ['o1-mini', 'claude-3-opus', 'qwen-max'],
            'code_generation': ['claude-3.5-sonnet', 'codegeex', 'marscode'],
            'multimodal': ['gpt-4o', 'qwen-vl', 'nvidia-vlm']
        }
    
    def get_model_for_scenario(self, scenario: str) -> str:
        """根据场景选择合适的模型"""
        if scenario in self.model_routes:
            models = self.model_routes[scenario]
            for model in models:
                if self.is_model_available(model):
                    return model
        return 'qwen-turbo'  # 默认模型
    
    def is_model_available(self, model_name: str) -> bool:
        """检查模型是否可用"""
        for key, value in self.config.items():
            if value.get('enabled', False):
                if key.lower() in model_name.lower():
                    return True
        return False
    
    async def call_tavily(self, query: str, **kwargs) -> Dict:
        """调用Tavily API"""
        if not self.config.get('tavily', {}).get('enabled', False):
            return {'error': 'Tavily未启用'}
        
        api_key = self.config['tavily'].get('api_key', '')
        if not api_key:
            return {'error': 'Tavily API Key未配置'}
        
        url = 'https://api.tavily.com/search'
        headers = self.headers.copy()
        headers['Authorization'] = 'Bearer ' + api_key
        
        payload = {
            'query': query,
            'search_depth': 'basic',
            'include_answer': True,
            'include_raw_content': False,
            'max_results': kwargs.get('max_results', 5)
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': 'Tavily API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def call_claude(self, prompt: str, model: str = 'claude-3-sonnet-20240229', **kwargs) -> Dict:
        """调用Claude API"""
        if not self.config.get('claude', {}).get('enabled', False):
            return {'error': 'Claude未启用'}
        
        api_key = self.config['claude'].get('api_key', '')
        if not api_key:
            return {'error': 'Claude API Key未配置'}
        
        url = 'https://api.anthropic.com/v1/messages'
        headers = self.headers.copy()
        headers['x-api-key'] = api_key
        headers['anthropic-version'] = '2023-06-01'
        
        payload = {
            'model': model,
            'max_tokens': kwargs.get('max_tokens', 1024),
            'messages': [
                {'role': 'user', 'content': prompt}
            ]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': 'Claude API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def call_qwen(self, prompt: str, model: str = 'qwen-turbo', **kwargs) -> Dict:
        """调用通义千问API"""
        if not self.config.get('qwen', {}).get('enabled', False):
            return {'error': '千问未启用'}
        
        api_key = self.config['qwen'].get('api_key', '')
        if not api_key:
            return {'error': '千问API Key未配置'}
        
        url = 'https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation'
        headers = self.headers.copy()
        headers['Authorization'] = 'Bearer ' + api_key
        
        payload = {
            'model': model,
            'input': {
                'messages': [
                    {'role': 'user', 'content': prompt}
                ]
            },
            'parameters': {
                'max_tokens': kwargs.get('max_tokens', 1024),
                'temperature': kwargs.get('temperature', 0.7)
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': '千问API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def call_bailing(self, prompt: str, **kwargs) -> Dict:
        """调用百灵API"""
        if not self.config.get('bailing', {}).get('enabled', False):
            return {'error': '百灵未启用'}
        
        api_key = self.config['bailing'].get('api_key', '')
        if not api_key:
            return {'error': '百灵API Key未配置'}
        
        # 百灵API调用逻辑（需要根据实际API文档调整）
        url = 'https://api.bailing.ai/v1/chat/completions'
        headers = self.headers.copy()
        headers['Authorization'] = 'Bearer ' + api_key
        
        payload = {
            'model': 'bailing-pro',
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': kwargs.get('max_tokens', 1024)
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': '百灵API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def call_volcengine(self, prompt: str, **kwargs) -> Dict:
        """调用火山引擎API"""
        if not self.config.get('volcengine', {}).get('enabled', False):
            return {'error': '火山引擎未启用'}
        
        api_key = self.config['volcengine'].get('api_key', '')
        if not api_key:
            return {'error': '火山引擎API Key未配置'}
        
        url = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'
        headers = self.headers.copy()
        headers['Authorization'] = 'Bearer ' + api_key
        
        payload = {
            'model': 'doubao-pro-4k',
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': kwargs.get('max_tokens', 1024)
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': '火山引擎API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def call_nvidia(self, prompt: str, **kwargs) -> Dict:
        """调用英伟达API"""
        if not self.config.get('nvidia', {}).get('enabled', False):
            return {'error': '英伟达未启用'}
        
        api_key = self.config['nvidia'].get('api_key', '')
        if not api_key:
            return {'error': '英伟达API Key未配置'}
        
        url = 'https://api.nvcf.nvidia.com/v2/nvcf/pexec/functions/chat-completions'
        headers = self.headers.copy()
        headers['Authorization'] = 'Bearer ' + api_key
        
        payload = {
            'model': 'meta/llama3-70b-instruct',
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': kwargs.get('max_tokens', 1024)
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': '英伟达API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def call_google_ai(self, prompt: str, **kwargs) -> Dict:
        """调用Google AI API"""
        if not self.config.get('google_ai', {}).get('enabled', False):
            return {'error': 'Google AI未启用'}
        
        api_key = self.config['google_ai'].get('api_key', '')
        if not api_key:
            return {'error': 'Google AI API Key未配置'}
        
        url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent'
        params = {'key': api_key}
        
        payload = {
            'contents': [{
                'parts': [{'text': prompt}]
            }]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, params=params, json=payload) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {'error': 'Google AI API调用失败', 'status': response.status}
        except Exception as e:
            return {'error': str(e)}
    
    async def smart_call(self, prompt: str, scenario: str = 'general', **kwargs) -> Dict:
        """智能调用：根据场景自动选择模型"""
        model = self.get_model_for_scenario(scenario)
        
        # 根据模型名称路由到对应的API
        if 'claude' in model.lower():
            return await self.call_claude(prompt, **kwargs)
        elif 'qwen' in model.lower() or '千问' in model:
            return await self.call_qwen(prompt, **kwargs)
        elif 'bailing' in model.lower():
            return await self.call_bailing(prompt, **kwargs)
        elif 'volc' in model.lower() or 'doubao' in model.lower():
            return await self.call_volcengine(prompt, **kwargs)
        elif 'nvidia' in model.lower():
            return await self.call_nvidia(prompt, **kwargs)
        elif 'google' in model.lower() or 'gemini' in model.lower():
            return await self.call_google_ai(prompt, **kwargs)
        else:
            # 默认使用千问
            return await self.call_qwen(prompt, **kwargs)
    
    def call_sync(self, prompt: str, model: str = None, scenario: str = 'general', **kwargs) -> Dict:
        """同步调用方法"""
        import asyncio
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            if model:
                # 指定模型调用
                call_func = getattr(self, 'call_' + model.lower().replace('-', '_'), None)
                if call_func:
                    return loop.run_until_complete(call_func(prompt, **kwargs))
            else:
                # 智能路由
                return loop.run_until_complete(self.smart_call(prompt, scenario, **kwargs))
            
            return {'error': '未知的模型：' + str(model)}
        finally:
            loop.close()
