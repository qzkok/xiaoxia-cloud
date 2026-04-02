# -*- coding: utf-8 -*-
"""
系统监控模块
功能：CPU监控、内存监控、Token监控、性能面板等
"""

import psutil
import time
from typing import Dict, List, Optional
from datetime import datetime


class MonitoringModule:
    """系统监控模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('monitoring', {})
        self.metrics_history = []
        self.session_stats = {
            'session_total': 0,
            'session_created': 0,
            'session_expired': 0,
            'message_total': 0,
            'message_by_channel': {},
            'message_by_model': {},
            'response_times': [],
            'context_lengths': []
        }
        
        # 阈值配置
        self.cpu_threshold = self.config.get('cpu_threshold', 80)
        self.memory_threshold = self.config.get('memory_threshold', 85)
        self.token_threshold = self.config.get('token_threshold', 100000)
        self.response_time_p99_threshold = self.config.get('response_time_p99_threshold', 5000)
    
    def get_cpu_usage(self) -> Dict:
        """获取CPU使用率"""
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_per_core = psutil.cpu_percent(interval=1, percpu=True)
        
        return {
            'total': cpu_percent,
            'per_core': cpu_per_core,
            'cores': psutil.cpu_count(),
            'frequency': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
            'timestamp': datetime.now().isoformat(),
            'status': 'warning' if cpu_percent > self.cpu_threshold else 'normal'
        }
    
    def get_memory_usage(self) -> Dict:
        """获取内存使用情况"""
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        return {
            'total': memory.total,
            'available': memory.available,
            'used': memory.used,
            'percent': memory.percent,
            'swap_total': swap.total,
            'swap_used': swap.used,
            'swap_percent': swap.percent,
            'timestamp': datetime.now().isoformat(),
            'status': 'warning' if memory.percent > self.memory_threshold else 'normal'
        }
    
    def get_disk_usage(self, path: str = 'C:\\') -> Dict:
        """获取磁盘使用情况"""
        try:
            disk = psutil.disk_usage(path)
            return {
                'path': path,
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'percent': disk.percent,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_network_io(self) -> Dict:
        """获取网络IO统计"""
        net_io = psutil.net_io_counters()
        
        return {
            'bytes_sent': net_io.bytes_sent,
            'bytes_recv': net_io.bytes_recv,
            'packets_sent': net_io.packets_sent,
            'packets_recv': net_io.packets_recv,
            'errin': net_io.errin,
            'errout': net_io.errout,
            'dropin': net_io.dropin,
            'dropout': net_io.dropout,
            'timestamp': datetime.now().isoformat()
        }
    
    def get_process_list(self, limit: int = 10) -> List[Dict]:
        """获取进程列表（按CPU使用率排序）"""
        processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'cpu_percent': proc.info['cpu_percent'],
                    'memory_percent': proc.info['memory_percent']
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # 按CPU使用率排序
        processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
        
        return processes[:limit]
    
    def record_session_event(self, event_type: str, channel: str = '', model: str = ''):
        """记录会话事件"""
        if event_type == 'created':
            self.session_stats['session_created'] += 1
            self.session_stats['session_total'] += 1
        elif event_type == 'expired':
            self.session_stats['session_expired'] += 1
            self.session_stats['session_total'] -= 1
        elif event_type == 'message':
            self.session_stats['message_total'] += 1
            
            if channel:
                if channel not in self.session_stats['message_by_channel']:
                    self.session_stats['message_by_channel'][channel] = 0
                self.session_stats['message_by_channel'][channel] += 1
            
            if model:
                if model not in self.session_stats['message_by_model']:
                    self.session_stats['message_by_model'][model] = 0
                self.session_stats['message_by_model'][model] += 1
    
    def record_response_time(self, response_time_ms: float):
        """记录响应时间"""
        self.session_stats['response_times'].append(response_time_ms)
        
        # 保留最近1000条记录
        if len(self.session_stats['response_times']) > 1000:
            self.session_stats['response_times'] = self.session_stats['response_times'][-1000:]
    
    def record_context_length(self, length: int):
        """记录上下文长度"""
        self.session_stats['context_lengths'].append(length)
        
        if len(self.session_stats['context_lengths']) > 1000:
            self.session_stats['context_lengths'] = self.session_stats['context_lengths'][-1000:]
    
    def get_performance_metrics(self) -> Dict:
        """获取性能指标"""
        response_times = self.session_stats['response_times']
        context_lengths = self.session_stats['context_lengths']
        
        # 计算百分位
        p50 = 0
        p99 = 0
        if response_times:
            sorted_times = sorted(response_times)
            p50_idx = int(len(sorted_times) * 0.5)
            p99_idx = int(len(sorted_times) * 0.99)
            p50 = sorted_times[p50_idx] if p50_idx < len(sorted_times) else sorted_times[-1]
            p99 = sorted_times[p99_idx] if p99_idx < len(sorted_times) else sorted_times[-1]
        
        avg_context = sum(context_lengths) / len(context_lengths) if context_lengths else 0
        
        return {
            'response_time_p50': round(p50, 2),
            'response_time_p99': round(p99, 2),
            'context_length_avg': round(avg_context, 2),
            'response_time_status': 'warning' if p99 > self.response_time_p99_threshold else 'normal'
        }
    
    def get_session_stats(self) -> Dict:
        """获取会话统计"""
        return {
            'session_total': self.session_stats['session_total'],
            'session_created': self.session_stats['session_created'],
            'session_expired': self.session_stats['session_expired'],
            'message_total': self.session_stats['message_total'],
            'message_by_channel': self.session_stats['message_by_channel'],
            'message_by_model': self.session_stats['message_by_model']
        }
    
    def get_all_metrics(self) -> Dict:
        """获取所有监控指标"""
        return {
            'cpu': self.get_cpu_usage(),
            'memory': self.get_memory_usage(),
            'disk': self.get_disk_usage(),
            'network': self.get_network_io(),
            'top_processes': self.get_process_list(5),
            'session_stats': self.get_session_stats(),
            'performance': self.get_performance_metrics(),
            'timestamp': datetime.now().isoformat()
        }
    
    def check_alerts(self) -> List[Dict]:
        """检查告警"""
        alerts = []
        
        cpu = self.get_cpu_usage()
        if cpu['total'] > self.cpu_threshold:
            alerts.append({
                'type': 'cpu_high',
                'message': 'CPU使用率过高：' + str(cpu['total']) + '%',
                'value': cpu['total'],
                'threshold': self.cpu_threshold
            })
        
        memory = self.get_memory_usage()
        if memory['percent'] > self.memory_threshold:
            alerts.append({
                'type': 'memory_high',
                'message': '内存使用率过高：' + str(memory['percent']) + '%',
                'value': memory['percent'],
                'threshold': self.memory_threshold
            })
        
        perf = self.get_performance_metrics()
        if perf['response_time_p99'] > self.response_time_p99_threshold:
            alerts.append({
                'type': 'response_time_high',
                'message': 'P99响应时间过长：' + str(perf['response_time_p99']) + 'ms',
                'value': perf['response_time_p99'],
                'threshold': self.response_time_p99_threshold
            })
        
        return alerts
    
    def export_metrics(self, format: str = 'json') -> str:
        """导出监控数据"""
        import json
        
        metrics = self.get_all_metrics()
        
        if format == 'json':
            return json.dumps(metrics, ensure_ascii=False, indent=2)
        elif format == 'csv':
            # CSV格式导出
            lines = ['metric,value,timestamp']
            lines.append('cpu_total,' + str(metrics['cpu']['total']) + ',' + metrics['timestamp'])
            lines.append('memory_percent,' + str(metrics['memory']['percent']) + ',' + metrics['timestamp'])
            return '\n'.join(lines)
        
        return json.dumps(metrics)
