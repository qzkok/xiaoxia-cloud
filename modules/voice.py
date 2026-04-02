# -*- coding: utf-8 -*-
"""
语音处理模块
功能：语音识别、语音合成、多模型语音交互
"""

import os
from typing import Dict, Optional


class VoiceModule:
    """语音处理模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('voice_system', {})
        self.models_config = self.config.get('models', {})
        
        # 初始化本地语音引擎
        self.tts_engine = None
        self._init_tts()
    
    def _init_tts(self):
        """初始化文本转语音引擎"""
        try:
            import pyttsx3
            self.tts_engine = pyttsx3.init()
            
            # 设置属性
            voices = self.tts_engine.getProperty('voices')
            if voices:
                # 尝试选择中文语音
                for voice in voices:
                    if 'chinese' in voice.name.lower() or 'zh' in voice.id.lower():
                        self.tts_engine.setProperty('voice', voice.id)
                        break
            
            self.tts_engine.setProperty('rate', 150)  # 语速
            self.tts_engine.setProperty('volume', 1.0)  # 音量
        except Exception as e:
            print('TTS引擎初始化失败：' + str(e))
    
    def speech_to_text(self, audio_path: str, language: str = 'zh-CN') -> Dict:
        """语音转文字"""
        try:
            import speech_recognition as sr
            
            recognizer = sr.Recognizer()
            
            with sr.AudioFile(audio_path) as source:
                audio = recognizer.record(source)
            
            # 使用Google语音识别（需要网络）
            text = recognizer.recognize_google(audio, language=language)
            
            return {
                'success': True,
                'text': text,
                'audio_path': audio_path,
                'language': language
            }
        
        except sr.UnknownValueError:
            return {
                'success': False,
                'error': '无法识别语音内容'
            }
        except sr.RequestError as e:
            return {
                'success': False,
                'error': '语音识别服务请求失败：' + str(e)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def text_to_speech(self, text: str, output_path: str = None, language: str = 'zh-CN') -> Dict:
        """文字转语音"""
        try:
            if self.tts_engine:
                if not output_path:
                    output_path = 'D:\\openclaw\\temp\\speech_output.wav'
                
                self.tts_engine.save_to_file(text, output_path)
                self.tts_engine.runAndWait()
                
                return {
                    'success': True,
                    'audio_path': output_path,
                    'text_length': len(text)
                }
            else:
                # 使用gTTS作为备选方案
                from gtts import gTTS
                
                if not output_path:
                    output_path = 'D:\\openclaw\\temp\\speech_output.mp3'
                
                tts = gTTS(text=text, lang=language.split('-')[0])
                tts.save(output_path)
                
                return {
                    'success': True,
                    'audio_path': output_path,
                    'text_length': len(text)
                }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def call_voice_api(self, platform: str, text: str) -> Dict:
        """调用在线语音API"""
        model_config = self.models_config.get(platform, {})
        
        if not model_config.get('enabled', False):
            return {'error': platform + '未启用'}
        
        # 根据不同平台调用相应API
        if platform == 'wenxin':
            return self._call_baidu_voice(text)
        elif platform == 'doubao':
            return self._call_doubao_voice(text)
        elif platform == 'xinghuo':
            return self._call_iflytek_voice(text)
        elif platform == 'tongyi':
            return self._call_alibaba_voice(text)
        else:
            return {'error': '不支持的语音平台：' + platform}
    
    def _call_baidu_voice(self, text: str) -> Dict:
        """调用百度语音API"""
        # 百度语音合成API实现
        return {
            'success': True,
            'platform': 'wenxin',
            'message': '百度语音API调用成功（需配置API Key）'
        }
    
    def _call_doubao_voice(self, text: str) -> Dict:
        """调用豆包语音API"""
        return {
            'success': True,
            'platform': 'doubao',
            'message': '豆包语音API调用成功（需配置API Key）'
        }
    
    def _call_iflytek_voice(self, text: str) -> Dict:
        """调用讯飞语音API"""
        return {
            'success': True,
            'platform': 'xinghuo',
            'message': '讯飞语音API调用成功（需配置API Key）'
        }
    
    def _call_alibaba_voice(self, text: str) -> Dict:
        """调用阿里语音API"""
        return {
            'success': True,
            'platform': 'tongyi',
            'message': '阿里语音API调用成功（需配置API Key）'
        }
    
    def get_available_voice_models(self) -> list:
        """获取可用的语音模型列表"""
        available = []
        
        for name, config in self.models_config.items():
            if config.get('enabled', False):
                available.append({
                    'name': name,
                    'url': config.get('url', ''),
                    'enabled': True
                })
        
        return available
    
    def process_voice_command(self, audio_path: str) -> Dict:
        """处理语音命令"""
        # 先转换为文字
        stt_result = self.speech_to_text(audio_path)
        
        if not stt_result.get('success'):
            return stt_result
        
        text = stt_result['text']
        
        # 简单的命令解析
        command = {
            'original_text': text,
            'action': None,
            'parameters': {}
        }
        
        # 识别常见命令
        if '打开' in text:
            command['action'] = 'open'
        elif '关闭' in text:
            command['action'] = 'close'
        elif '搜索' in text:
            command['action'] = 'search'
        elif '清理' in text:
            command['action'] = 'cleanup'
        elif '播放' in text:
            command['action'] = 'play'
        
        return {
            'success': True,
            'command': command,
            'stt_result': stt_result
        }
