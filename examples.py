#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件合并工具使用示例
演示如何使用FileMerger类进行文件合并
"""

from file_merger import FileMerger
from pathlib import Path


def example_basic_usage():
    """基本使用示例"""
    print("=== 基本使用示例 ===")
    
    # 创建合并器
    merger = FileMerger(log_level='INFO')
    
    # 查找示例数据目录中的文件
    sample_dir = Path('sample_data')
    if not sample_dir.exists():
        print("示例数据目录不存在，请先运行主程序生成示例数据")
        return
    
    files = merger.find_files(sample_dir)
    print(f"找到 {len(files)} 个文件:")
    for file in files:
        print(f"  - {file}")
    
    # 使用union策略合并
    print("\n开始合并文件...")
    merged_df = merger.merge_files(
        files, 
        'examples/union_result.xlsx',
        merge_strategy='union',
        fill_missing='N/A'
    )
    
    print(f"合并完成！结果包含 {len(merged_df)} 行，{len(merged_df.columns)} 列")
    print("输出文件: examples/union_result.xlsx")
    print("报告文件: examples/union_result_report.txt")


def example_intersection_strategy():
    """交集策略示例"""
    print("\n=== 交集策略示例 ===")
    
    merger = FileMerger(log_level='INFO')
    files = merger.find_files('sample_data')
    
    # 使用intersection策略合并
    merged_df = merger.merge_files(
        files, 
        'examples/intersection_result.csv',
        merge_strategy='intersection'
    )
    
    print(f"交集合并完成！结果包含 {len(merged_df)} 行，{len(merged_df.columns)} 列")
    print("输出文件: examples/intersection_result.csv")


def example_analyze_columns():
    """列分析示例"""
    print("\n=== 列分析示例 ===")
    
    merger = FileMerger()
    files = merger.find_files('sample_data')
    
    # 读取所有文件
    dataframes = []
    for file in files:
        df = merger.read_file(file)
        dataframes.append(df)
    
    # 分析列结构
    analysis = merger.analyze_columns(dataframes)
    
    print(f"总共发现 {analysis['total_columns']} 个不同的列")
    print(f"所有文件都包含的列: {analysis['common_columns']}")
    print(f"只在个别文件中出现的列: {analysis['unique_columns']}")
    
    print("\n详细列信息:")
    for col, info in analysis['column_info'].items():
        appears_in = len(info['appears_in'])
        data_types = ', '.join(info['data_types'])
        print(f"  {col}: 出现在 {appears_in} 个文件中, 数据类型: {data_types}")


def example_custom_options():
    """自定义选项示例"""
    print("\n=== 自定义选项示例 ===")
    
    merger = FileMerger(log_level='DEBUG')
    files = merger.find_files('sample_data')
    
    # 不包含源文件信息，使用自定义填充值
    merged_df = merger.merge_files(
        files, 
        'examples/custom_result.xlsx',
        merge_strategy='union',
        fill_missing='未知',
        include_source=False
    )
    
    print(f"自定义选项合并完成！结果包含 {len(merged_df)} 行，{len(merged_df.columns)} 列")
    print("输出文件: examples/custom_result.xlsx")


def main():
    """运行所有示例"""
    print("文件合并工具 - 使用示例")
    print("=" * 50)
    
    # 创建输出目录
    Path('examples').mkdir(exist_ok=True)
    
    try:
        # 运行各种示例
        example_basic_usage()
        example_intersection_strategy()
        example_analyze_columns()
        example_custom_options()
        
        print("\n" + "=" * 50)
        print("所有示例运行完成！")
        print("请查看 examples/ 目录中的输出文件")
        
    except Exception as e:
        print(f"运行示例时出错: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())