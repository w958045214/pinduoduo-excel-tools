#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cookies有效性检测工具
快速检测cookies.txt文件中的cookies是否有效
"""

import sys
import os

# 添加当前目录到path，以便导入拼多多销量爬取器
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from 拼多多销量爬取器 import PinduoduoCrawler

def test_cookies():
    """测试cookies有效性"""
    print("=" * 60)
    print("🔍 Cookies有效性检测工具")
    print("=" * 60)
    
    cookies_file = "cookies.txt"
    
    # 检查cookies文件是否存在
    if not os.path.exists(cookies_file):
        print(f"❌ 错误：找不到 {cookies_file} 文件")
        print(f"📋 请先创建 {cookies_file} 文件并填入您的登录cookies")
        return False
    
    # 创建爬虫实例
    crawler = PinduoduoCrawler()
    
    # 加载cookies
    print(f"📁 正在加载 {cookies_file}...")
    cookies = crawler.load_cookies_from_file(cookies_file)
    
    if not cookies:
        print("❌ 无法从文件中读取到有效的cookies")
        print("💡 请检查cookies.txt文件内容是否正确")
        return False
    
    # 设置cookies
    crawler.set_cookies(cookies)
    
    # 测试cookies有效性
    print("🔍 正在测试cookies有效性...")
    print("📱 访问测试商品页面...")
    
    is_valid = crawler.check_cookies_validity()
    
    print("\n" + "=" * 60)
    if is_valid:
        print("✅ Cookies有效性检测结果：有效")
        print("🎉 您的cookies工作正常，可以正常获取商品数据")
        print("💡 建议：")
        print("   - 定期更新cookies以保持最佳效果")
        print("   - 避免过于频繁的请求")
        print("   - 不要在多个地方同时使用同一账号")
    else:
        print("❌ Cookies有效性检测结果：无效")
        print("🔴 您的cookies可能已失效，无法获取商品数据")
        print("\n🛠️  解决方案：")
        print("1. 使用浏览器重新登录拼多多")
        print("2. 获取新的cookies并更新cookies.txt文件")
        print("3. 确保在获取cookies时已完全登录")
        print("\n📚 获取新cookies的步骤：")
        print("1. 打开浏览器访问 mobile.yangkeduo.com")
        print("2. 登录您的拼多多账号")
        print("3. 按F12打开开发者工具")
        print("4. 切换到Network标签页")
        print("5. 刷新页面或点击任意商品")
        print("6. 找到任意一个请求，复制Cookie值")
        print("7. 更新cookies.txt文件")
    
    print("=" * 60)
    return is_valid

def main():
    """主函数"""
    try:
        result = test_cookies()
        
        # 根据结果设置退出代码
        if result:
            print("\n🎯 测试完成：cookies有效")
            sys.exit(0)
        else:
            print("\n⚠️  测试完成：cookies无效，需要更新")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ 测试过程中出现错误：{e}")
        print("💡 请检查网络连接和文件权限")
        sys.exit(2)

if __name__ == "__main__":
    main()