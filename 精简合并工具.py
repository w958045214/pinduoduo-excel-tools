#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excel批量合并器 - 精简字段合并工具
直接合并并只保留指定的核心字段
支持CSV、XLS、XLSX文件格式
"""

from file_merger import FileMerger
import pandas as pd
from pathlib import Path
import datetime

class 精简合并器(FileMerger):
    """继承原合并器，添加字段筛选功能"""
    
    def __init__(self, 保留字段=None, 日期字段='支付时间', **kwargs):
        super().__init__(**kwargs)
        
        # 默认保留的字段
        self.保留字段 = 保留字段 or ['日期', '商品ID', '订单编号', '实际支付金额', '订单状态']
        self.日期字段 = 日期字段
        
        # 字段映射
        self.字段映射 = {
            '日期': 日期字段,
            '商品ID': '商品ID',
            '订单编号': '订单编号',
            '实际支付金额': '实际支付金额',
            '订单状态': '订单状态'
        }
        
        self.logger.info(f"精简合并器初始化完成，保留字段: {self.保留字段}")
    
    def 筛选字段(self, df: pd.DataFrame) -> pd.DataFrame:
        """筛选指定字段"""
        筛选后数据 = pd.DataFrame()
        
        for 需要字段 in self.保留字段:
            实际字段 = self.字段映射.get(需要字段, 需要字段)
            
            if 实际字段 in df.columns:
                if 需要字段 == '日期':
                    # 处理日期字段
                    筛选后数据['日期'] = pd.to_datetime(df[实际字段], errors='coerce').dt.date
                else:
                    筛选后数据[需要字段] = df[实际字段]
                    
                self.logger.debug(f"保留字段: {需要字段} (来源: {实际字段})")
            else:
                self.logger.warning(f"字段不存在: {需要字段} (查找: {实际字段})")
        
        return 筛选后数据
    
    def merge_files(self, file_paths, output_path, merge_strategy='union', fill_missing=None, include_source=True, **kwargs):
        """重写合并方法，添加字段筛选"""
        
        # 先调用父类方法进行正常合并
        merged_df = super().merge_files(file_paths, output_path, merge_strategy, fill_missing, include_source, **kwargs)
        
        # 筛选字段
        self.logger.info(f"开始字段筛选，从 {len(merged_df.columns)} 列筛选到 {len(self.保留字段)} 列")
        筛选后数据 = self.筛选字段(merged_df)
        
        # 重新保存筛选后的数据
        output_path = Path(output_path)
        self.save_dataframe(筛选后数据, output_path)
        
        # 生成筛选报告
        self.生成筛选报告(merged_df, 筛选后数据, output_path)
        
        self.logger.info(f"精简合并完成! 最终数据: {len(筛选后数据)} 行 × {len(筛选后数据.columns)} 列")
        
        return 筛选后数据
    
    def 生成筛选报告(self, 原始数据, 筛选数据, output_path):
        """生成筛选报告"""
        报告路径 = output_path.parent / f"{output_path.stem}_精简报告.txt"
        
        try:
            with open(报告路径, 'w', encoding='utf-8') as f:
                f.write("精简字段合并报告\n")
                f.write("=" * 50 + "\n")
                f.write(f"生成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                f.write("1. 字段筛选信息\n")
                f.write("-" * 20 + "\n")
                f.write(f"原始字段数: {len(原始数据.columns)}\n")
                f.write(f"保留字段数: {len(筛选数据.columns)}\n")
                f.write(f"数据行数: {len(筛选数据)}\n\n")
                
                f.write("2. 保留的字段\n")
                f.write("-" * 20 + "\n")
                for 字段 in 筛选数据.columns:
                    非空数 = 筛选数据[字段].notna().sum()
                    f.write(f"{字段}: {非空数} 个非空值\n")
                
                f.write("\n3. 字段映射关系\n")
                f.write("-" * 20 + "\n")
                for 目标字段, 源字段 in self.字段映射.items():
                    if 目标字段 in 筛选数据.columns:
                        f.write(f"{目标字段} ← {源字段}\n")
                
        except Exception as e:
            self.logger.warning(f"生成筛选报告失败: {str(e)}")

def 精简合并(输入目录, 输出文件名=None, 保留字段=None, 日期字段='支付时间', 递归=True):
    """
    一键精简合并功能
    
    Args:
        输入目录: 要合并的文件目录
        输出文件名: 输出文件名
        保留字段: 要保留的字段列表
        日期字段: 用作日期的时间字段
        递归: 是否递归搜索子目录
    """
    
    # 创建输出目录
    输出目录 = Path('output')
    输出目录.mkdir(exist_ok=True)
    
    # 生成输出文件名
    if not 输出文件名:
        时间戳 = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        输出文件名 = f"精简合并_{时间戳}.xlsx"
    
    完整输出路径 = 输出目录 / 输出文件名
    
    # 默认保留字段
    if not 保留字段:
        保留字段 = ['日期', '商品ID', '订单编号', '实际支付金额', '订单状态']
    
    print("🎯 开始精简字段合并...")
    print(f"📁 输入目录: {输入目录}")
    print(f"📄 输出文件: {完整输出路径}")
    print(f"📋 保留字段: {保留字段}")
    print(f"📅 日期字段: {日期字段}")
    print(f"📂 递归搜索: {'是' if 递归 else '否'}")
    print("-" * 60)
    
    # 创建精简合并器
    merger = 精简合并器(
        保留字段=保留字段,
        日期字段=日期字段,
        log_level='INFO'
    )
    
    try:
        # 查找文件
        files = merger.find_files(输入目录, recursive=递归)
        
        if not files:
            print("❌ 未找到支持的文件")
            return None
        
        print(f"✅ 找到 {len(files)} 个文件")
        
        # 执行精简合并
        result = merger.merge_files(
            files,
            完整输出路径,
            merge_strategy='union',
            fill_missing='',
            include_source=False  # 不包含源文件信息，更精简
        )
        
        print(f"\n🎉 精简合并完成！")
        print(f"📊 最终结果: {len(result)} 行 × {len(result.columns)} 列")
        print(f"📁 输出文件: {完整输出路径}")
        print(f"📄 精简报告: {完整输出路径.parent / f'{完整输出路径.stem}_精简报告.txt'}")
        
        # 显示数据预览
        print(f"\n📋 数据预览 (前5行):")
        print(result.head())
        
        return result
        
    except Exception as e:
        print(f"❌ 合并失败: {str(e)}")
        return None

if __name__ == '__main__':
    print("📊 Excel批量合并器 - 精简字段合并工具")
    print("直接合并文件并只保留核心字段")
    print("=" * 50)
    
    # 快速合并示例
    print("\n选择操作:")
    print("1. 合并sample_data (演示)")
    print("2. 退出")
    
    选择 = input("请输入选择 (1-2): ").strip()
    
    if 选择 == '1':
        print("\n🎬 演示: 精简合并sample_data...")
        精简合并('sample_data', '演示精简合并.xlsx')
    elif 选择 == '2':
        print("👋 再见！")
    else:
        print("请输入 1 或 2")