# -*- coding: utf-8 -*-
"""
openclaw API服务器（增强版）
新增功能：会话管理、模型切换、触发配置、IM集成
"""

import os
import sys
import json
import time
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

sys.path.insert(0, 'D:\\openclaw')

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel
import uvicorn

# 导入增强的模块
from modules.advanced_conversation import (
    AdvancedConversationSystem,
    SessionManager,
    ModelRouter,
    SmartTriggerManager
)
from modules.im_integration_enhanced import UnifiedIMManager

# 创建FastAPI应用
app = FastAPI(
    title='openclaw API - Enhanced',
    description='openclaw集成化AI助手系统API接口（增强版）',
    version='1.1.0'
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 全局变量
core_instance = None
conversation_system = None
im_manager = None
session_manager = None


class ChatRequest(BaseModel):
    """聊天请求模型（增强版）"""
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    channel: Optional[str] = 'default'
    model: Optional[str] = None
    scenario: Optional[str] = None
    is_group: Optional[bool] = False
    mentioned: Optional[bool] = False


class TriggerConfigRequest(BaseModel):
    """触发配置请求"""
    mode: str
    enabled: bool


class KeywordRequest(BaseModel):
    """关键词请求"""
    keyword: str


class ModelSwitchRequest(BaseModel):
    """模型切换请求"""
    model_name: str
    enabled: bool


class IMSendRequest(BaseModel):
    """IM发送请求"""
    platform: str
    recipient: str
    content: str
    is_group: Optional[bool] = False


@app.on_event('startup')
async def startup_event():
    """启动事件"""
    global conversation_system, im_manager, session_manager
    
    print('openclaw API服务器启动中...')
    
    # 加载配置
    config_path = 'D:\\openclaw\\config\\config.json'
    config = {}
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    
    # 初始化高级对话系统
    conversation_system = AdvancedConversationSystem(config)
    session_manager = conversation_system.session_manager
    
    # 初始化IM管理器
    im_manager = UnifiedIMManager(config)
    
    print('高级对话系统已初始化')
    print('IM管理器已初始化')


@app.get('/')
async def root():
    """根路径"""
    return {
        'name': 'openclaw',
        'version': '1.1.0',
        'status': 'running',
        'description': '集成化AI助手系统（增强版）',
        'features': [
            '智能对话',
            '多模型路由',
            '会话上下文管理',
            '群聊触发控制',
            '多IM平台集成'
        ]
    }


@app.get('/health')
async def health_check():
    """健康检查"""
    return {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'active_sessions': len(session_manager.sessions) if session_manager else 0
    }


@app.post('/api/chat')
async def chat(request: ChatRequest):
    """智能对话接口（增强版）"""
    start_time = time.time()
    
    try:
        if not conversation_system:
            raise HTTPException(status_code=500, detail='对话系统未初始化')
        
        # 构建消息对象
        message = {
            'content': request.message,
            'user_id': request.user_id or 'anonymous',
            'channel': request.channel,
            'mentioned': request.mentioned,
            'is_group': request.is_group
        }
        
        # 处理消息
        result = conversation_system.process_message(message, is_group=request.is_group)
        
        if not result.get('respond'):
            return {
                'success': True,
                'respond': False,
                'reason': result.get('reason', '不满足触发条件'),
                'timestamp': datetime.now().isoformat()
            }
        
        # 调用AI模型生成回复
        ai_module = core_instance.get_module('ai_models') if core_instance else None
        
        if ai_module and result.get('model'):
            # 获取会话上下文
            session = session_manager.get_session(result['session_id'])
            context_messages = session.get_context_messages() if session else []
            
            # 调用AI
            ai_response = ai_module.call_sync(
                prompt=request.message,
                model=result['model']
            )
            
            # 添加AI回复到会话
            if session:
                session_manager.add_message(
                    result['session_id'],
                    'assistant',
                    ai_response.get('content', str(ai_response)),
                    model=result['model']
                )
            
            response_content = ai_response
        else:
            response_content = {'text': 'AI模块不可用'}
        
        response_time = (time.time() - start_time) * 1000
        
        return {
            'success': True,
            'respond': True,
            'session_id': result['session_id'],
            'scenario': result['scenario'],
            'model': result['model'],
            'response': response_content,
            'response_time_ms': round(response_time, 2),
            'context_length': result.get('context_length', 0),
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/sessions')
async def get_sessions(
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0)
):
    """获取会话列表"""
    if not session_manager:
        raise HTTPException(status_code=500, detail='会话管理器未初始化')
    
    all_sessions = session_manager.get_session_list()
    
    # 分页
    paginated = all_sessions[offset:offset + limit]
    
    return {
        'success': True,
        'sessions': paginated,
        'total': len(all_sessions),
        'limit': limit,
        'offset': offset,
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/sessions/{session_id}')
async def get_session_detail(session_id: str):
    """获取会话详情"""
    if not session_manager:
        raise HTTPException(status_code=500, detail='会话管理器未初始化')
    
    detail = session_manager.get_session_detail(session_id)
    
    if not detail:
        raise HTTPException(status_code=404, detail='会话不存在')
    
    return {
        'success': True,
        'session': detail,
        'timestamp': datetime.now().isoformat()
    }


@app.delete('/api/sessions/{session_id}')
async def delete_session(session_id: str):
    """删除/过期会话"""
    if not session_manager:
        raise HTTPException(status_code=500, detail='会话管理器未初始化')
    
    session_manager.expire_session(session_id)
    
    return {
        'success': True,
        'message': '会话已过期',
        'session_id': session_id,
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/models')
async def get_available_models():
    """获取可用模型列表"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    model_stats = conversation_system.model_router.get_model_stats()
    
    models = []
    for model_name, stats in model_stats.items():
        models.append({
            'name': model_name,
            'calls': stats['calls'],
            'errors': stats['errors']
        })
    
    return {
        'success': True,
        'models': models,
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/models/switch')
async def switch_model(request: ModelSwitchRequest):
    """切换模型状态"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    if request.enabled:
        conversation_system.model_router.enable_model(request.model_name)
        action = '启用'
    else:
        conversation_system.model_router.disable_model(request.model_name)
        action = '禁用'
    
    return {
        'success': True,
        'action': action,
        'model': request.model_name,
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/trigger/config')
async def get_trigger_config():
    """获取触发配置"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    config = conversation_system.trigger_manager.get_trigger_config()
    
    return {
        'success': True,
        'config': config,
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/trigger/config')
async def update_trigger_config(request: TriggerConfigRequest):
    """更新触发配置"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    conversation_system.trigger_manager.set_trigger_mode(request.mode, request.enabled)
    
    return {
        'success': True,
        'mode': request.mode,
        'enabled': request.enabled,
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/trigger/keyword')
async def add_keyword(request: KeywordRequest):
    """添加关键词"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    conversation_system.trigger_manager.add_keyword(request.keyword)
    
    return {
        'success': True,
        'keyword': request.keyword,
        'action': 'added',
        'timestamp': datetime.now().isoformat()
    }


@app.delete('/api/trigger/keyword/{keyword}')
async def remove_keyword(keyword: str):
    """移除关键词"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    conversation_system.trigger_manager.remove_keyword(keyword)
    
    return {
        'success': True,
        'keyword': keyword,
        'action': 'removed',
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/stats')
async def get_statistics():
    """获取完整统计数据"""
    if not session_manager:
        raise HTTPException(status_code=500, detail='会话管理器未初始化')
    
    session_stats = session_manager.get_stats()
    
    monitoring_module = core_instance.get_module('monitoring') if core_instance else None
    perf_metrics = {}
    
    if monitoring_module:
        perf_metrics = monitoring_module.get_performance_metrics()
    
    return {
        'success': True,
        'session_stats': session_stats,
        'performance': perf_metrics,
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/im/send')
async def send_im_message(request: IMSendRequest):
    """发送IM消息"""
    if not im_manager:
        raise HTTPException(status_code=500, detail='IM管理器未初始化')
    
    success = im_manager.send_message(
        request.platform,
        request.recipient,
        request.content,
        request.is_group
    )
    
    return {
        'success': success,
        'platform': request.platform,
        'recipient': request.recipient,
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/im/status')
async def get_im_status():
    """获取IM平台状态"""
    if not im_manager:
        raise HTTPException(status_code=500, detail='IM管理器未初始化')
    
    status = im_manager.get_platform_status()
    
    return {
        'success': True,
        'platforms': status,
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/im/connect')
async def connect_im_platforms():
    """连接所有IM平台"""
    if not im_manager:
        raise HTTPException(status_code=500, detail='IM管理器未初始化')
    
    results = im_manager.connect_all()
    
    return {
        'success': True,
        'results': results,
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/conversation/status')
async def get_conversation_status():
    """获取对话系统状态"""
    if not conversation_system:
        raise HTTPException(status_code=500, detail='对话系统未初始化')
    
    status = conversation_system.get_system_status()
    
    return {
        'success': True,
        'status': status,
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/file/upload')
async def upload_file(file: UploadFile = File(...)):
    """文件上传接口（最大200MB）"""
    try:
        max_size = 200 * 1024 * 1024
        
        content = await file.read()
        
        if len(content) > max_size:
            raise HTTPException(status_code=400, detail='文件大小超过200MB限制')
        
        upload_dir = Path('D:\\openclaw\\temp\\uploads')
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / file.filename
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        return {
            'success': True,
            'file_path': str(file_path),
            'filename': file.filename,
            'size_mb': round(len(content) / (1024 * 1024), 2),
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/ui/dashboard')
async def dashboard_ui():
    """增强版可视化仪表板"""
    html_content = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>openclaw 可视化管理系统 - 增强版</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Microsoft YaHei', Arial, sans-serif; background: #f5f7fa; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; }
        .container { max-width: 1600px; margin: 0 auto; padding: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 20px; margin-top: 20px; }
        .card { background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .card h3 { color: #333; margin-bottom: 15px; border-bottom: 2px solid #667eea; padding-bottom: 10px; }
        .metric { display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; }
        .metric-value { font-weight: bold; color: #667eea; font-size: 18px; }
        .status-normal { color: #52c41a; }
        .status-warning { color: #faad14; }
        .btn { background: #667eea; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; margin: 5px; }
        .btn:hover { background: #5568d3; }
        .btn-danger { background: #f5222d; }
        .btn-success { background: #52c41a; }
        #chat-window { height: 400px; border: 1px solid #ddd; border-radius: 5px; padding: 15px; overflow-y: auto; background: #fafafa; margin-bottom: 10px; }
        #chat-input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; }
        .message { margin: 10px 0; padding: 10px; border-radius: 5px; }
        .message-user { background: #e3f2fd; margin-left: 20%; }
        .message-assistant { background: #f3e5f5; margin-right: 20%; }
        .tag { display: inline-block; padding: 3px 8px; border-radius: 3px; font-size: 12px; margin: 2px; }
        .tag-blue { background: #e6f7ff; color: #1890ff; }
        .tag-green { background: #f6ffed; color: #52c41a; }
        .tag-orange { background: #fff7e6; color: #fa8c16; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #eee; }
        th { background: #fafafa; }
    </style>
</head>
<body>
    <div class="header">
        <h1>openclaw 可视化管理系统</h1>
        <p>增强版 v1.1.0 - 智能对话 | 多模型路由 | IM集成</p>
    </div>
    
    <div class="container">
        <div class="grid">
            <div class="card">
                <h3>系统状态</h3>
                <div id="system-status">加载中...</div>
            </div>
            
            <div class="card">
                <h3>会话统计</h3>
                <div id="session-stats">加载中...</div>
            </div>
            
            <div class="card">
                <h3>触发配置</h3>
                <div id="trigger-config">加载中...</div>
            </div>
            
            <div class="card">
                <h3>IM平台状态</h3>
                <div id="im-status">加载中...</div>
            </div>
        </div>
        
        <div class="card" style="margin-top: 20px;">
            <h3>智能对话</h3>
            <div style="margin-bottom: 10px;">
                <label><input type="checkbox" id="is-group"> 群聊模式</label>
                <label><input type="checkbox" id="mentioned"> @提及</label>
                <select id="channel-select" style="margin-left: 10px; padding: 5px;">
                    <option value="default">默认频道</option>
                    <option value="wechat">微信</option>
                    <option value="qq">QQ</option>
                    <option value="feishu">飞书</option>
                </select>
            </div>
            <div id="chat-window"></div>
            <input type="text" id="chat-input" placeholder="输入消息..." onkeypress="if(event.keyCode==13) sendMessage()">
            <button class="btn" onclick="sendMessage()">发送</button>
            <button class="btn" onclick="uploadFile()">上传文件</button>
        </div>
        
        <div class="grid" style="margin-top: 20px;">
            <div class="card">
                <h3>模型管理</h3>
                <div id="model-list">加载中...</div>
            </div>
            
            <div class="card">
                <h3>快速操作</h3>
                <button class="btn" onclick="connectIM()">连接IM平台</button>
                <button class="btn" onclick="refreshData()">刷新数据</button>
                <button class="btn btn-danger" onclick="cleanupSessions()">清理过期会话</button>
            </div>
        </div>
    </div>
    
    <script>
        const API_BASE = 'http://localhost:8000/api';
        
        async function fetchSystemStatus() {
            try {
                const response = await fetch(API_BASE + '/conversation/status');
                const data = await response.json();
                
                if (data.success) {
                    const s = data.status;
                    document.getElementById('system-status').innerHTML = 
                        '<div class="metric"><span>活跃会话:</span><span class="metric-value">' + s.active_sessions + '</span></div>' +
                        '<div class="metric"><span>触发模式:</span><span>' + Object.keys(s.trigger_config.modes).filter(k => s.trigger_config.modes[k]).length + '个启用</span></div>' +
                        '<div class="metric"><span>前缀符号:</span><span>' + s.trigger_config.prefix + '</span></div>';
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function fetchSessionStats() {
            try {
                const response = await fetch(API_BASE + '/stats');
                const data = await response.json();
                
                if (data.success) {
                    const s = data.session_stats;
                    document.getElementById('session-stats').innerHTML = 
                        '<div class="metric"><span>总会话数:</span><span class="metric-value">' + s.session_total + '</span></div>' +
                        '<div class="metric"><span>总消息数:</span><span class="metric-value">' + s.message_total + '</span></div>' +
                        '<div class="metric"><span>新建会话:</span><span class="metric-value">' + s.session_created + '</span></div>' +
                        '<div class="metric"><span>过期会话:</span><span class="metric-value">' + s.session_expired + '</span></div>';
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function fetchTriggerConfig() {
            try {
                const response = await fetch(API_BASE + '/trigger/config');
                const data = await response.json();
                
                if (data.success) {
                    const c = data.config;
                    let html = '';
                    for (const [mode, enabled] of Object.entries(c.modes)) {
                        html += '<div class="metric"><span>' + mode + ':</span>' +
                            '<span class="' + (enabled ? 'status-normal' : 'status-warning') + '">' + 
                            (enabled ? '已启用' : '已禁用') + '</span></div>';
                    }
                    html += '<div class="metric"><span>关键词:</span><span>' + c.keywords.join(', ') + '</span></div>';
                    document.getElementById('trigger-config').innerHTML = html;
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function fetchIMStatus() {
            try {
                const response = await fetch(API_BASE + '/im/status');
                const data = await response.json();
                
                if (data.success) {
                    let html = '';
                    for (const [platform, info] of Object.entries(data.platforms)) {
                        html += '<div class="metric"><span>' + platform + ':</span>' +
                            '<span class="' + (info.connected ? 'status-normal' : 'status-warning') + '">' + 
                            (info.connected ? '已连接' : '未连接') + '</span></div>';
                    }
                    document.getElementById('im-status').innerHTML = html;
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function fetchModels() {
            try {
                const response = await fetch(API_BASE + '/models');
                const data = await response.json();
                
                if (data.success) {
                    let html = '<table><tr><th>模型名称</th><th>调用次数</th><th>错误数</th></tr>';
                    data.models.forEach(function(m) {
                        html += '<tr><td>' + m.name + '</td><td>' + m.calls + '</td><td>' + m.errors + '</td></tr>';
                    });
                    html += '</table>';
                    document.getElementById('model-list').innerHTML = html;
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function sendMessage() {
            const input = document.getElementById('chat-input');
            const message = input.value.trim();
            
            if (!message) return;
            
            const isGroup = document.getElementById('is-group').checked;
            const mentioned = document.getElementById('mentioned').checked;
            const channel = document.getElementById('channel-select').value;
            
            const chatWindow = document.getElementById('chat-window');
            chatWindow.innerHTML += '<div class="message message-user"><strong>您:</strong> ' + message + 
                '<br><span class="tag tag-blue">频道:' + channel + '</span>' +
                (isGroup ? '<span class="tag tag-orange">群聊</span>' : '') +
                (mentioned ? '<span class="tag tag-green">@提及</span>' : '') +
                '</div>';
            
            try {
                const response = await fetch(API_BASE + '/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        message: message,
                        is_group: isGroup,
                        mentioned: mentioned,
                        channel: channel
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    if (data.respond) {
                        chatWindow.innerHTML += '<div class="message message-assistant"><strong>AI (' + data.model + '):</strong> ' + 
                            JSON.stringify(data.response).substring(0, 300) + '...' +
                            '<br><span class="tag tag-blue">场景:' + data.scenario + '</span>' +
                            '<span class="tag tag-green">' + data.response_time_ms + 'ms</span></div>';
                    } else {
                        chatWindow.innerHTML += '<div class="message message-assistant" style="color: #faad14;"><strong>未响应:</strong> ' + data.reason + '</div>';
                    }
                } else {
                    chatWindow.innerHTML += '<div class="message message-assistant" style="color: red;"><strong>错误:</strong> ' + data.error + '</div>';
                }
                
                chatWindow.scrollTop = chatWindow.scrollHeight;
            } catch (e) {
                chatWindow.innerHTML += '<div class="message message-assistant" style="color: red;"><strong>错误:</strong> ' + e.message + '</div>';
            }
            
            input.value = '';
        }
        
        async function uploadFile() {
            const input = document.createElement('input');
            input.type = 'file';
            input.onchange = async function(e) {
                const file = e.target.files[0];
                if (file.size > 200 * 1024 * 1024) {
                    alert('文件大小不能超过200MB');
                    return;
                }
                
                const formData = new FormData();
                formData.append('file', file);
                
                try {
                    const response = await fetch(API_BASE + '/file/upload', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const data = await response.json();
                    if (data.success) {
                        alert('文件上传成功：' + data.filename + ' (' + data.size_mb + ' MB)');
                    } else {
                        alert('上传失败');
                    }
                } catch (e) {
                    alert('上传出错');
                }
            };
            input.click();
        }
        
        async function connectIM() {
            try {
                const response = await fetch(API_BASE + '/im/connect', {method: 'POST'});
                const data = await response.json();
                alert('IM连接结果：' + JSON.stringify(data.results));
                refreshData();
            } catch (e) {
                alert('连接失败：' + e.message);
            }
        }
        
        function refreshData() {
            fetchSystemStatus();
            fetchSessionStats();
            fetchTriggerConfig();
            fetchIMStatus();
            fetchModels();
        }
        
        // 初始加载
        refreshData();
        setInterval(refreshData, 30000);
    </script>
</body>
</html>
'''
    return HTMLResponse(content=html_content)


async def start_api_server(core):
    """启动API服务器"""
    global core_instance
    core_instance = core
    
    config = uvicorn.Config(
        app,
        host='0.0.0.0',
        port=8000,
        log_level='info'
    )
    
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8000)
