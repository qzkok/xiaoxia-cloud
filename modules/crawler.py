# -*- coding: utf-8 -*-
"""
自动爬虫系统模块
功能：网络数据抓取、自动更新、智能解析
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from datetime import datetime


class CrawlerModule:
    """爬虫模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('crawler', {})
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'
        }
        
        # 数据源配置
        self.data_sources = {
            'finance': [
                'https://www.sse.com.cn/',
                'https://www.szse.cn/',
                'https://finance.sina.com.cn/'
            ],
            'statistics': [
                'http://www.stats.gov.cn/',
                'https://data.stats.gov.cn/'
            ],
            'news': [
                'https://www.xinhuanet.com/',
                'https://www.people.com.cn/'
            ]
        }
    
    async def _init_session(self):
        """初始化HTTP会话"""
        if self.session is None:
            self.session = aiohttp.ClientSession(headers=self.headers)
    
    async def close(self):
        """关闭会话"""
        if self.session:
            await self.session.close()
    
    async def fetch_page(self, url: str) -> Optional[str]:
        """获取网页内容"""
        await self._init_session()
        
        try:
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    print('获取失败：' + url + ' 状态码：' + str(response.status))
                    return None
        except Exception as e:
            print('请求出错：' + str(e))
            return None
    
    async def parse_html(self, html: str, selectors: Dict) -> Dict:
        """解析HTML内容"""
        soup = BeautifulSoup(html, 'html.parser')
        result = {}
        
        for key, selector in selectors.items():
            elements = soup.select(selector)
            if elements:
                if len(elements) == 1:
                    result[key] = elements[0].get_text(strip=True)
                else:
                    result[key] = [elem.get_text(strip=True) for elem in elements]
        
        return result
    
    async def crawl_finance_data(self) -> Dict:
        """爬取金融数据"""
        result = {
            'timestamp': datetime.now().isoformat(),
            'sources': []
        }
        
        for source_url in self.data_sources['finance']:
            try:
                html = await self.fetch_page(source_url)
                if html:
                    result['sources'].append({
                        'url': source_url,
                        'status': 'success',
                        'content_length': len(html)
                    })
                else:
                    result['sources'].append({
                        'url': source_url,
                        'status': 'failed'
                    })
            except Exception as e:
                result['sources'].append({
                    'url': source_url,
                    'status': 'error',
                    'error': str(e)
                })
        
        return result
    
    async def crawl_statistics_data(self) -> Dict:
        """爬取统计数据"""
        result = {
            'timestamp': datetime.now().isoformat(),
            'sources': []
        }
        
        for source_url in self.data_sources['statistics']:
            try:
                html = await self.fetch_page(source_url)
                if html:
                    result['sources'].append({
                        'url': source_url,
                        'status': 'success'
                    })
                else:
                    result['sources'].append({
                        'url': source_url,
                        'status': 'failed'
                    })
            except Exception as e:
                result['sources'].append({
                    'url': source_url,
                    'status': 'error',
                    'error': str(e)
                })
        
        return result
    
    async def crawl_news(self, keywords: List[str] = None) -> Dict:
        """爬取新闻"""
        if keywords is None:
            keywords = ['AI', '人工智能', '科技']
        
        result = {
            'timestamp': datetime.now().isoformat(),
            'keywords': keywords,
            'news': []
        }
        
        for source_url in self.data_sources['news']:
            try:
                html = await self.fetch_page(source_url)
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # 查找新闻链接（通用选择器，可能需要根据具体网站调整）
                    links = soup.find_all('a', href=True)
                    
                    for link in links[:20]:  # 限制数量
                        title = link.get_text(strip=True)
                        href = link['href']
                        
                        if title and len(title) > 5:
                            # 检查是否包含关键词
                            match = False
                            if keywords:
                                for kw in keywords:
                                    if kw in title:
                                        match = True
                                        break
                            else:
                                match = True
                            
                            if match:
                                result['news'].append({
                                    'title': title,
                                    'url': href if href.startswith('http') else source_url + href,
                                    'source': source_url
                                })
            except Exception as e:
                print('爬取新闻失败：' + str(e))
        
        return result
    
    async def auto_update(self) -> Dict:
        """自动更新数据"""
        tasks = [
            self.crawl_finance_data(),
            self.crawl_statistics_data(),
            self.crawl_news()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'finance': results[0] if not isinstance(results[0], Exception) else {'error': str(results[0])},
            'statistics': results[1] if not isinstance(results[1], Exception) else {'error': str(results[1])},
            'news': results[2] if not isinstance(results[2], Exception) else {'error': str(results[2])}
        }
    
    def crawl_sync(self, task_type: str = 'all') -> Dict:
        """同步爬取方法"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            if task_type == 'finance':
                return loop.run_until_complete(self.crawl_finance_data())
            elif task_type == 'statistics':
                return loop.run_until_complete(self.crawl_statistics_data())
            elif task_type == 'news':
                return loop.run_until_complete(self.crawl_news())
            elif task_type == 'all':
                return loop.run_until_complete(self.auto_update())
            else:
                return {'error': '未知的任务类型：' + task_type}
        finally:
            loop.close()
    
    def check_404(self, urls: List[str]) -> Dict:
        """检查404链接"""
        async def check_urls():
            await self._init_session()
            results = []
            
            for url in urls:
                try:
                    async with self.session.get(url, timeout=10) as response:
                        results.append({
                            'url': url,
                            'status': response.status,
                            'is_404': response.status == 404
                        })
                except Exception as e:
                    results.append({
                        'url': url,
                        'status': 'error',
                        'error': str(e),
                        'is_404': False
                    })
            
            return results
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            return loop.run_until_complete(check_urls())
        finally:
            loop.close()
