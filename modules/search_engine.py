# -*- coding: utf-8 -*-
"""
搜索引擎集成模块
支持：Google, Bing, Yahoo, Yandex, Naver, DuckDuckGo
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional
from bs4 import BeautifulSoup


class SearchEngineModule:
    """搜索引擎模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('search_engines', {})
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    
    async def _init_session(self):
        """初始化HTTP会话"""
        if self.session is None:
            self.session = aiohttp.ClientSession(headers=self.headers)
    
    async def close(self):
        """关闭会话"""
        if self.session:
            await self.session.close()
    
    async def search_google(self, query: str, num_results: int = 10) -> List[Dict]:
        """Google搜索"""
        if not self.config.get('google', {}).get('enabled', False):
            return []
        
        await self._init_session()
        results = []
        
        try:
            url = 'https://www.google.com/search'
            params = {'q': query, 'num': num_results}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # 解析搜索结果
                    for g in soup.select('div.g'):
                        title_elem = g.select_one('h3')
                        link_elem = g.select_one('a')
                        snippet_elem = g.select_one('div.VwiC3b')
                        
                        if title_elem and link_elem:
                            results.append({
                                'title': title_elem.text,
                                'url': link_elem.get('href', ''),
                                'snippet': snippet_elem.text if snippet_elem else '',
                                'engine': 'google'
                            })
                            
                            if len(results) >= num_results:
                                break
        except Exception as e:
            print('Google搜索错误：' + str(e))
        
        return results
    
    async def search_bing(self, query: str, num_results: int = 10) -> List[Dict]:
        """Bing搜索"""
        if not self.config.get('bing', {}).get('enabled', False):
            return []
        
        await self._init_session()
        results = []
        
        try:
            url = 'https://www.bing.com/search'
            params = {'q': query, 'count': num_results}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    for result in soup.select('li.b_algo'):
                        title_elem = result.select_one('h2 a')
                        snippet_elem = result.select_one('div.b_caption p')
                        
                        if title_elem:
                            results.append({
                                'title': title_elem.text,
                                'url': title_elem.get('href', ''),
                                'snippet': snippet_elem.text if snippet_elem else '',
                                'engine': 'bing'
                            })
                            
                            if len(results) >= num_results:
                                break
        except Exception as e:
            print('Bing搜索错误：' + str(e))
        
        return results
    
    async def search_yahoo(self, query: str, num_results: int = 10) -> List[Dict]:
        """Yahoo搜索"""
        if not self.config.get('yahoo', {}).get('enabled', False):
            return []
        
        await self._init_session()
        results = []
        
        try:
            url = 'https://search.yahoo.com/search'
            params = {'p': query, 'n': num_results}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    for result in soup.select('div.algo'):
                        title_elem = result.select_one('h3.title a')
                        snippet_elem = result.select_one('div.compText')
                        
                        if title_elem:
                            results.append({
                                'title': title_elem.text,
                                'url': title_elem.get('href', ''),
                                'snippet': snippet_elem.text if snippet_elem else '',
                                'engine': 'yahoo'
                            })
        except Exception as e:
            print('Yahoo搜索错误：' + str(e))
        
        return results
    
    async def search_yandex(self, query: str, num_results: int = 10) -> List[Dict]:
        """Yandex搜索"""
        if not self.config.get('yandex', {}).get('enabled', False):
            return []
        
        await self._init_session()
        results = []
        
        try:
            url = 'https://yandex.com/search/'
            params = {'text': query}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    for result in soup.select('li.serp-item'):
                        title_elem = result.select_one('a.link_theme-black')
                        snippet_elem = result.select_one('div OrganicTextContentSpan')
                        
                        if title_elem:
                            results.append({
                                'title': title_elem.text,
                                'url': title_elem.get('href', ''),
                                'snippet': snippet_elem.text if snippet_elem else '',
                                'engine': 'yandex'
                            })
        except Exception as e:
            print('Yandex搜索错误：' + str(e))
        
        return results
    
    async def search_naver(self, query: str, num_results: int = 10) -> List[Dict]:
        """Naver搜索"""
        if not self.config.get('naver', {}).get('enabled', False):
            return []
        
        await self._init_session()
        results = []
        
        try:
            url = 'https://search.naver.com/napier'
            params = {'query': query}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    for result in soup.select('li.sh_web_content'):
                        title_elem = result.select_one('a.sh_title_link')
                        snippet_elem = result.select_one('span.total_dsc')
                        
                        if title_elem:
                            results.append({
                                'title': title_elem.text,
                                'url': title_elem.get('href', ''),
                                'snippet': snippet_elem.text if snippet_elem else '',
                                'engine': 'naver'
                            })
        except Exception as e:
            print('Naver搜索错误：' + str(e))
        
        return results
    
    async def search_duckduckgo(self, query: str, num_results: int = 10) -> List[Dict]:
        """DuckDuckGo搜索"""
        if not self.config.get('duckduckgo', {}).get('enabled', False):
            return []
        
        await self._init_session()
        results = []
        
        try:
            url = 'https://duckduckgo.com/html/'
            data = {'q': query}
            
            async with self.session.post(url, data=data) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    for result in soup.select('div.results_links'):
                        title_elem = result.select_one('a.result__a')
                        snippet_elem = result.select_one('a.result__snippet')
                        
                        if title_elem:
                            results.append({
                                'title': title_elem.text,
                                'url': title_elem.get('href', ''),
                                'snippet': snippet_elem.text if snippet_elem else '',
                                'engine': 'duckduckgo'
                            })
        except Exception as e:
            print('DuckDuckGo搜索错误：' + str(e))
        
        return results
    
    async def search_all(self, query: str, num_results: int = 10) -> Dict[str, List[Dict]]:
        """同时搜索所有启用的搜索引擎"""
        tasks = []
        
        if self.config.get('google', {}).get('enabled', False):
            tasks.append(('google', self.search_google(query, num_results)))
        if self.config.get('bing', {}).get('enabled', False):
            tasks.append(('bing', self.search_bing(query, num_results)))
        if self.config.get('yahoo', {}).get('enabled', False):
            tasks.append(('yahoo', self.search_yahoo(query, num_results)))
        if self.config.get('yandex', {}).get('enabled', False):
            tasks.append(('yandex', self.search_yandex(query, num_results)))
        if self.config.get('naver', {}).get('enabled', False):
            tasks.append(('naver', self.search_naver(query, num_results)))
        if self.config.get('duckduckgo', {}).get('enabled', False):
            tasks.append(('duckduckgo', self.search_duckduckgo(query, num_results)))
        
        results = {}
        if tasks:
            task_list = [task[1] for task in tasks]
            task_names = [task[0] for task in tasks]
            
            completed = await asyncio.gather(*task_list, return_exceptions=True)
            
            for i, result in enumerate(completed):
                if isinstance(result, Exception):
                    print(task_names[i] + '搜索失败：' + str(result))
                    results[task_names[i]] = []
                else:
                    results[task_names[i]] = result
        
        return results
    
    def search_sync(self, query: str, engine: str = 'all', num_results: int = 10) -> List[Dict]:
        """同步搜索方法"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            if engine == 'all':
                return loop.run_until_complete(self.search_all(query, num_results))
            else:
                search_func = getattr(self, 'search_' + engine, None)
                if search_func:
                    return loop.run_until_complete(search_func(query, num_results))
                return []
        finally:
            loop.close()
