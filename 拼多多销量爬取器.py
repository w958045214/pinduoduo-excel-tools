#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
拼多多商品销量爬取器
功能：爬取拼多多商品页面的销量信息（已抢xxx件）
作者：AI助手
版本：1.0
"""

import requests
import re
import json
import time
import pandas as pd
from urllib.parse import urlparse, parse_qs
from datetime import datetime
import os
import random

class PinduoduoCrawler:
    """拼多多商品销量爬取器"""
    
    def __init__(self, cookies=None):
        """
        初始化爬虫
        
        Args:
            cookies (str): 拼多多登录cookies字符串
        """
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'DNT': '1',
        }
        
        # Cookie管理相关
        self.cookies_file_path = None
        self.cookies_last_refresh = None
        self.failed_requests = 0  # 连续失败次数
        self.max_failed_requests = 3  # 最大连续失败次数，超过后尝试刷新cookies
        
        # 随机User-Agent池，模拟真实用户
        self.user_agents = [
            'Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 15_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.1 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_8 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 15_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.2 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Mobile/15E148 Safari/604.1',
        ]
        
        if cookies:
            self.set_cookies(cookies)
    
    def set_cookies(self, cookies_str):
        """
        设置cookies
        
        Args:
            cookies_str (str): cookies字符串，格式如 'key1=value1; key2=value2'
        """
        cookies_dict = {}
        for cookie in cookies_str.split(';'):
            if '=' in cookie:
                key, value = cookie.strip().split('=', 1)
                cookies_dict[key] = value
        
        self.session.cookies.update(cookies_dict)
    
    def extract_goods_id(self, url):
        """
        从URL中提取商品ID
        
        Args:
            url (str): 拼多多商品链接
            
        Returns:
            str: 商品ID
        """
        try:
            # 解析URL参数
            parsed_url = urlparse(url)
            query_params = parse_qs(parsed_url.query)
            
            if 'goods_id' in query_params:
                return query_params['goods_id'][0]
            
            # 如果URL中没有goods_id参数，尝试从路径中提取
            path_parts = parsed_url.path.split('/')
            for part in path_parts:
                if part.isdigit() and len(part) > 10:
                    return part
                    
            return None
        except Exception as e:
            print(f"提取商品ID失败: {e}")
            return None
    
    def get_goods_info(self, goods_id_or_url):
        """
        获取商品信息和销量
        
        Args:
            goods_id_or_url (str): 商品ID或完整URL
            
        Returns:
            dict: 商品信息字典
        """
        # 判断输入是URL还是商品ID
        if goods_id_or_url.startswith('http'):
            goods_id = self.extract_goods_id(goods_id_or_url)
            url = goods_id_or_url
        else:
            goods_id = goods_id_or_url
            url = f"https://mobile.yangkeduo.com/goods.html?goods_id={goods_id}"
        
        if not goods_id:
            error_msg = "无法提取商品ID"
            return {
                "goods_id": goods_id_or_url,
                "url": goods_id_or_url if goods_id_or_url.startswith('http') else '',
                "crawl_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "status": "失败",
                "error_msg": error_msg,
                "error": error_msg
            }
        
        try:
            print(f"正在爬取商品ID: {goods_id}")
            
            # 使用随机化的请求头
            random_headers = self.get_random_headers()
            
            # 发送请求
            response = self.session.get(url, headers=random_headers, timeout=30)
            response.raise_for_status()
            
            # 检查是否获取到有效数据
            is_valid_data = self.validate_response_data(response, goods_id)
            
            if not is_valid_data:
                self.failed_requests += 1
                print(f"⚠️  未获取到有效商品数据，连续失败次数: {self.failed_requests}")
                
                # 如果连续失败太多次，尝试刷新cookies
                if self.failed_requests >= self.max_failed_requests:
                    print("🔄 连续失败次数过多，尝试刷新cookies...")
                    if self.auto_refresh_cookies_if_needed():
                        # 刷新成功，重新尝试
                        print("🔄 刷新成功，重新尝试获取数据...")
                        response = self.session.get(url, headers=self.headers, timeout=30)
                        response.raise_for_status()
                        is_valid_data = self.validate_response_data(response, goods_id)
                    else:
                        # 刷新失败，显示提示
                        self.prompt_cookies_refresh()
                        # 返回失败状态但继续处理
            else:
                # 成功获取数据，重置失败计数
                self.failed_requests = 0
            
            # 解析销量信息
            sales_info = self.parse_sales_info(response.text)
            
            # 解析商品基本信息
            goods_info = self.parse_goods_info(response.text)
            
            result = {
                'goods_id': goods_id,
                'url': url,
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'status': '成功',
                'error_msg': '',
                **sales_info,
                **goods_info
            }
            
            # 打印结果到控制台
            self.print_goods_result(result)
            
            return result
            
        except requests.RequestException as e:
            error_msg = f"网络请求失败: {e}"
            return {
                "goods_id": goods_id,
                "url": url if 'url' in locals() else '',
                "crawl_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "status": "失败",
                "error_msg": error_msg,
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"解析失败: {e}"
            return {
                "goods_id": goods_id,
                "url": url if 'url' in locals() else '',
                "crawl_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "status": "失败",
                "error_msg": error_msg,
                "error": error_msg
            }
    
    def parse_sales_info(self, html_content):
        """
        解析销量信息
        
        Args:
            html_content (str): 网页HTML内容
            
        Returns:
            dict: 销量信息
        """
        sales_info = {}
        
        # 定义各种量词单位
        units = r'(件|盒|瓶|箱|包|袋|个|只|支|本|台|套|对|双|块|粒|元)'
        
        # 匹配各种销量表述（按优先级排序）
        patterns = [
            # 带"万+"的大数值表述（优先级最高）
            (rf'总售([\d\.]+)万\+{units}', '总售数量'),
            (rf'已抢([\d\.]+)万\+{units}', '已抢数量'),
            (rf'已拼([\d\.]+)万\+{units}', '已拼数量'),
            (rf'已售([\d\.]+)万\+{units}', '已售数量'),
            (rf'已卖([\d\.]+)万\+{units}', '已卖数量'),
            (rf'销量([\d\.]+)万\+{units}', '销量'),
            (rf'月销([\d\.]+)万\+{units}', '月销量'),
            
            # 不带量词的"万+"表述
            (r'总售([\d\.]+)万\+', '总售数量'),
            (r'已抢([\d\.]+)万\+', '已抢数量'),
            (r'已拼([\d\.]+)万\+', '已拼数量'),
            (r'已售([\d\.]+)万\+', '已售数量'),
            (r'已卖([\d\.]+)万\+', '已卖数量'),
            (r'销量([\d\.]+)万\+', '销量'),
            (r'月销([\d\.]+)万\+', '月销量'),
            
            # 常见的销量表述（带量词）
            (rf'总售(\d+){units}', '总售数量'),
            (rf'已抢(\d+){units}', '已抢数量'),
            (rf'已拼(\d+){units}', '已拼数量'),
            (rf'已售(\d+){units}', '已售数量'),
            (rf'已卖(\d+){units}', '已卖数量'),
            (rf'已购(\d+){units}', '已购数量'),
            (rf'销量(\d+){units}', '销量'),
            (rf'月销(\d+){units}', '月销量'),
            (rf'天销(\d+){units}', '天销量'),
            
            # 不带量词的表述（兼容旧版本）
            (r'总售(\d+)', '总售数量'),
            (r'已抢(\d+)', '已抢数量'),
            (r'已拼(\d+)', '已拼数量'),
            (r'已售(\d+)', '已售数量'),
            (r'已卖(\d+)', '已卖数量'),
            (r'已购(\d+)', '已购数量'),
            (r'销量(\d+)', '销量'),
            (r'月销(\d+)', '月销量'),
            (r'天销(\d+)', '天销量'),
            
            # 其他表述方式
            (r'(\d+)人已购买', '购买人数'),
            (r'(\d+)人已抢', '抢购人数'),
            (r'(\d+)人已拼', '拼团人数'),
            (r'成交(\d+)', '成交数量'),
            (r'已参团(\d+)人', '参团人数'),
        ]
        
        # 逐个尝试匹配模式，找到第一个匹配的就停止
        for pattern, field_name in patterns:
            matches = re.findall(pattern, html_content)
            if matches:
                try:
                    # 处理匹配结果
                    if isinstance(matches[0], tuple):
                        # 对于带量词的模式，取数字部分
                        sales_text = matches[0][0]
                        unit = matches[0][1] if len(matches[0]) > 1 else '件'
                    else:
                        # 对于不带量词的模式
                        sales_text = matches[0]
                        unit = '件'  # 默认单位
                    
                    # 处理"万+"格式
                    if '万' in pattern:  # 如果模式包含"万"
                        # 将万为单位的数字转换为实际数量
                        try:
                            wan_value = float(sales_text)
                            sales_count = int(wan_value * 10000)  # 转换为实际数量
                            sales_info[field_name] = sales_count
                            sales_info[field_name + '_单位'] = unit
                            sales_info[field_name + '_原始值'] = f'{sales_text}万+{unit}'
                            
                            print(f"找到销量信息：{field_name} = {sales_count:,} {unit} （原文：{sales_text}万+{unit}）")
                            
                        except ValueError:
                            print(f"解析万+格式失败: {sales_text}")
                            continue
                    else:
                        # 常规数字处理
                        sales_count = int(sales_text)
                        sales_info[field_name] = sales_count
                        if isinstance(matches[0], tuple) and len(matches[0]) > 1:
                            sales_info[field_name + '_单位'] = unit
                        
                        print(f"找到销量信息：{field_name} = {sales_count:,} {unit}")
                    
                    # 记录找到的原始文本作为参考
                    original_match = re.search(pattern, html_content)
                    if original_match:
                        sales_info['销量原文'] = original_match.group(0)
                    
                    break
                    
                except (ValueError, IndexError) as e:
                    print(f"解析销量数据失败: {e}")
                    continue
        
        # 如果没有找到销量信息，设置默认值
        if not sales_info:
            sales_info['销量状态'] = '暂无销量信息'
        
        return sales_info
    
    def parse_goods_info(self, html_content):
        """
        解析商品基本信息
        
        Args:
            html_content (str): 网页HTML内容
            
        Returns:
            dict: 商品基本信息
        """
        goods_info = {}
        
        try:
            # 优先从JSON数据中提取商品信息
            json_pattern = r'"goodsName":"([^"]*?)"'
            json_match = re.search(json_pattern, html_content)
            if json_match:
                goods_info['商品标题'] = json_match.group(1)
            else:
                # 备用：提取页面标题
                title_pattern = r'<title[^>]*>(.*?)</title>'
                title_match = re.search(title_pattern, html_content, re.IGNORECASE | re.DOTALL)
                if title_match:
                    title = title_match.group(1).strip()
                    # 清理标题，移除"拼多多"等平台信息
                    title = title.replace('拼多多', '').replace('_', '').strip()
                    if title:
                        goods_info['商品标题'] = title
            
            # 提取价格信息（优先从JSON数据）
            price_patterns = [
                r'"normalPrice":"(\d+(?:\.\d+)?)"',  # 正常价格
                r'"groupPrice":"(\d+(?:\.\d+)?)"',   # 团购价格
                r'"price":"(\d+(?:\.\d+)?)"',        # 通用价格
                r'¥(\d+\.?\d*)',                       # HTML中的价格
            ]
            
            for pattern in price_patterns:
                price_matches = re.findall(pattern, html_content)
                if price_matches:
                    try:
                        # 获取所有价格中的最小非零价格
                        prices = [float(p) for p in price_matches if float(p) > 0]
                        if prices:
                            goods_info['商品价格'] = min(prices)
                            break
                    except ValueError:
                        continue
            
            # 提取店铺信息（从JSON数据）
            shop_patterns = [
                r'"mall_name":"([^"]*?)"',
                r'"mallName":"([^"]*?)"',
            ]
            
            for pattern in shop_patterns:
                shop_match = re.search(pattern, html_content)
                if shop_match:
                    shop_name = shop_match.group(1).strip()
                    if shop_name and shop_name != "":
                        goods_info['店铺名称'] = shop_name
                        break
            
            # 如果没有获取到店铺信息，设置默认值
            if '店铺名称' not in goods_info:
                goods_info['店铺名称'] = '未获取到店铺信息'
                    
        except Exception as e:
            print(f"解析商品信息时出错: {e}")
        
        return goods_info
    
    def load_cookies_from_file(self, file_path):
        """
        从文件中加载cookies
        
        Args:
            file_path (str): cookies文件路径
            
        Returns:
            str: cookies字符串，如果加载失败返回None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                cookies_content = ""
                for line in f:
                    line = line.strip()
                    # 跳过空行和注释行
                    if line and not line.startswith('#'):
                        cookies_content += line + " "
                
                cookies_content = cookies_content.strip()
                if cookies_content:
                    print(f"成功从文件 {file_path} 加载cookies")
                    self.cookies_file_path = file_path  # 记住文件路径以便后续刷新
                    self.cookies_last_refresh = datetime.now()
                    return cookies_content
                else:
                    print(f"警告：文件 {file_path} 中没有找到有效的cookies")
                    return None
                    
        except FileNotFoundError:
            print(f"警告：cookies文件 {file_path} 不存在")
            return None
        except Exception as e:
            print(f"读取cookies文件失败: {e}")
            return None
    
    def check_cookies_validity(self, test_goods_id="693543420673"):
        """
        检查cookies是否有效
        
        Args:
            test_goods_id (str): 用于测试的商品ID
            
        Returns:
            bool: cookies是否有效
        """
        try:
            test_url = f"https://mobile.yangkeduo.com/goods.html?goods_id={test_goods_id}"
            random_headers = self.get_random_headers()
            response = self.session.get(test_url, headers=random_headers, timeout=15)
            
            # 检查HTTP状态码
            if response.status_code != 200:
                print(f"⚠️  HTTP状态码异常: {response.status_code}")
                return False
            
            # 检查是否被重定向到登录页面
            if "login" in response.url.lower() or "登录" in response.text:
                print("⚠️  被重定向到登录页面")
                return False
            
            # 检查是否包含验证码或反爬信息
            if any(keyword in response.text.lower() for keyword in ["验证码", "captcha", "robot", "禁止访问", "access denied"]):
                print("⚠️  检测到反爬机制或验证码")
                return False
            
            # 检查是否能获取到有效的商品数据
            has_goods_data = False
            
            # 检查JSON数据中是否包含商品信息
            if "goodsName" in response.text and "goodsID" in response.text:
                # 进一步检查是否有实际的商品名称
                import re
                goods_name_match = re.search(r'"goodsName":"([^"]+)"', response.text)
                if goods_name_match and goods_name_match.group(1).strip():
                    goods_name = goods_name_match.group(1)
                    # 检查商品名称是否有意义（不是空或默认值）
                    if len(goods_name) > 3 and goods_name != "拼多多":
                        has_goods_data = True
                        print(f"✅ 检测到有效商品数据: {goods_name[:30]}...")
            
            # 如果没有找到JSON数据，检查HTML中是否有商品信息
            if not has_goods_data:
                if "商品" in response.text and ("价格" in response.text or "元" in response.text):
                    has_goods_data = True
                    print("✅ 检测到HTML中有商品信息")
            
            if not has_goods_data:
                print(f"⚠️  未检测到有效的商品数据，可能被限制访问")
                print(f"⚠️  页面内容长度: {len(response.text)} 字符")
                # 记录部分页面内容作为诊断信息
                content_sample = response.text[:500].replace('\n', ' ').replace('\r', ' ')
                print(f"⚠️  页面内容示例: {content_sample}...")
                return False
            
            return True
            
        except Exception as e:
            print(f"检查cookies有效性时出错: {e}")
            return False
    
    def prompt_cookies_refresh(self):
        """
        提示cookies失效，需要刷新
        """
        print("\n" + "="*60)
        print("🚨 Cookies失效提示")
        print("="*60)
        print("🔴 检测到您的cookies可能已失效，无法获取商品数据")
        print("\n📝 可能的原因：")
        print("   1. Cookie自然过期")
        print("   2. 频繁访问触发安全机制")
        print("   3. 在其他地方登录导致session失效")
        print("   4. 反爬虫机制检测到自动化访问")
        print("\n🛠️  解决方案：")
        print("   1. 使用浏览器重新登录拼多多")
        print("   2. 获取新的cookies并更新cookies.txt文件")
        print("   3. 稍后再试（避免频繁访问）")
        print("\n📚 获取新cookies的步骤：")
        print("   1. 打开浏览器，访问 mobile.yangkeduo.com")
        print("   2. 登录您的账号")
        print("   3. 按F12打开开发者工具")
        print("   4. 切换到Network标签页")
        print("   5. 刷新页面或点击任意商品")
        print("   6. 找到任意一个请求，复制Cookie值")
        print("   7. 更新cookies.txt文件")
        print("="*60)
        return False
    
    def auto_refresh_cookies_if_needed(self):
        """
        如果需要，自动刷新cookies
        
        Returns:
            bool: 是否成功刷新
        """
        if not self.cookies_file_path:
            return False
            
        # 尝试重新加载cookies文件
        new_cookies = self.load_cookies_from_file(self.cookies_file_path)
        if new_cookies:
            self.set_cookies(new_cookies)
            self.failed_requests = 0  # 重置失败计数
            
            # 检查新cookies是否有效
            if self.check_cookies_validity():
                print("✅ 成功刷新cookies！")
                return True
            else:
                print("❌ 刷新后的cookies仍然无效")
                return False
        else:
            return False
    
    def validate_response_data(self, response, goods_id):
        """
        验证响应数据的有效性
        
        Args:
            response: HTTP响应对象
            goods_id: 商品ID
            
        Returns:
            bool: 数据是否有效
        """
        try:
            # 检查HTTP状态码
            if response.status_code != 200:
                print(f"⚠️  HTTP状态码异常: {response.status_code}")
                return False
            
            # 检查是否被重定向
            if "login" in response.url.lower():
                print(f"⚠️  被重定向到登录页面")
                return False
            
            # 检查反爬机制
            suspicious_content = ["验证码", "captcha", "robot", "禁止访问", "access denied", "访问被拒绝"]
            if any(keyword in response.text.lower() for keyword in suspicious_content):
                print(f"⚠️  检测到反爬机制或限制")
                return False
            
            # 检查是否包含有效的商品数据
            import re
            
            # 方法1：检查JSON中的goodsName
            goods_name_pattern = r'"goodsName":"([^"]+)"'
            goods_name_match = re.search(goods_name_pattern, response.text)
            
            if goods_name_match:
                goods_name = goods_name_match.group(1).strip()
                # 检查商品名称是否有意义
                if goods_name and len(goods_name) > 3 and goods_name not in ["拼多多", "PDD", "null", "undefined"]:
                    print(f"✅ 检测到有效商品名称: {goods_name[:30]}...")
                    return True
            
            # 方法2：检查是否包含goodsID匹配
            goods_id_pattern = rf'"goodsID":{goods_id}[,}}]'
            if re.search(goods_id_pattern, response.text):
                print(f"✅ 检测到匹配的商品ID")
                return True
            
            # 方法3：检查HTML中是否有商品相关内容
            if all(keyword in response.text for keyword in ["商品", "价格"]) or "元" in response.text:
                # 进一步检查是否为空页面或错误页面
                if len(response.text) > 5000:  # 正常商品页面应该有一定长度
                    print(f"✅ 检测到HTML中有商品相关内容")
                    return True
            
            # 所有检查都失败
            print(f"⚠️  未检测到有效商品数据")
            print(f"⚠️  页面内容长度: {len(response.text)} 字符")
            
            # 显示部分页面内容作为诊断信息
            content_sample = response.text[:300].replace('\n', ' ').replace('\r', ' ')
            print(f"⚠️  页面内容示例: {content_sample}...")
            
            return False
            
        except Exception as e:
            print(f"验证响应数据时出错: {e}")
            return False
    
    def get_random_headers(self):
        """
        获取随机请求头，模拟真实用户行为
        
        Returns:
            dict: 随机化的请求头
        """
        headers = self.headers.copy()
        # 随机更换User-Agent
        headers['User-Agent'] = random.choice(self.user_agents)
        
        # 随机添加一些可选的请求头
        if random.random() > 0.5:
            headers['Sec-Ch-Ua'] = '"Not A;Brand";v="99", "Chromium";v="99"'
            headers['Sec-Ch-Ua-Mobile'] = '?1'
            headers['Sec-Ch-Ua-Platform'] = '"iOS"'
        
        return headers
    
    def random_delay(self, base_delay):
        """
        随机延时，模拟真实用户的不规则行为
        
        Args:
            base_delay (int): 基础延时秒数
        """
        # 在基础延时的基础上加上20%-50%的随机变化
        random_factor = 1 + random.uniform(0.2, 0.5)
        actual_delay = base_delay * random_factor
        
        print(f"⏳ 随机延时: {actual_delay:.1f}秒")
        time.sleep(actual_delay)
    
    def read_goods_ids_from_file(self, file_path):
        """
        从文件中读取商品ID列表
        
        Args:
            file_path (str): 商品ID文件路径，每行一个商品ID
            
        Returns:
            list: 商品ID列表
        """
        goods_ids = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    # 跳过空行和注释行
                    if line and not line.startswith('#'):
                        goods_ids.append(line)
            
            print(f"从文件 {file_path} 中读取到 {len(goods_ids)} 个商品ID")
            return goods_ids
            
        except FileNotFoundError:
            print(f"错误：文件 {file_path} 不存在")
            return []
        except Exception as e:
            print(f"读取文件失败: {e}")
            return []
    
    def crawl_goods_from_file(self, file_path, output_file=None, delay=2):
        """
        从文件读取商品ID并批量爬取
        
        Args:
            file_path (str): 商品ID文件路径
            output_file (str): 输出文件路径，支持csv和xlsx格式
            delay (int): 请求间隔秒数，避免被封IP
            
        Returns:
            pd.DataFrame: 爬取结果数据框
        """
        # 读取商品ID列表
        goods_ids = self.read_goods_ids_from_file(file_path)
        
        if not goods_ids:
            print("没有读取到任何商品ID，请检查文件内容")
            return pd.DataFrame()
        
        # 批量爬取
        return self.crawl_multiple_goods(goods_ids, output_file, delay)
    
    def print_goods_result(self, result):
        """
        打印商品信息到控制台
        
        Args:
            result (dict): 商品信息字典
        """
        if 'error' in result:
            print(f"\n❌ 爆取失败: {result['error']}")
            return
        
        print("\n" + "=" * 60)
        print("📊 商品信息爆取结果")
        print("=" * 60)
        
        # 商品基本信息
        print(f"🏷️  商品ID：{result.get('goods_id', '未知')}") 
        print(f"📝 商品标题：{result.get('商品标题', '未获取')}") 
        print(f"💰 商品价格：￥{result.get('商品价格', '未知')}") 
        print(f"🏦 店铺名称：{result.get('店铺名称', '未获取')}") 
        
        # 销量信息（按优先级显示）
        sales_fields = [
            ('已抢数量', '🔥 已抢数量'),
            ('已拼数量', '📊 已拼数量'),
            ('已售数量', '📊 已售数量'),
            ('已卖数量', '📊 已卖数量'),
            ('已购数量', '📊 已购数量'),
            ('购买人数', '👥 购买人数'),
            ('抢购人数', '👥 抢购人数'),
            ('拼团人数', '👥 拼团人数'),
            ('成交数量', '📊 成交数量'),
            ('参团人数', '👥 参团人数'),
            ('销量', '📊 销量'),
            ('月销量', '📅 月销量'),
            ('天销量', '📅 天销量'),
        ]
        
        sales_found = False
        for field, label in sales_fields:
            if field in result:
                # 检查是否有对应的单位字段
                unit_field = field + '_单位'
                unit = result.get(unit_field, '件')  # 默认单位为“件”
                print(f"{label}：{result[field]}{unit}")
                sales_found = True
                break
        
        # 显示销量原文（如果有）
        if '销量原文' in result:
            print(f"📝 销量原文：{result['销量原文']}")
            sales_found = True
        
        if not sales_found and '销量状态' in result:
            print(f"⚠️  {result['销量状态']}")
        
        # 显示爆取时间
        print(f"🕰️  爆取时间：{result.get('crawl_time', '')}") 
        print(f"🔗 商品链接：{result.get('url', '')[:80]}...") 
        print("=" * 60)
    
    def print_batch_summary(self, results, df):
        """
        打印批量爆取汇总统计
        
        Args:
            results (list): 爆取结果列表
            df (pd.DataFrame): 结果数据框
        """
        print("\n" + "=" * 60)
        print("🏆 批量爆取完成 - 汇总统计")
        print("=" * 60)
        
        total_count = len(results)
        success_count = len([r for r in results if 'error' not in r])
        error_count = len([r for r in results if 'error' in r])
        
        print(f"📊 总共爆取：{total_count} 个商品")
        print(f"✅ 成功：{success_count} 个")
        print(f"❌ 失败：{error_count} 个")
        print(f"🎯 成功率：{success_count/total_count*100:.1f}%")
        
        if success_count > 0:
            # 统计成功的商品信息
            success_results = [r for r in results if 'error' not in r]
            
            # 价格统计
            prices = [r.get('商品价格') for r in success_results if r.get('商品价格')]
            if prices:
                print(f"\n💰 价格统计：")
                print(f"   最高价格：￥{max(prices):.2f}")
                print(f"   最低价格：￥{min(prices):.2f}")
                print(f"   平均价格：￥{sum(prices)/len(prices):.2f}")
            
            # 销量统计（适配新的字段结构）
            sales_stats = []
            sales_field_names = ['已抢数量', '已拼数量', '已售数量', '已卖数量', 
                              '已购数量', '购买人数', '抢购人数', '拼团人数', 
                              '成交数量', '参团人数', '销量', '月销量', '天销量']
            
            for field in sales_field_names:
                sales_values = [r.get(field) for r in success_results if r.get(field)]
                if sales_values:
                    # 获取对应的单位信息
                    unit_values = []
                    for r in success_results:
                        if field in r:
                            unit_field = field + '_单位'
                            unit = r.get(unit_field, '件')
                            unit_values.append(unit)
                    
                    # 使用最常见的单位
                    common_unit = max(set(unit_values), key=unit_values.count) if unit_values else '件'
                    sales_stats.append((field, sales_values, common_unit))
            
            if sales_stats:
                print(f"\n🔥 销量统计：")
                for field_name, values, unit in sales_stats:
                    print(f"   {field_name}：最高{max(values)}{unit}，最低{min(values)}{unit}，平均{sum(values)/len(values):.0f}{unit}")
        
        if error_count > 0:
            print(f"\n⚠️  失败的商品：")
            for i, result in enumerate(results):
                if 'error' in result:
                    goods_id = result.get('goods_id', f'第{i+1}个商品')
                    print(f"   {goods_id}: {result['error']}")
        
        print("=" * 60)
    
    def crawl_multiple_goods(self, goods_list, output_file=None, delay=2):
        """
        批量爬取多个商品的信息
        
        Args:
            goods_list (list): 商品ID或URL列表
            output_file (str): 输出文件路径，支持csv和xlsx格式
            delay (int): 请求间隔秒数，避免被封IP
            
        Returns:
            pd.DataFrame: 爬取结果数据框
        """
        results = []
        
        print(f"\n🚀 开始批量爆取 {len(goods_list)} 个商品...")
        print(f"⏱️  请求间隔：{delay}秒")
        print("-" * 60)
        
        for i, goods in enumerate(goods_list, 1):
            print(f"\n🔍 正在爆取第 {i}/{len(goods_list)} 个商品...")
            
            # 爆取单个商品信息
            result = self.get_goods_info(goods)
            results.append(result)
            
            # 随机延时避免被封IP
            if i < len(goods_list):
                self.random_delay(delay)
        
        # 转换为DataFrame
        df = pd.DataFrame(results)
        
        # 显示爬取汇总统计
        self.print_batch_summary(results, df)
        
        # 保存结果
        if output_file:
            self.save_results(df, output_file)
        
        return df
    
    def save_results(self, df, output_file):
        """
        保存爬取结果到文件
        
        Args:
            df (pd.DataFrame): 结果数据框
            output_file (str): 输出文件路径
        """
        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(output_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # 调整列的顺序，将重要字段放在前面
            preferred_columns = [
                'goods_id', 'status', 'error_msg', '商品标题', '商品价格', 
                '店铺名称', '已抢数量', '已拼数量', '已售数量', '已卖数量',
                '已购数量', '购买人数', '抢购人数', '拼团人数', 
                '成交数量', '参团人数', '销量', '月销量', '天销量',
                '销量原文', '销量状态', 'url', 'crawl_time'
            ]
            
            # 重新排列列
            existing_columns = [col for col in preferred_columns if col in df.columns]
            other_columns = [col for col in df.columns if col not in preferred_columns]
            new_column_order = existing_columns + other_columns
            
            df_reordered = df[new_column_order]
            
            # 根据文件扩展名选择保存格式
            if output_file.endswith('.xlsx'):
                df_reordered.to_excel(output_file, index=False, engine='openpyxl')
            elif output_file.endswith('.csv'):
                df_reordered.to_csv(output_file, index=False, encoding='utf-8-sig')
            else:
                # 默认保存为Excel格式
                output_file = output_file + '.xlsx'
                df_reordered.to_excel(output_file, index=False, engine='openpyxl')
            
            print(f"结果已保存到: {output_file}")
            
        except Exception as e:
            print(f"保存文件失败: {e}")


def main():
    """主函数 - 使用示例"""
    
    # 你的cookies（请替换为实际的cookies）
    cookies = """api_uid=CkqcxGcXkoZxkQBU+4p5Ag==; _nano_fp=Xpmxlpdbl09Jn5Tono_Rh0rWGj4YfS_V4Yv0lgHD; webp=1; dilx=LH2iLHVHRTXrJ5Am1m5Al; HMACCOUNT=94E028F8E0DC060F; Hm_lvt_22dcca54cb06a1cc3a795677155c38fb=1729654288; Hm_lpvt_22dcca54cb06a1cc3a795677155c38fb=1729659359; jrpl=KLkN1tk1uVITQgleMLkVbd8FUSK5qrrY; njrpl=KLkN1tk1uVITQgleMLkVbd8FUSK5qrrY; Hm_lvt_5d9f09afca5675c534c22d2c685e1128=1736158314; Hm_lpvt_5d9f09afca5675c534c22d2c685e1128=1736167607; __itrace_wid=2a6e55f1-bb85-4f9a-2f95-15e68bfa19ca; Hm_lvt_55b6f6890a6937842cef785d95ea99d7=1753519564; Hm_lvt_ed0a6497a1fdcdb3cdca291a7692408d=1753519564; Hm_lvt_04ae0b09de3ba69ffa33ea12eb977178=1753519564; PDDAccessToken=FMAFEDSJMXGG735BMMWBZDFOIXNYM2Z457BOZGATLHOGXEW3KWZA1212622; pdd_user_id=9592085798; pdd_user_uin=GJLCSVLQNIY3GHNTSRICMQE3VU_GEXDA; Hm_lpvt_55b6f6890a6937842cef785d95ea99d7=1755849660; Hm_lpvt_ed0a6497a1fdcdb3cdca291a7692408d=1755849660; Hm_lpvt_04ae0b09de3ba69ffa33ea12eb977178=1755849660; pdd_vds=gapwqOrQrahaCNpGpoToeLYbfEhbYEYocIunYnDEqncmhGCLuyDivbrOvypn"""
    
    # 创建爬虫实例
    crawler = PinduoduoCrawler(cookies=cookies)
    
    # 示例1: 爬取单个商品
    print("=" * 50)
    print("示例1: 爬取单个商品")
    print("=" * 50)
    
    test_url = "https://mobile.yangkeduo.com/goods.html?goods_id=693543420673&_oc_pid=25191490_272691880&duoduo_type=2"
    result = crawler.get_goods_info(test_url)
    # 结果已经在get_goods_info中打印了
    
    # 示例2: 批量爬取多个商品
    print("\n" + "=" * 50)
    print("示例2: 批量爬取多个商品")
    print("=" * 50)
    
    goods_list = [
        "693543420673",  # 商品ID
        test_url,        # 完整URL
        # 可以添加更多商品ID或URL
    ]
    
    # 批量爆取并保存到output目录
    output_file = "output/拼多多商品销量数据.xlsx"
    df = crawler.crawl_multiple_goods(goods_list, output_file=output_file, delay=3)
    # 汇总统计已经在crawl_multiple_goods中显示了


if __name__ == "__main__":
    main()