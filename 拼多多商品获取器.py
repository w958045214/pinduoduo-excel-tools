#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
拼多多商品获取器 - 主程序
简单易用的拼多多商品信息批量获取工具
支持万+格式销量解析，智能cookies管理，防封策略

⚙️  快速设置区域（可直接修改）
----------------------------------------
🕰️ 访问间隔设置：
DELAY_SECONDS = 1    # 访问间隔（秒）
                      # 1 = 每秒1个商品（快速）
                      # 3 = 每3秒1个商品（中等）
                      # 8 = 每8秒1个商品（安全）
                      
🔒 防封建议：
# 1-2秒：高速模式，可能有被限制风险
# 3-5秒：平衡模式，推荐日常使用
# 8-10秒：安全模式，适合大量数据
----------------------------------------
"""

# ⚙️  全局配置 - 您可以直接修改这里
DELAY_SECONDS = 1  # 访问间隔（秒）- 可直接修改这个数字！

import os
import sys
import time
import random
from datetime import datetime
from 拼多多销量爬取器 import PinduoduoCrawler

class MainCrawler:
    """主获取器类"""
    
    def __init__(self):
        """初始化主获取器"""
        self.crawler = PinduoduoCrawler()
        self.config = {
            'goodsid_file': 'goodsid.txt',
            'cookies_file': 'cookies.txt', 
            'output_dir': 'output',
            'delay': DELAY_SECONDS,  # 使用全局配置的延时
            'max_retries': 3
        }
    
    def show_banner(self):
        """显示程序横幅"""
        print("=" * 70)
        print("🛒 拼多多商品获取器 v2.1")
        print("=" * 70)
        print("🎯 功能特点：")
        print("   ✅ 支持万+格式销量解析（如：总售68.5万+件）")
        print("   ✅ 智能cookies管理和失效检测")
        print(f"   ✅ {self.config['delay']}秒访问间隔（可在文件顶部修改DELAY_SECONDS）")
        print("   ✅ 自动保存Excel格式结果")
        print("   ✅ 完整的错误处理和重试机制")
        
        # 显示速度提示
        if self.config['delay'] <= 2:
            print("🚀 当前为高速模式，请注意账号安全")
        elif self.config['delay'] <= 5:
            print("⚖️  当前为平衡模式，推荐日常使用")
        else:
            print("🔒 当前为安全模式，适合大量数据")
            
        print("=" * 70)
    
    def check_environment(self):
        """检查运行环境"""
        print("🔍 检查运行环境...")
        
        # 检查必需文件
        required_files = [
            (self.config['goodsid_file'], "商品ID文件"),
            (self.config['cookies_file'], "Cookies配置文件")
        ]
        
        missing_files = []
        for file_path, file_desc in required_files:
            if not os.path.exists(file_path):
                missing_files.append((file_path, file_desc))
        
        if missing_files:
            print("❌ 缺少必需文件：")
            for file_path, file_desc in missing_files:
                print(f"   📄 {file_path} - {file_desc}")
            
            print("\n💡 解决方案：")
            if any(f[0] == self.config['goodsid_file'] for f in missing_files):
                print(f"   1. 创建 {self.config['goodsid_file']} 文件，每行填写一个商品ID")
                print("      示例内容：")
                print("      799860432853")
                print("      799860112636")
            
            if any(f[0] == self.config['cookies_file'] for f in missing_files):
                print(f"   2. 创建 {self.config['cookies_file']} 文件，填入登录cookies")
                print("      示例内容：")
                print("      api_uid=123456; _nano_fp=XpmkPz; _bee=12345678")
            
            return False
        
        # 确保输出目录存在
        os.makedirs(self.config['output_dir'], exist_ok=True)
        
        print("✅ 环境检查通过")
        return True
    
    def load_cookies(self):
        """加载cookies"""
        print("🍪 加载cookies配置...")
        
        cookies = self.crawler.load_cookies_from_file(self.config['cookies_file'])
        if not cookies:
            print("❌ Cookies加载失败")
            return False
        
        self.crawler.set_cookies(cookies)
        
        # 检查cookies有效性
        print("🔍 检查cookies有效性...")
        if self.crawler.check_cookies_validity():
            print("✅ Cookies有效，可以正常获取数据")
            return True
        else:
            print("⚠️  Cookies可能已失效，但将继续尝试获取")
            print("💡 建议：更新cookies.txt文件中的cookies")
            return True  # 即使cookies失效也继续运行，让用户看到具体错误
    
    def load_goods_ids(self):
        """加载商品ID列表"""
        print(f"📋 读取商品ID文件: {self.config['goodsid_file']}")
        
        goods_ids = []
        try:
            with open(self.config['goodsid_file'], 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        goods_ids.append(line)
        except Exception as e:
            print(f"❌ 读取商品ID文件失败: {e}")
            return []
        
        if not goods_ids:
            print("❌ 没有找到有效的商品ID")
            print("💡 请在goodsid.txt文件中添加商品ID，每行一个")
            return []
        
        print(f"✅ 成功读取 {len(goods_ids)} 个商品ID")
        return goods_ids
    
    def run_batch_crawl(self, goods_ids):
        """运行批量获取"""
        # 生成输出文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(self.config['output_dir'], f"商品信息获取结果_{timestamp}.xlsx")
        
        print(f"\n🚀 开始批量获取...")
        print(f"📊 总商品数：{len(goods_ids)}")
        print(f"⏱️  请求间隔：{self.config['delay']}秒（防封策略）")
        print(f"📁 输出文件：{output_file}")
        print("-" * 70)
        
        # 使用核心爬虫进行批量获取
        try:
            df = self.crawler.crawl_goods_from_file(
                file_path=self.config['goodsid_file'],
                output_file=output_file,
                delay=self.config['delay']
            )
            
            return df, output_file
            
        except Exception as e:
            print(f"❌ 批量获取过程中出错: {e}")
            return None, output_file
    
    def show_summary(self, df, output_file):
        """显示汇总结果"""
        if df is None or df.empty:
            print("\n❌ 没有获取到任何数据")
            return
        
        print(f"\n" + "=" * 70)
        print("🏆 获取完成 - 结果汇总")
        print("=" * 70)
        
        total = len(df)
        success = len(df[df['status'] == '成功'])
        failed = total - success
        
        print(f"📊 总共处理：{total} 个商品")
        print(f"✅ 成功：{success} 个")
        print(f"❌ 失败：{failed} 个")
        print(f"🎯 成功率：{success/total*100:.1f}%")
        
        # 显示价格统计
        successful_df = df[df['status'] == '成功']
        if not successful_df.empty and '商品价格' in successful_df.columns:
            price_data = successful_df['商品价格'].dropna()
            if not price_data.empty:
                print(f"\n💰 价格统计：")
                print(f"   最高价格：￥{price_data.max():.2f}")
                print(f"   最低价格：￥{price_data.min():.2f}")
                print(f"   平均价格：￥{price_data.mean():.2f}")
        
        # 显示销量统计
        sales_fields = ['总售数量', '已抢数量', '已拼数量', '已售数量', '销量']
        for field in sales_fields:
            if field in successful_df.columns:
                sales_data = successful_df[field].dropna()
                if not sales_data.empty:
                    print(f"\n🔥 {field}统计：")
                    print(f"   最高：{sales_data.max():,}")
                    print(f"   最低：{sales_data.min():,}")
                    print(f"   平均：{sales_data.mean():.0f}")
                    break
        
        # 显示失败的商品
        if failed > 0:
            print(f"\n⚠️  失败的商品ID：")
            failed_df = df[df['status'] == '失败']
            for _, row in failed_df.head(5).iterrows():  # 只显示前5个
                print(f"   {row['goods_id']}: {row.get('error_msg', '未知错误')}")
            if failed > 5:
                print(f"   ... 还有 {failed-5} 个失败项")
        
        print(f"\n📁 详细结果已保存到: {output_file}")
        print("=" * 70)
    
    def run(self):
        """主运行方法"""
        try:
            # 显示横幅
            self.show_banner()
            
            # 检查环境
            if not self.check_environment():
                return False
            
            # 加载cookies
            if not self.load_cookies():
                return False
            
            # 加载商品ID
            goods_ids = self.load_goods_ids()
            if not goods_ids:
                return False
            
            # 运行批量获取
            df, output_file = self.run_batch_crawl(goods_ids)
            
            # 显示结果汇总
            self.show_summary(df, output_file)
            
            return True
            
        except KeyboardInterrupt:
            print("\n\n⏹️  用户中断了程序")
            return False
        except Exception as e:
            print(f"\n❌ 程序运行出错: {e}")
            import traceback
            traceback.print_exc()
            return False


def show_usage():
    """显示使用说明"""
    print("=" * 70)
    print("📜 拼多多商品获取器 - 使用说明")
    print("=" * 70)
    print("🚀 快速开始：")
    print("   1. 准备 goodsid.txt 文件，每行填写一个商品ID")
    print("   2. 准备 cookies.txt 文件，填入登录cookies")
    print("   3. 运行命令：python3 拼多多商品获取器.py")
    print()
    print("⚙️  速度调整（重要）：")
    print("   要修改访问间隔，请编辑文件顶部的 DELAY_SECONDS 参数")
    print(f"   当前设置：DELAY_SECONDS = {DELAY_SECONDS}  # {DELAY_SECONDS}秒一个商品")
    print("   修改示例：")
    print("   DELAY_SECONDS = 1   # 1秒一个（快速）")
    print("   DELAY_SECONDS = 3   # 3秒一个（平衡）")
    print("   DELAY_SECONDS = 8   # 8秒一个（安全）")
    print()
    print("📋 文件准备：")
    print("   goodsid.txt 示例：")
    print("   799860432853")
    print("   799860112636")
    print("   # 这是注释行")
    print()
    print("   cookies.txt 示例：")
    print("   api_uid=123456; _nano_fp=XpmkPz; _bee=12345678")
    print()
    print("🎯 功能特点：")
    print("   • 支持万+格式销量（总售68.5万+件）")
    print("   • 智能cookies管理")
    print("   • 灵活的速度控制")
    print("   • 自动保存Excel结果")
    print()
    print("🔗 获取cookies方法：")
    print("   1. 登录拼多多网页版")
    print("   2. 按F12打开开发者工具")
    print("   3. 在Network标签中找到任意请求")
    print("   4. 复制Request Headers中的Cookie值")
    print("   5. 粘贴到cookies.txt文件中")
    print("=" * 70)


def main():
    """主函数"""
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help', 'help']:
        show_usage()
        return
    
    # 创建并运行主获取器
    crawler = MainCrawler()
    success = crawler.run()
    
    if success:
        print("\n🎉 程序执行完成！")
    else:
        print("\n💡 如需帮助，请运行：python3 拼多多商品获取器.py --help")


if __name__ == "__main__":
    main()