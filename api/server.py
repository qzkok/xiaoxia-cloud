# -*- coding: utf-8 -*-
"""
openclaw API服务器
基于FastAPI构建，提供RESTful接口
"""

import os
import sys
import json
import time
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

# 添加项目路径
sys.path.insert(0, 'D:\\openclaw')

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel
import uvicorn


# 创建FastAPI应用
app = FastAPI(
    title='openclaw API',
    description='openclaw集成化AI助手系统API接口',
    version='1.0.0'
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 全局变量存储核心实例
core_instance = None


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str
    session_id: Optional[str] = None
    model: Optional[str] = None
    scenario: Optional[str] = 'general'


class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str
    engine: Optional[str] = 'all'
    num_results: Optional[int] = 10


class CodeRequest(BaseModel):
    """代码生成请求模型"""
    prompt: str
    language: Optional[str] = 'python'
    platform: Optional[str] = 'codegeex'


class CleanupRequest(BaseModel):
    """清理请求模型"""
    dry_run: Optional[bool] = True


@app.on_event('startup')
async def startup_event():
    """启动事件"""
    global core_instance
    print('openclaw API服务器启动中...')


@app.get('/')
async def root():
    """根路径"""
    return {
        'name': 'openclaw',
        'version': '1.0.0',
        'status': 'running',
        'description': '集成化AI助手系统'
    }


@app.get('/health')
async def health_check():
    """健康检查"""
    return {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    }


@app.post('/api/chat')
async def chat(request: ChatRequest):
    """聊天接口"""
    start_time = time.time()
    
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        # 调用AI模型
        ai_module = core_instance.get_module('ai_models')
        if not ai_module:
            raise HTTPException(status_code=500, detail='AI模块不可用')
        
        result = ai_module.call_sync(
            prompt=request.message,
            model=request.model,
            scenario=request.scenario
        )
        
        response_time = (time.time() - start_time) * 1000
        
        # 记录监控数据
        monitoring_module = core_instance.get_module('monitoring')
        if monitoring_module:
            monitoring_module.record_session_event('message', channel='api', model=request.model or 'default')
            monitoring_module.record_response_time(response_time)
        
        return {
            'success': True,
            'response': result,
            'response_time_ms': round(response_time, 2),
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.post('/api/search')
async def search(request: SearchRequest):
    """搜索接口"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        search_module = core_instance.get_module('search_engine')
        if not search_module:
            raise HTTPException(status_code=500, detail='搜索模块不可用')
        
        results = search_module.search_sync(
            query=request.query,
            engine=request.engine,
            num_results=request.num_results
        )
        
        return {
            'success': True,
            'results': results,
            'query': request.query,
            'engine': request.engine,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.post('/api/code/generate')
async def generate_code(request: CodeRequest):
    """代码生成接口"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        coding_module = core_instance.get_module('coding_platforms')
        if not coding_module:
            raise HTTPException(status_code=500, detail='代码平台模块不可用')
        
        result = coding_module.access_sync(
            platform=request.platform,
            prompt=request.prompt,
            language=request.language
        )
        
        return {
            'success': True,
            'result': result,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/monitoring/system')
async def get_system_monitoring():
    """获取系统监控数据"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        monitoring_module = core_instance.get_module('monitoring')
        if not monitoring_module:
            raise HTTPException(status_code=500, detail='监控模块不可用')
        
        metrics = monitoring_module.get_all_metrics()
        
        return {
            'success': True,
            'data': metrics,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/monitoring/alerts')
async def get_alerts():
    """获取告警信息"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        monitoring_module = core_instance.get_module('monitoring')
        if not monitoring_module:
            raise HTTPException(status_code=500, detail='监控模块不可用')
        
        alerts = monitoring_module.check_alerts()
        
        return {
            'success': True,
            'alerts': alerts,
            'count': len(alerts),
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.post('/api/cleanup/run')
async def run_cleanup(request: CleanupRequest):
    """执行系统清理"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        cleanup_module = core_instance.get_module('cleanup')
        if not cleanup_module:
            raise HTTPException(status_code=500, detail='清理模块不可用')
        
        result = cleanup_module.run_full_cleanup(dry_run=request.dry_run)
        
        return {
            'success': True,
            'result': result,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.post('/api/file/upload')
async def upload_file(file: UploadFile = File(...)):
    """文件上传接口（最大200MB）"""
    try:
        max_size = 200 * 1024 * 1024  # 200MB
        
        # 读取文件内容
        content = await file.read()
        
        if len(content) > max_size:
            raise HTTPException(status_code=400, detail='文件大小超过200MB限制')
        
        # 保存到临时目录
        upload_dir = Path('D:\\openclaw\\temp\\uploads')
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / file.filename
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        return {
            'success': True,
            'file_path': str(file_path),
            'filename': file.filename,
            'size_bytes': len(content),
            'size_mb': round(len(content) / (1024 * 1024), 2),
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/sessions')
async def get_sessions():
    """获取会话列表"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        sessions = core_instance.sessions
        
        return {
            'success': True,
            'sessions': list(sessions.keys()),
            'count': len(sessions),
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/models')
async def get_available_models():
    """获取可用模型列表"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        ai_module = core_instance.get_module('ai_models')
        if not ai_module:
            raise HTTPException(status_code=500, detail='AI模块不可用')
        
        models = []
        for model_name, config in core_instance.config.get('ai_models', {}).items():
            if config.get('enabled', False):
                models.append({
                    'name': model_name,
                    'enabled': True
                })
        
        return {
            'success': True,
            'models': models,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/platforms')
async def get_coding_platforms():
    """获取代码写作平台列表"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        coding_module = core_instance.get_module('coding_platforms')
        if not coding_module:
            raise HTTPException(status_code=500, detail='代码平台模块不可用')
        
        platforms = coding_module.get_all_platforms()
        
        return {
            'success': True,
            'platforms': platforms,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/api/stats')
async def get_statistics():
    """获取统计数据"""
    try:
        if not core_instance:
            raise HTTPException(status_code=500, detail='核心模块未初始化')
        
        monitoring_module = core_instance.get_module('monitoring')
        if not monitoring_module:
            raise HTTPException(status_code=500, detail='监控模块不可用')
        
        stats = monitoring_module.get_session_stats()
        perf = monitoring_module.get_performance_metrics()
        
        return {
            'success': True,
            'session_stats': stats,
            'performance': perf,
            'timestamp': datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@app.get('/ui/dashboard')
async def dashboard_ui():
    """可视化仪表板页面"""
    html_content = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>openclaw可视化管理系统</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Microsoft YaHei', Arial, sans-serif; background: #f5f7fa; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-top: 20px; }
        .card { background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .card h3 { color: #333; margin-bottom: 15px; border-bottom: 2px solid #667eea; padding-bottom: 10px; }
        .metric { display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; }
        .metric-value { font-weight: bold; color: #667eea; font-size: 18px; }
        .status-normal { color: #52c41a; }
        .status-warning { color: #faad14; }
        .status-error { color: #f5222d; }
        .btn { background: #667eea; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; margin: 5px; }
        .btn:hover { background: #5568d3; }
        #chat-window { height: 400px; border: 1px solid #ddd; border-radius: 5px; padding: 15px; overflow-y: auto; background: #fafafa; margin-bottom: 10px; }
        #chat-input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; }
        .message { margin: 10px 0; padding: 10px; border-radius: 5px; }
        .message-user { background: #e3f2fd; margin-left: 20%; }
        .message-assistant { background: #f3e5f5; margin-right: 20%; }
    </style>
</head>
<body>
    <div class="header">
        <h1>openclaw 可视化管理系统</h1>
        <p>集成化AI助手系统 v1.0.0</p>
    </div>
    
    <div class="container">
        <div class="grid">
            <div class="card">
                <h3>系统状态</h3>
                <div id="system-status">加载中...</div>
            </div>
            
            <div class="card">
                <h3>CPU & 内存</h3>
                <div id="cpu-memory">加载中...</div>
            </div>
            
            <div class="card">
                <h3>会话统计</h3>
                <div id="session-stats">加载中...</div>
            </div>
            
            <div class="card">
                <h3>性能指标</h3>
                <div id="performance-metrics">加载中...</div>
            </div>
        </div>
        
        <div class="card" style="margin-top: 20px;">
            <h3>智能对话</h3>
            <div id="chat-window"></div>
            <input type="text" id="chat-input" placeholder="输入消息..." onkeypress="if(event.keyCode==13) sendMessage()">
            <button class="btn" onclick="sendMessage()">发送</button>
            <button class="btn" onclick="uploadFile()">上传文件</button>
        </div>
        
        <div class="grid" style="margin-top: 20px;">
            <div class="card">
                <h3>快速操作</h3>
                <button class="btn" onclick="runCleanup()">系统清理</button>
                <button class="btn" onclick="refreshData()">刷新数据</button>
            </div>
            
            <div class="card">
                <h3>告警信息</h3>
                <div id="alerts">加载中...</div>
            </div>
        </div>
    </div>
    
    <script>
        const API_BASE = 'http://localhost:8000/api';
        
        async function fetchMonitoring() {
            try {
                const response = await fetch(API_BASE + '/monitoring/system');
                const data = await response.json();
                
                if (data.success) {
                    const m = data.data;
                    
                    document.getElementById('system-status').innerHTML = 
                        '<div class="metric"><span>CPU使用率:</span><span class="' + (m.cpu.status === 'normal' ? 'status-normal' : 'status-warning') + '">' + m.cpu.total.toFixed(1) + '%</span></div>' +
                        '<div class="metric"><span>内存使用率:</span><span class="' + (m.memory.status === 'normal' ? 'status-normal' : 'status-warning') + '">' + m.memory.percent.toFixed(1) + '%</span></div>' +
                        '<div class="metric"><span>磁盘使用率:</span><span>' + m.disk.percent.toFixed(1) + '%</span></div>';
                    
                    document.getElementById('cpu-memory').innerHTML = 
                        '<div class="metric"><span>CPU核心数:</span><span class="metric-value">' + m.cpu.cores + '</span></div>' +
                        '<div class="metric"><span>可用内存:</span><span class="metric-value">' + (m.memory.available / 1024 / 1024 / 1024).toFixed(2) + ' GB</span></div>';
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
                    const p = data.performance;
                    
                    document.getElementById('session-stats').innerHTML = 
                        '<div class="metric"><span>总会话数:</span><span class="metric-value">' + s.session_total + '</span></div>' +
                        '<div class="metric"><span>总消息数:</span><span class="metric-value">' + s.message_total + '</span></div>' +
                        '<div class="metric"><span>活跃会话:</span><span class="metric-value">' + (s.session_total - s.session_expired) + '</span></div>';
                    
                    document.getElementById('performance-metrics').innerHTML = 
                        '<div class="metric"><span>P50响应时间:</span><span class="metric-value">' + p.response_time_p50 + ' ms</span></div>' +
                        '<div class="metric"><span>P99响应时间:</span><span class="metric-value">' + p.response_time_p99 + ' ms</span></div>' +
                        '<div class="metric"><span>平均上下文长度:</span><span class="metric-value">' + p.context_length_avg.toFixed(0) + '</span></div>';
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function fetchAlerts() {
            try {
                const response = await fetch(API_BASE + '/monitoring/alerts');
                const data = await response.json();
                
                if (data.success) {
                    if (data.alerts.length === 0) {
                        document.getElementById('alerts').innerHTML = '<p style="color: #52c41a;">无告警</p>';
                    } else {
                        let html = '';
                        data.alerts.forEach(function(alert) {
                            html += '<div class="metric" style="color: #faad14;"><span>' + alert.type + ':</span><span>' + alert.message + '</span></div>';
                        });
                        document.getElementById('alerts').innerHTML = html;
                    }
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function sendMessage() {
            const input = document.getElementById('chat-input');
            const message = input.value.trim();
            
            if (!message) return;
            
            const chatWindow = document.getElementById('chat-window');
            chatWindow.innerHTML += '<div class="message message-user"><strong>您:</strong> ' + message + '</div>';
            
            try {
                const response = await fetch(API_BASE + '/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({message: message})
                });
                
                const data = await response.json();
                
                if (data.success) {
                    chatWindow.innerHTML += '<div class="message message-assistant"><strong>AI:</strong> ' + JSON.stringify(data.response).substring(0, 200) + '...</div>';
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
                        alert('上传失败：' + data.error);
                    }
                } catch (e) {
                    alert('上传出错：' + e.message);
                }
            };
            input.click();
        }
        
        async function runCleanup() {
            if (!confirm('确定要执行系统清理吗？')) return;
            
            try {
                const response = await fetch(API_BASE + '/cleanup/run', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({dry_run: false})
                });
                
                const data = await response.json();
                if (data.success) {
                    alert('清理完成！\\n删除文件：' + data.result.total_files_deleted + '\\n释放空间：' + data.result.total_space_freed_mb + ' MB');
                } else {
                    alert('清理失败：' + data.error);
                }
            } catch (e) {
                alert('出错：' + e.message);
            }
        }
        
        function refreshData() {
            fetchMonitoring();
            fetchSessionStats();
            fetchAlerts();
        }
        
        // 初始加载
        refreshData();
        
        // 每30秒自动刷新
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
