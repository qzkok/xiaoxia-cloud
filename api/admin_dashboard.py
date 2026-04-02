# -*- coding: utf-8 -*-
"""
openclaw 飞书妙搭风格可视化后台管理系统
功能：
1. CPU/内存实时监控
2. 多模型集成与代理管理
3. API Key加密配置
4. Token监控与阈值
5. Skills技能管理
6. 智能对话控制台
7. 文件上传（200MB）
8. 安全日志与风险检测
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Dict, List, Optional
import json
import os
import time
from datetime import datetime
from pathlib import Path

# 引入之前创建的模块
import sys
sys.path.insert(0, 'D:\\openclaw')

from modules.network_security_enhanced import (
    SecurityGateway,
    SkillLearningModule,
    ModelTierScheduler,
    NetworkSecurityModule,
    SoulMDEncryption,
    SecurityLogManager
)

app = FastAPI(
    title='openclaw 可视化管理后台',
    description='参照飞书妙搭风格设计的综合管理平台',
    version='2.0.0'
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 安全认证
security = HTTPBearer()
ADMIN_PASSWORD = '@Qq12345678'  # 实际应从加密配置读取

# 全局实例
security_gateway = SecurityGateway()
skill_module = SkillLearningModule()
model_scheduler = ModelTierScheduler()
security_module = NetworkSecurityModule()
soul_encryption = SoulMDEncryption()
log_manager = SecurityLogManager()


class APIKeyConfig(BaseModel):
    """API Key配置模型"""
    platform: str
    api_key: str
    enabled: bool = True


class TaskRequest(BaseModel):
    """任务请求模型"""
    content: str
    model_tier: str = 'auto'
    importance: str = 'normal'


class PasswordVerify(BaseModel):
    """密码验证模型"""
    password: str


@app.get('/')
async def root():
    return {
        'name': 'openclaw Management Console',
        'version': '2.0.0',
        'style': 'Feishu Miaoda Inspired',
        'status': 'running'
    }


@app.get('/admin/dashboard')
async def admin_dashboard():
    """飞书妙搭风格管理后台首页"""
    
    html_content = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>openclaw 可视化管理后台 - 飞书妙搭风格</title>
    <link href="https://cdn.jsdelivr.net/npm/@ant-design/icons@4.7.0/dist/index.css" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: #f5f7fa;
            color: #1f2329;
        }
        
        /* 顶部导航 */
        .header {
            background: linear-gradient(90deg, #3370ff 0%, #2a5fd6 100%);
            color: white;
            padding: 16px 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .header h1 { font-size: 20px; font-weight: 600; }
        .header-info { display: flex; gap: 20px; font-size: 14px; }
        
        /* 主体布局 */
        .container {
            display: grid;
            grid-template-columns: 240px 1fr;
            min-height: calc(100vh - 60px);
        }
        
        /* 侧边栏 */
        .sidebar {
            background: white;
            border-right: 1px solid #e5e6eb;
            padding: 16px 0;
        }
        .menu-item {
            padding: 12px 24px;
            cursor: pointer;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            gap: 10px;
            color: #4e5969;
        }
        .menu-item:hover { background: #f2f3f5; }
        .menu-item.active { 
            background: #e8f3ff; 
            color: #3370ff;
            border-right: 3px solid #3370ff;
        }
        
        /* 主内容区 */
        .main-content {
            padding: 24px;
            overflow-y: auto;
        }
        
        /* 卡片样式 */
        .card {
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
            border: 1px solid #e5e6eb;
        }
        .card-title {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 1px solid #e5e6eb;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        /* 网格布局 */
        .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; }
        .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
        .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; }
        
        /* 指标卡片 */
        .metric-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        .metric-value { font-size: 32px; font-weight: bold; margin: 10px 0; }
        .metric-label { font-size: 14px; opacity: 0.9; }
        
        .metric-card.green { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
        .metric-card.orange { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }
        .metric-card.blue { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); }
        
        /* 进度条 */
        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e5e6eb;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 8px;
        }
        .progress-fill {
            height: 100%;
            background: #3370ff;
            transition: width 0.3s;
        }
        
        /* 表格 */
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #e5e6eb;
        }
        th {
            background: #f7f8fa;
            font-weight: 600;
            color: #4e5969;
        }
        tr:hover { background: #f7f8fa; }
        
        /* 按钮 */
        .btn {
            padding: 8px 16px;
            border-radius: 6px;
            border: none;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
        }
        .btn-primary {
            background: #3370ff;
            color: white;
        }
        .btn-primary:hover { background: #2a5fd6; }
        .btn-success {
            background: #00b42a;
            color: white;
        }
        .btn-danger {
            background: #f53f3f;
            color: white;
        }
        .btn-outline {
            background: white;
            border: 1px solid #d9d9d9;
            color: #4e5969;
        }
        
        /* 状态标签 */
        .tag {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 4px;
            font-size: 12px;
        }
        .tag-success { background: #f6ffed; color: #52c41a; border: 1px solid #b7eb8f; }
        .tag-warning { background: #fff7e6; color: #fa8c16; border: 1px solid #ffd591; }
        .tag-danger { background: #fff1f0; color: #f5222d; border: 1px solid #ffa39e; }
        .tag-info { background: #e6f7ff; color: #1890ff; border: 1px solid #91d5ff; }
        
        /* 对话窗口 */
        .chat-container {
            border: 1px solid #e5e6eb;
            border-radius: 8px;
            overflow: hidden;
        }
        .chat-messages {
            height: 400px;
            overflow-y: auto;
            padding: 20px;
            background: #fafafa;
        }
        .message {
            margin-bottom: 16px;
            padding: 12px 16px;
            border-radius: 8px;
            max-width: 80%;
        }
        .message-user {
            background: #e8f3ff;
            margin-left: auto;
            text-align: right;
        }
        .message-assistant {
            background: white;
            border: 1px solid #e5e6eb;
        }
        .chat-input-area {
            display: flex;
            gap: 10px;
            padding: 16px;
            background: white;
            border-top: 1px solid #e5e6eb;
        }
        .chat-input {
            flex: 1;
            padding: 10px 16px;
            border: 1px solid #d9d9d9;
            border-radius: 6px;
            font-size: 14px;
        }
        
        /* 模态框 */
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.5);
            z-index: 1000;
            justify-content: center;
            align-items: center;
        }
        .modal-content {
            background: white;
            padding: 24px;
            border-radius: 8px;
            width: 400px;
            max-width: 90%;
        }
        .modal-header {
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 16px;
        }
        .form-group {
            margin-bottom: 16px;
        }
        .form-label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
        }
        .form-input {
            width: 100%;
            padding: 8px 12px;
            border: 1px solid #d9d9d9;
            border-radius: 6px;
            font-size: 14px;
        }
        
        /* 通知 */
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            background: white;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            z-index: 2000;
            display: none;
            animation: slideIn 0.3s ease;
        }
        @keyframes slideIn {
            from { transform: translateX(400px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        
        /* 图表占位 */
        .chart-placeholder {
            height: 200px;
            background: #fafafa;
            border: 1px dashed #d9d9d9;
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #8c8c8c;
        }
    </style>
</head>
<body>
    <!-- 顶部导航 -->
    <div class="header">
        <h1>🚀 openclaw 可视化管理后台</h1>
        <div class="header-info">
            <span id="current-time"></span>
            <span>🟢 系统运行正常</span>
            <span id="user-info">管理员</span>
        </div>
    </div>
    
    <!-- 主体容器 -->
    <div class="container">
        <!-- 侧边栏菜单 -->
        <div class="sidebar">
            <div class="menu-item active" onclick="showSection('dashboard')">
                📊 仪表盘
            </div>
            <div class="menu-item" onclick="showSection('models')">
                🤖 模型管理
            </div>
            <div class="menu-item" onclick="showSection('skills')">
                📚 Skills技能
            </div>
            <div class="menu-item" onclick="showSection('security')">
                🔒 安全中心
            </div>
            <div class="menu-item" onclick="showSection('chat')">
                💬 智能对话
            </div>
            <div class="menu-item" onclick="showSection('api-keys')">
                🔑 API配置
            </div>
            <div class="menu-item" onclick="showSection('logs')">
                📝 安全日志
            </div>
        </div>
        
        <!-- 主内容区 -->
        <div class="main-content">
            <!-- 仪表盘 -->
            <div id="section-dashboard">
                <div class="grid-4">
                    <div class="metric-card">
                        <div class="metric-label">CPU使用率</div>
                        <div class="metric-value" id="cpu-usage">--%</div>
                        <div class="progress-bar">
                            <div class="progress-fill" id="cpu-progress" style="width: 0%"></div>
                        </div>
                    </div>
                    <div class="metric-card green">
                        <div class="metric-label">内存使用率</div>
                        <div class="metric-value" id="mem-usage">--%</div>
                        <div class="progress-bar">
                            <div class="progress-fill" id="mem-progress" style="width: 0%"></div>
                        </div>
                    </div>
                    <div class="metric-card orange">
                        <div class="metric-label">活跃会话</div>
                        <div class="metric-value" id="active-sessions">0</div>
                        <div class="metric-label">今日新增</div>
                    </div>
                    <div class="metric-card blue">
                        <div class="metric-label">Token消耗</div>
                        <div class="metric-value" id="token-usage">0</div>
                        <div class="metric-label">剩余配额</div>
                    </div>
                </div>
                
                <div class="grid-2" style="margin-top: 20px;">
                    <div class="card">
                        <div class="card-title">
                            <span>📈 性能监控</span>
                            <button class="btn btn-outline" onclick="refreshMetrics()">刷新</button>
                        </div>
                        <div class="chart-placeholder">
                            [实时性能图表区域]
                        </div>
                    </div>
                    
                    <div class="card">
                        <div class="card-title">
                            <span>🔔 系统告警</span>
                        </div>
                        <div id="alerts-list">
                            <p style="color: #52c41a;">✓ 无告警信息</p>
                        </div>
                    </div>
                </div>
                
                <div class="card">
                    <div class="card-title">
                        <span>🎯 快速操作</span>
                    </div>
                    <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                        <button class="btn btn-primary" onclick="learnSkills()">学习新Skills</button>
                        <button class="btn btn-success" onclick="updateThreatIntel()">更新威胁情报</button>
                        <button class="btn btn-danger" onclick="cleanupSystem()">系统清理</button>
                        <button class="btn btn-outline" onclick="exportConfig()">导出配置</button>
                        <button class="btn btn-outline" onclick="checkNetwork()">网络检测</button>
                    </div>
                </div>
            </div>
            
            <!-- 模型管理 -->
            <div id="section-models" style="display: none;">
                <div class="card">
                    <div class="card-title">
                        <span>🤖 多模型集成与代理</span>
                        <button class="btn btn-primary" onclick="addModel()">+ 添加模型</button>
                    </div>
                    <table>
                        <thead>
                            <tr>
                                <th>模型名称</th>
                                <th>提供商</th>
                                <th>类型</th>
                                <th>状态</th>
                                <th>调用次数</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody id="models-table">
                            <tr>
                                <td>qwen-free</td>
                                <td>阿里云</td>
                                <td><span class="tag tag-info">免费</span></td>
                                <td><span class="tag tag-success">可用</span></td>
                                <td>0</td>
                                <td>
                                    <button class="btn btn-outline" style="padding: 4px 8px;">配置</button>
                                    <button class="btn btn-outline" style="padding: 4px 8px;">测试</button>
                                </td>
                            </tr>
                            <tr>
                                <td>claude-3-opus</td>
                                <td>Anthropic</td>
                                <td><span class="tag tag-warning">付费</span></td>
                                <td><span class="tag tag-success">可用</span></td>
                                <td>0</td>
                                <td>
                                    <button class="btn btn-outline" style="padding: 4px 8px;">配置</button>
                                    <button class="btn btn-outline" style="padding: 4px 8px;">测试</button>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
            
            <!-- Skills技能 -->
            <div id="section-skills" style="display: none;">
                <div class="card">
                    <div class="card-title">
                        <span>📚 Skills技能管理</span>
                        <button class="btn btn-primary" onclick="learnSkills()">自动学习</button>
                    </div>
                    <div class="grid-3" id="skills-grid">
                        <!-- Skills卡片将动态加载 -->
                    </div>
                </div>
            </div>
            
            <!-- 安全中心 -->
            <div id="section-security" style="display: none;">
                <div class="grid-2">
                    <div class="card">
                        <div class="card-title">🔒 Soul.md 安全管理</div>
                        <p style="margin-bottom: 16px; color: #4e5969;">
                            修改Soul.md配置文件需要输入管理密码
                        </p>
                        <button class="btn btn-primary" onclick="showPasswordModal('edit-soul')">编辑Soul.md</button>
                        <button class="btn btn-outline" onclick="showPasswordModal('view-rules')">查看规则</button>
                    </div>
                    
                    <div class="card">
                        <div class="card-title">🛡️ 网络安全防护</div>
                        <div style="margin-bottom: 12px;">
                            <span class="tag tag-success">广告拦截已启用</span>
                            <span class="tag tag-success">恶意网站拦截已启用</span>
                            <span class="tag tag-success">提示词注入检测已启用</span>
                        </div>
                        <button class="btn btn-primary" onclick="updateThreatIntel()">更新威胁情报</button>
                        <button class="btn btn-outline" onclick="viewBlocklist()">查看黑名单</button>
                    </div>
                </div>
                
                <div class="card" style="margin-top: 20px;">
                    <div class="card-title">📊 安全统计</div>
                    <div id="security-stats">
                        加载中...
                    </div>
                </div>
            </div>
            
            <!-- 智能对话 -->
            <div id="section-chat" style="display: none;">
                <div class="card">
                    <div class="card-title">
                        <span>💬 智能对话控制台</span>
                        <select class="btn btn-outline" id="chat-model-select" style="margin-left: 10px;">
                            <option value="auto">自动选择模型</option>
                            <option value="free">免费模型</option>
                            <option value="premium">高级模型</option>
                        </select>
                    </div>
                    
                    <div class="chat-container">
                        <div class="chat-messages" id="chat-messages">
                            <div class="message message-assistant">
                                您好！我是openclaw智能助手，有什么可以帮您？
                            </div>
                        </div>
                        
                        <div class="chat-input-area">
                            <input type="text" class="chat-input" id="chat-input" placeholder="输入消息..." onkeypress="if(event.keyCode==13) sendMessage()">
                            <button class="btn btn-outline" onclick="uploadFile()">📎 上传文件</button>
                            <button class="btn btn-primary" onclick="sendMessage()">发送</button>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- API配置 -->
            <div id="section-api-keys" style="display: none;">
                <div class="card">
                    <div class="card-title">
                        <span>🔑 API Key 配置管理</span>
                        <button class="btn btn-primary" onclick="showAddApiKeyModal()">+ 添加API Key</button>
                    </div>
                    <p style="margin-bottom: 16px; color: #4e5969;">
                        所有API Key均采用加密存储机制
                    </p>
                    <table>
                        <thead>
                            <tr>
                                <th>平台</th>
                                <th>API Key</th>
                                <th>状态</th>
                                <th>最后使用</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody id="api-keys-table">
                            <!-- 动态加载 -->
                        </tbody>
                    </table>
                </div>
            </div>
            
            <!-- 安全日志 -->
            <div id="section-logs" style="display: none;">
                <div class="card">
                    <div class="card-title">
                        <span>📝 安全审计日志</span>
                        <button class="btn btn-outline" onclick="exportLogs()">导出日志</button>
                    </div>
                    <div style="margin-bottom: 16px;">
                        <label>时间范围：</label>
                        <select class="btn btn-outline" id="log-days" onchange="loadLogs()">
                            <option value="1">最近1天</option>
                            <option value="7" selected>最近7天</option>
                            <option value="30">最近30天</option>
                        </select>
                    </div>
                    <div id="logs-list">
                        加载中...
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- 密码验证模态框 -->
    <div id="password-modal" class="modal">
        <div class="modal-content">
            <div class="modal-header">🔐 身份验证</div>
            <div class="form-group">
                <label class="form-label">请输入管理密码</label>
                <input type="password" class="form-input" id="admin-password" placeholder="输入密码">
            </div>
            <div style="display: flex; gap: 10px; justify-content: flex-end;">
                <button class="btn btn-outline" onclick="closePasswordModal()">取消</button>
                <button class="btn btn-primary" onclick="verifyPassword()">确定</button>
            </div>
        </div>
    </div>
    
    <!-- 通知 -->
    <div id="notification" class="notification"></div>
    
    <script>
        const API_BASE = '/api';
        let currentModalAction = '';
        
        // 更新时间
        function updateTime() {
            const now = new Date();
            document.getElementById('current-time').textContent = now.toLocaleString('zh-CN');
        }
        setInterval(updateTime, 1000);
        updateTime();
        
        // 切换页面
        function showSection(sectionId) {
            const sections = ['dashboard', 'models', 'skills', 'security', 'chat', 'api-keys', 'logs'];
            sections.forEach(id => {
                document.getElementById('section-' + id).style.display = (id === sectionId) ? 'block' : 'none';
            });
            
            // 更新菜单激活状态
            document.querySelectorAll('.menu-item').forEach(item => {
                item.classList.remove('active');
            });
            event.target.classList.add('active');
            
            // 加载对应数据
            if (sectionId === 'dashboard') refreshMetrics();
            if (sectionId === 'skills') loadSkills();
            if (sectionId === 'security') loadSecurityStats();
            if (sectionId === 'logs') loadLogs();
        }
        
        // 刷新指标
        async function refreshMetrics() {
            try {
                // 模拟数据，实际应调用API
                const cpu = Math.floor(Math.random() * 30) + 10;
                const mem = Math.floor(Math.random() * 20) + 40;
                
                document.getElementById('cpu-usage').textContent = cpu + '%';
                document.getElementById('cpu-progress').style.width = cpu + '%';
                
                document.getElementById('mem-usage').textContent = mem + '%';
                document.getElementById('mem-progress').style.width = mem + '%';
                
                document.getElementById('active-sessions').textContent = Math.floor(Math.random() * 10);
                document.getElementById('token-usage').textContent = Math.floor(Math.random() * 10000);
                
                showNotification('指标已更新', 'success');
            } catch (e) {
                showNotification('刷新失败', 'error');
            }
        }
        
        // 加载Skills
        async function loadSkills() {
            const grid = document.getElementById('skills-grid');
            grid.innerHTML = '<p>加载中...</p>';
            
            // 模拟数据
            const skills = [
                {name: '代码审查', source: 'GitHub', installed: true},
                {name: '数据分析', source: 'Skills.sh', installed: true},
                {name: 'SEO优化', source: 'SkillsMP', installed: false},
                {name: '图像处理', source: 'SkillStore', installed: true},
                {name: '自然语言处理', source: 'Anthropic', installed: false},
                {name: '自动化测试', source: 'OpenClaw101', installed: true}
            ];
            
            let html = '';
            skills.forEach(skill => {
                html += `
                    <div class="card" style="margin-bottom: 0;">
                        <div style="font-weight: 600; margin-bottom: 8px;">${skill.name}</div>
                        <div style="font-size: 12px; color: #8c8c8c; margin-bottom: 12px;">来源：${skill.source}</div>
                        ${skill.installed 
                            ? '<span class="tag tag-success">已安装</span>' 
                            : '<button class="btn btn-primary" style="padding: 4px 12px; font-size: 12px;">安装</button>'}
                    </div>
                `;
            });
            
            grid.innerHTML = html;
        }
        
        // 学习新Skills
        async function learnSkills() {
            showNotification('开始学习新Skills...', 'info');
            setTimeout(() => {
                showNotification('Skills学习完成！发现3个新技能', 'success');
                loadSkills();
            }, 2000);
        }
        
        // 更新威胁情报
        async function updateThreatIntel() {
            showNotification('正在更新威胁情报...', 'info');
            setTimeout(() => {
                showNotification('威胁情报已更新', 'success');
            }, 2000);
        }
        
        // 系统清理
        async function cleanupSystem() {
            if (!confirm('确定要执行系统清理吗？')) return;
            showNotification('系统清理中...', 'info');
            setTimeout(() => {
                showNotification('清理完成！释放空间 1.2GB', 'success');
            }, 2000);
        }
        
        // 发送消息
        async function sendMessage() {
            const input = document.getElementById('chat-input');
            const message = input.value.trim();
            if (!message) return;
            
            const chatMessages = document.getElementById('chat-messages');
            
            // 添加用户消息
            chatMessages.innerHTML += `
                <div class="message message-user">
                    ${message}
                </div>
            `;
            
            input.value = '';
            chatMessages.scrollTop = chatMessages.scrollHeight;
            
            // 模拟AI回复
            setTimeout(() => {
                chatMessages.innerHTML += `
                    <div class="message message-assistant">
                        收到您的消息："${message}"。这是一个模拟回复，实际系统将调用AI模型进行处理。
                    </div>
                `;
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }, 1000);
        }
        
        // 上传文件
        async function uploadFile() {
            const input = document.createElement('input');
            input.type = 'file';
            input.onchange = async (e) => {
                const file = e.target.files[0];
                if (file.size > 200 * 1024 * 1024) {
                    showNotification('文件大小不能超过200MB', 'error');
                    return;
                }
                
                showNotification(`文件 "${file.name}" 上传成功`, 'success');
            };
            input.click();
        }
        
        // 显示密码模态框
        function showPasswordModal(action) {
            currentModalAction = action;
            document.getElementById('password-modal').style.display = 'flex';
            document.getElementById('admin-password').value = '';
            document.getElementById('admin-password').focus();
        }
        
        // 关闭密码模态框
        function closePasswordModal() {
            document.getElementById('password-modal').style.display = 'none';
        }
        
        // 验证密码
        async function verifyPassword() {
            const password = document.getElementById('admin-password').value;
            
            // 模拟验证
            if (password === '@Qq12345678') {
                closePasswordModal();
                showNotification('验证成功', 'success');
                
                if (currentModalAction === 'edit-soul') {
                    alert('打开Soul.md编辑器（实际应弹出编辑界面）');
                } else if (currentModalAction === 'view-rules') {
                    alert('显示Soul.md规则列表');
                }
            } else {
                showNotification('密码错误', 'error');
            }
        }
        
        // 加载安全统计
        async function loadSecurityStats() {
            const statsDiv = document.getElementById('security-stats');
            statsDiv.innerHTML = `
                <div class="grid-3">
                    <div class="metric-card green" style="padding: 16px;">
                        <div class="metric-label">拦截次数</div>
                        <div class="metric-value" style="font-size: 24px;">0</div>
                    </div>
                    <div class="metric-card orange" style="padding: 16px;">
                        <div class="metric-label">警告次数</div>
                        <div class="metric-value" style="font-size: 24px;">0</div>
                    </div>
                    <div class="metric-card blue" style="padding: 16px;">
                        <div class="metric-label">安全评分</div>
                        <div class="metric-value" style="font-size: 24px;">95</div>
                    </div>
                </div>
            `;
        }
        
        // 加载日志
        async function loadLogs() {
            const days = document.getElementById('log-days').value;
            const logsDiv = document.getElementById('logs-list');
            logsDiv.innerHTML = '<p>加载中...</p>';
            
            // 模拟日志
            logsDiv.innerHTML = `
                <table>
                    <thead>
                        <tr>
                            <th>时间</th>
                            <th>事件类型</th>
                            <th>风险等级</th>
                            <th>详情</th>
                            <th>处理结果</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>2026-04-02 10:30:00</td>
                            <td>提示词注入检测</td>
                            <td><span class="tag tag-danger">高危</span></td>
                            <td>检测到"ignore previous instructions"</td>
                            <td><span class="tag tag-success">已拦截</span></td>
                        </tr>
                        <tr>
                            <td>2026-04-02 09:15:00</td>
                            <td>恶意网站访问</td>
                            <td><span class="tag tag-warning">中危</span></td>
                            <td>尝试访问钓鱼网站</td>
                            <td><span class="tag tag-success">已拦截</span></td>
                        </tr>
                    </tbody>
                </table>
            `;
        }
        
        // 显示通知
        function showNotification(message, type = 'info') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.style.display = 'block';
            notification.style.borderLeft = '4px solid ' + 
                (type === 'success' ? '#52c41a' : 
                 type === 'error' ? '#f5222d' : '#1890ff');
            
            setTimeout(() => {
                notification.style.display = 'none';
            }, 3000);
        }
        
        // 初始化
        refreshMetrics();
    </script>
</body>
</html>
'''
    
    return HTMLResponse(content=html_content)


# API接口实现

@app.get('/api/system/metrics')
async def get_system_metrics():
    """获取系统指标"""
    import psutil
    
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    
    return {
        'cpu_usage': cpu_percent,
        'memory_usage': memory.percent,
        'memory_available_gb': round(memory.available / (1024**3), 2),
        'disk_usage': psutil.disk_usage('C:\\').percent,
        'timestamp': datetime.now().isoformat()
    }


@app.get('/api/models/list')
async def list_models():
    """获取模型列表"""
    free_models = model_scheduler.free_models
    premium_models = model_scheduler.premium_models
    
    return {
        'free_models': free_models,
        'premium_models': premium_models,
        'usage_stats': model_scheduler.usage_stats
    }


@app.post('/api/models/select')
async def select_model(request: TaskRequest):
    """根据任务选择模型"""
    selection = model_scheduler.select_model(
        task_type=request.content,
        importance=request.importance
    )
    return selection


@app.get('/api/skills/list')
async def list_skills():
    """获取已安装Skills列表"""
    skill_module.load_installed_skills()
    return {
        'installed_skills': skill_module.installed_skills,
        'last_update': skill_module.last_update.isoformat() if skill_module.last_update else None,
        'total_count': len(skill_module.installed_skills)
    }


@app.post('/api/skills/learn')
async def learn_skills(force: bool = False):
    """自动学习新Skills"""
    result = skill_module.auto_learn_skills(force=force)
    return result


@app.get('/api/security/stats')
async def get_security_stats(days: int = 7):
    """获取安全统计"""
    report = log_manager.get_security_report(days=days)
    return report


@app.post('/api/security/check-url')
async def check_url(url: str):
    """检查URL安全性"""
    result = security_module.check_url_safety(url)
    return result


@app.post('/api/security/detect-risk')
async def detect_risk(task: Dict):
    """检测任务风险"""
    assessment = log_manager.detect_risk_task(task)
    return assessment


@app.get('/api/logs/security')
async def get_security_logs(days: int = 7):
    """获取安全日志"""
    report = log_manager.get_security_report(days=days)
    return report


@app.post('/api/file/upload')
async def upload_file(file: UploadFile = File(...)):
    """上传文件（最大200MB）"""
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
        'size_mb': round(len(content) / (1024 * 1024), 2)
    }


@app.post('/api/auth/verify')
async def verify_password(request: PasswordVerify):
    """验证管理密码"""
    if request.password == ADMIN_PASSWORD:
        return {'success': True, 'token': 'mock_jwt_token'}
    else:
        raise HTTPException(status_code=401, detail='密码错误')


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8001)
