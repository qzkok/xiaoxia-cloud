# -*- coding: utf-8 -*-
"""
系统清理模块
功能：自动清理缓存、临时文件、日志等
计划任务：每周日20:00自动执行
"""

import os
import shutil
import fnmatch
from typing import List, Dict
from datetime import datetime
from pathlib import Path


class CleanupModule:
    """系统清理模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('cleanup_schedule', {})
        self.exclude_patterns = self.config.get('exclude_patterns', [])
        self.cleanup_paths = self.config.get('cleanup_paths', [])
        self.stats = {
            'total_cleaned': 0,
            'files_deleted': 0,
            'folders_deleted': 0,
            'last_cleanup': None
        }
    
    def should_exclude(self, file_path: str) -> bool:
        """检查文件是否应该排除"""
        file_name = os.path.basename(file_path)
        file_ext = os.path.splitext(file_path)[1].lower()
        
        for pattern in self.exclude_patterns:
            if fnmatch.fnmatch(file_name, pattern) or fnmatch.fnmatch(file_ext, pattern):
                return True
        
        # 特别保护WPS和OFFICE文件
        office_extensions = ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.pdf', '.wps', '.et', '.dps']
        if file_ext.lower() in office_extensions:
            return True
        
        # 保护数据库文件
        db_extensions = ['.db', '.mdb', '.accdb', '.sqlite', '.sqlite3']
        if file_ext.lower() in db_extensions:
            return True
        
        return False
    
    def get_folder_size(self, folder_path: str) -> int:
        """获取文件夹大小（字节）"""
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(folder_path):
                for filename in filenames:
                    file_path = os.path.join(dirpath, filename)
                    try:
                        if not os.path.islink(file_path):
                            total_size += os.path.getsize(file_path)
                    except (OSError, IOError):
                        pass
        except Exception:
            pass
        return total_size
    
    def clean_directory(self, dir_path: str, dry_run: bool = False) -> Dict:
        """清理指定目录"""
        result = {
            'path': dir_path,
            'files_deleted': 0,
            'folders_deleted': 0,
            'space_freed': 0,
            'errors': []
        }
        
        if not os.path.exists(dir_path):
            result['errors'].append('目录不存在：' + dir_path)
            return result
        
        try:
            # 遍历目录
            for root, dirs, files in os.walk(dir_path, topdown=False):
                # 删除文件
                for file_name in files:
                    file_path = os.path.join(root, file_name)
                    
                    if self.should_exclude(file_path):
                        continue
                    
                    try:
                        file_size = os.path.getsize(file_path)
                        if not dry_run:
                            os.remove(file_path)
                        result['files_deleted'] += 1
                        result['space_freed'] += file_size
                    except Exception as e:
                        result['errors'].append('删除文件失败：' + file_path + ' - ' + str(e))
                
                # 删除空目录
                for dir_name in dirs:
                    dir_full_path = os.path.join(root, dir_name)
                    try:
                        if not os.listdir(dir_full_path):
                            if not dry_run:
                                os.rmdir(dir_full_path)
                            result['folders_deleted'] += 1
                    except Exception as e:
                        result['errors'].append('删除目录失败：' + dir_full_path + ' - ' + str(e))
            
            # 如果根目录为空且不是系统关键目录，尝试删除
            if not os.listdir(dir_path) and dir_path not in ['C:\\Windows', 'C:\\']:
                try:
                    if not dry_run:
                        os.rmdir(dir_path)
                    result['folders_deleted'] += 1
                except Exception:
                    pass
        
        except Exception as e:
            result['errors'].append('清理过程出错：' + str(e))
        
        return result
    
    def clean_windows_logs(self, dry_run: bool = False) -> Dict:
        """清理Windows日志目录"""
        log_paths = [
            'C:\\Windows\\Logs',
            'C:\\Windows\\Panther',
            'C:\\Windows\\Prefetch',
            'C:\\Windows\\temp'
        ]
        
        results = []
        for path in log_paths:
            if os.path.exists(path):
                result = self.clean_directory(path, dry_run)
                results.append(result)
        
        return self._merge_results(results)
    
    def clean_temp_folders(self, dry_run: bool = False) -> Dict:
        """清理临时文件夹"""
        temp_paths = self.cleanup_paths.copy()
        
        # 添加常见临时目录
        temp_env = os.environ.get('TEMP', '')
        tmp_env = os.environ.get('TMP', '')
        
        if temp_env and temp_env not in temp_paths:
            temp_paths.append(temp_env)
        if tmp_env and tmp_env not in temp_paths:
            temp_paths.append(tmp_env)
        
        # 添加E:\\TEMP
        if 'E:\\TEMP' not in temp_paths:
            temp_paths.append('E:\\TEMP')
        
        results = []
        for path in temp_paths:
            if os.path.exists(path):
                result = self.clean_directory(path, dry_run)
                results.append(result)
        
        return self._merge_results(results)
    
    def clean_browser_cache(self, dry_run: bool = False) -> Dict:
        """清理浏览器缓存"""
        browser_cache_paths = [
            os.path.expanduser('~\\AppData\\Local\\Google\\Chrome\\User Data\\Default\\Cache'),
            os.path.expanduser('~\\AppData\\Local\\Microsoft\\Edge\\User Data\\Default\\Cache'),
            os.path.expanduser('~\\AppData\\Local\\Mozilla\\Firefox\\Profiles\\*\\cache2'),
            os.path.expanduser('~\\AppData\\Roaming\\Apple Computer\\WebKit\\*\\Cache')
        ]
        
        results = []
        for path_pattern in browser_cache_paths:
            if '*' in path_pattern:
                # 处理通配符路径
                base_path = os.path.dirname(path_pattern)
                if os.path.exists(base_path):
                    for item in os.listdir(base_path):
                        full_path = os.path.join(base_path, item, os.path.basename(path_pattern))
                        if os.path.exists(full_path):
                            result = self.clean_directory(full_path, dry_run)
                            results.append(result)
            else:
                if os.path.exists(path_pattern):
                    result = self.clean_directory(path_pattern, dry_run)
                    results.append(result)
        
        return self._merge_results(results)
    
    def clean_system_cache(self, dry_run: bool = False) -> Dict:
        """清理系统缓存"""
        cache_paths = [
            'C:\\Windows\\SoftwareDistribution\\Download',
            'C:\\Windows\\Installer\\$PatchCache$',
            os.path.expanduser('~\\AppData\\Local\\Temp'),
            'C:\\$Recycle.Bin'
        ]
        
        results = []
        for path in cache_paths:
            if os.path.exists(path):
                result = self.clean_directory(path, dry_run)
                results.append(result)
        
        return self._merge_results(results)
    
    def _merge_results(self, results: List[Dict]) -> Dict:
        """合并多个清理结果"""
        merged = {
            'files_deleted': 0,
            'folders_deleted': 0,
            'space_freed': 0,
            'errors': [],
            'details': results
        }
        
        for result in results:
            merged['files_deleted'] += result.get('files_deleted', 0)
            merged['folders_deleted'] += result.get('folders_deleted', 0)
            merged['space_freed'] += result.get('space_freed', 0)
            merged['errors'].extend(result.get('errors', []))
        
        return merged
    
    def run_full_cleanup(self, dry_run: bool = False) -> Dict:
        """执行完整清理"""
        print('开始系统清理...')
        
        all_results = []
        
        # 清理Windows日志
        print('清理Windows日志...')
        result = self.clean_windows_logs(dry_run)
        all_results.append({'type': 'windows_logs', 'result': result})
        
        # 清理临时文件夹
        print('清理临时文件夹...')
        result = self.clean_temp_folders(dry_run)
        all_results.append({'type': 'temp_folders', 'result': result})
        
        # 清理浏览器缓存
        print('清理浏览器缓存...')
        result = self.clean_browser_cache(dry_run)
        all_results.append({'type': 'browser_cache', 'result': result})
        
        # 清理系统缓存
        print('清理系统缓存...')
        result = self.clean_system_cache(dry_run)
        all_results.append({'type': 'system_cache', 'result': result})
        
        # 统计总计
        total_files = 0
        total_folders = 0
        total_space = 0
        all_errors = []
        
        for item in all_results:
            res = item['result']
            total_files += res.get('files_deleted', 0)
            total_folders += res.get('folders_deleted', 0)
            total_space += res.get('space_freed', 0)
            all_errors.extend(res.get('errors', []))
        
        # 更新统计
        self.stats['files_deleted'] += total_files
        self.stats['folders_deleted'] += total_folders
        self.stats['total_cleaned'] += total_space
        self.stats['last_cleanup'] = datetime.now().isoformat()
        
        summary = {
            'success': True,
            'dry_run': dry_run,
            'total_files_deleted': total_files,
            'total_folders_deleted': total_folders,
            'total_space_freed_bytes': total_space,
            'total_space_freed_mb': round(total_space / (1024 * 1024), 2),
            'total_space_freed_gb': round(total_space / (1024 * 1024 * 1024), 2),
            'errors_count': len(all_errors),
            'errors': all_errors[:10],  # 只显示前10个错误
            'details': all_results,
            'timestamp': datetime.now().isoformat()
        }
        
        if dry_run:
            print('预览模式：未实际删除任何文件')
        
        print('清理完成！')
        print('删除文件数：' + str(total_files))
        print('删除文件夹数：' + str(total_folders))
        print('释放空间：' + str(summary['total_space_freed_mb']) + ' MB')
        
        return summary
    
    def get_stats(self) -> Dict:
        """获取清理统计"""
        return self.stats.copy()
    
    def schedule_cleanup(self):
        """设置定时清理任务（由主程序调度器调用）"""
        # 这个函数会被APScheduler调用
        return self.run_full_cleanup(dry_run=False)
