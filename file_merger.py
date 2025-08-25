#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量文件合并工具
支持CSV、XLS、XLSX文件的智能合并，自动识别和对齐字段
"""

import os
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Sequence
import logging
from datetime import datetime
import warnings

# 忽略一些pandas的警告
warnings.filterwarnings('ignore')

class FileMerger:
    """文件合并器类，支持批量合并CSV、XLS、XLSX文件"""
    
    def __init__(self, log_level: str = 'INFO'):
        """
        初始化文件合并器
        
        Args:
            log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR)
        """
        self.setup_logging(log_level)
        self.supported_extensions = ['.csv', '.xls', '.xlsx']
        
    def setup_logging(self, level: str):
        """设置日志"""
        logging.basicConfig(
            level=getattr(logging, level.upper()),
            format='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        self.logger = logging.getLogger(__name__)
    
    def find_files(self, directory: Union[str, Path], 
                   extensions: Optional[List[str]] = None, 
                   recursive: bool = True) -> List[Path]:
        """
        查找指定目录下的所有支持的文件
        
        Args:
            directory: 搜索目录
            extensions: 文件扩展名列表，默认使用支持的所有格式
            recursive: 是否递归搜索子目录
            
        Returns:
            文件路径列表
        """
        directory = Path(directory)
        if not directory.exists():
            raise FileNotFoundError(f"目录不存在: {directory}")
        
        if extensions is None:
            extensions = self.supported_extensions
        
        files = []
        pattern = "**/*" if recursive else "*"
        
        for ext in extensions:
            files.extend(directory.glob(f"{pattern}{ext}"))
        
        self.logger.info(f"在 {directory} 中找到 {len(files)} 个文件")
        return sorted(files)
    
    def read_file(self, file_path: Path, **kwargs) -> pd.DataFrame:
        """
        读取单个文件
        
        Args:
            file_path: 文件路径
            **kwargs: 传递给pandas读取函数的参数
            
        Returns:
            DataFrame对象
        """
        try:
            suffix = file_path.suffix.lower()
            
            if suffix == '.csv':
                # 尝试不同的编码
                encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
                df = None
                
                for encoding in encodings:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding, **kwargs)
                        self.logger.debug(f"使用编码 {encoding} 成功读取 {file_path}")
                        break
                    except (UnicodeDecodeError, UnicodeError):
                        continue
                
                if df is None:
                    raise ValueError(f"无法确定文件编码: {file_path}")
                    
            elif suffix in ['.xls', '.xlsx']:
                # 处理Excel文件，智能选择引擎
                if suffix == '.xlsx':
                    df = pd.read_excel(file_path, engine='openpyxl', **kwargs)
                else:  # .xls文件
                    # 先尝试xlrd引擎（传统.xls文件）
                    try:
                        df = pd.read_excel(file_path, engine='xlrd', **kwargs)
                        self.logger.debug(f"使用xlrd引擎成功读取 {file_path}")
                    except Exception:
                        # 如果失败，尝试openpyxl引擎（新格式但扩展名为.xls的文件）
                        try:
                            df = pd.read_excel(file_path, engine='openpyxl', **kwargs)
                            self.logger.debug(f"使用openpyxl引擎成功读取 {file_path}")
                        except Exception as e2:
                            # 两种引擎都失败，抛出更详细的错误信息
                            raise ValueError(f"无法读取Excel文件，xlrd和openpyxl引擎都失败: {str(e2)}")
            else:
                raise ValueError(f"不支持的文件格式: {suffix}")
            
            # 添加源文件信息
            df['_source_file'] = file_path.name
            self.logger.info(f"成功读取 {file_path}, 行数: {len(df)}, 列数: {len(df.columns)-1}")
            
            return df
            
        except Exception as e:
            self.logger.error(f"读取文件失败 {file_path}: {str(e)}")
            raise
    
    def analyze_columns(self, dataframes: List[pd.DataFrame]) -> Dict[str, Any]:
        """
        分析所有DataFrame的列结构
        
        Args:
            dataframes: DataFrame列表
            
        Returns:
            列分析结果字典
        """
        all_columns = set()
        column_info = {}
        
        for i, df in enumerate(dataframes):
            df_columns = [col for col in df.columns if col != '_source_file']
            all_columns.update(df_columns)
            
            for col in df_columns:
                if col not in column_info:
                    column_info[col] = {
                        'appears_in': [],
                        'data_types': set(),
                        'sample_values': []
                    }
                
                column_info[col]['appears_in'].append(i)
                column_info[col]['data_types'].add(str(df[col].dtype))
                
                # 获取非空样本值
                non_null_values = df[col].dropna()
                if len(non_null_values) > 0:
                    sample = non_null_values.iloc[:3].tolist()
                    column_info[col]['sample_values'].extend(sample)
        
        # 统计信息
        total_files = len(dataframes)
        common_columns = [col for col, info in column_info.items() 
                         if len(info['appears_in']) == total_files]
        unique_columns = [col for col, info in column_info.items() 
                         if len(info['appears_in']) == 1]
        
        analysis = {
            'total_columns': len(all_columns),
            'total_files': total_files,
            'common_columns': common_columns,
            'unique_columns': unique_columns,
            'column_info': column_info,
            'all_columns': sorted(list(all_columns))
        }
        
        self.logger.info(f"列分析完成 - 总列数: {len(all_columns)}, "
                        f"共同列: {len(common_columns)}, "
                        f"独有列: {len(unique_columns)}")
        
        return analysis
    
    def merge_files(self, file_paths: Sequence[Union[str, Path]], 
                   output_path: Union[str, Path],
                   merge_strategy: str = 'union',
                   fill_missing: Any = None,
                   include_source: bool = True,
                   **read_kwargs) -> pd.DataFrame:
        """
        批量合并文件
        
        Args:
            file_paths: 文件路径列表
            output_path: 输出文件路径
            merge_strategy: 合并策略 ('union', 'intersection', 'custom')
            fill_missing: 缺失值填充值
            include_source: 是否包含源文件信息
            **read_kwargs: 传递给读取函数的参数
            
        Returns:
            合并后的DataFrame
        """
        if not file_paths:
            raise ValueError("文件路径列表不能为空")
        
        self.logger.info(f"开始合并 {len(file_paths)} 个文件")
        
        # 读取所有文件
        dataframes = []
        failed_files = []
        
        for file_path in file_paths:
            try:
                df = self.read_file(Path(file_path), **read_kwargs)
                dataframes.append(df)
            except Exception as e:
                self.logger.warning(f"跳过文件 {file_path}: {str(e)}")
                failed_files.append((file_path, str(e)))
        
        if not dataframes:
            raise ValueError("没有成功读取的文件")
        
        # 分析列结构
        analysis = self.analyze_columns(dataframes)
        
        # 根据策略选择列
        if merge_strategy == 'union':
            target_columns = analysis['all_columns']
        elif merge_strategy == 'intersection':
            target_columns = analysis['common_columns']
        else:
            # 自定义策略，使用所有列
            target_columns = analysis['all_columns']
        
        if not include_source:
            target_columns = [col for col in target_columns if col != '_source_file']
        
        self.logger.info(f"使用 {merge_strategy} 策略，目标列数: {len(target_columns)}")
        
        # 统一列结构并合并
        aligned_dfs = []
        for df in dataframes:
            aligned_df = pd.DataFrame()
            
            for col in target_columns:
                if col in df.columns:
                    aligned_df[col] = df[col]
                else:
                    aligned_df[col] = fill_missing
            
            # 添加源文件信息
            if include_source and '_source_file' in df.columns:
                aligned_df['_source_file'] = df['_source_file']
            
            aligned_dfs.append(aligned_df)
        
        # 合并所有DataFrame
        merged_df = pd.concat(aligned_dfs, ignore_index=True)
        
        # 保存到文件
        output_path = Path(output_path)
        self.save_dataframe(merged_df, output_path)
        
        # 生成报告
        self.generate_report(analysis, merged_df, output_path.parent / f"{output_path.stem}_report.txt")
        
        self.logger.info(f"合并完成! 输出文件: {output_path}")
        self.logger.info(f"合并结果: {len(merged_df)} 行, {len(merged_df.columns)} 列")
        
        if failed_files:
            self.logger.warning(f"失败文件数: {len(failed_files)}")
        
        return merged_df
    
    def save_dataframe(self, df: pd.DataFrame, output_path: Path):
        """保存DataFrame到文件"""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        suffix = output_path.suffix.lower()
        
        if suffix == '.csv':
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
        elif suffix in ['.xlsx', '.xls']:
            df.to_excel(output_path, index=False, engine='openpyxl')
        else:
            # 默认保存为CSV
            output_path = output_path.with_suffix('.csv')
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
    
    def generate_report(self, analysis: Dict[str, Any], 
                       merged_df: pd.DataFrame, 
                       report_path: Path):
        """生成合并报告"""
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write("文件合并报告\n")
                f.write("=" * 50 + "\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                f.write("1. 基本信息\n")
                f.write("-" * 20 + "\n")
                f.write(f"处理文件数: {analysis['total_files']}\n")
                f.write(f"发现总列数: {analysis['total_columns']}\n")
                f.write(f"共同列数: {len(analysis['common_columns'])}\n")
                f.write(f"独有列数: {len(analysis['unique_columns'])}\n")
                f.write(f"合并后行数: {len(merged_df)}\n")
                f.write(f"合并后列数: {len(merged_df.columns)}\n\n")
                
                f.write("2. 列详情\n")
                f.write("-" * 20 + "\n")
                f.write("共同列:\n")
                for col in analysis['common_columns']:
                    f.write(f"  - {col}\n")
                
                f.write("\n独有列:\n")
                for col in analysis['unique_columns']:
                    file_idx = analysis['column_info'][col]['appears_in'][0]
                    f.write(f"  - {col} (仅在文件 {file_idx+1} 中)\n")
                
                f.write("\n3. 数据类型信息\n")
                f.write("-" * 20 + "\n")
                for col, info in analysis['column_info'].items():
                    data_types = ', '.join(info['data_types'])
                    f.write(f"{col}: {data_types}\n")
        
        except Exception as e:
            self.logger.warning(f"生成报告失败: {str(e)}")


def main():
    """命令行入口函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='批量合并CSV、XLS、XLSX文件')
    parser.add_argument('input_dir', help='输入目录路径')
    parser.add_argument('-o', '--output', default='merged_data.xlsx', help='输出文件名（不包含路径）')
    parser.add_argument('-d', '--output-dir', default='output', help='输出目录路径（默认: output）')
    parser.add_argument('-r', '--recursive', action='store_true', help='递归搜索子目录')
    parser.add_argument('-s', '--strategy', choices=['union', 'intersection'], 
                       default='union', help='合并策略')
    parser.add_argument('-f', '--fill', default='', help='缺失值填充值')
    parser.add_argument('--no-source', action='store_true', help='不包含源文件信息')
    parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')
    
    args = parser.parse_args()
    
    # 创建合并器
    log_level = 'DEBUG' if args.verbose else 'INFO'
    merger = FileMerger(log_level=log_level)
    
    try:
        # 查找文件
        files = merger.find_files(args.input_dir, recursive=args.recursive)
        
        if not files:
            print("未找到支持的文件")
            return
        
        print(f"找到 {len(files)} 个文件:")
        for file in files:
            print(f"  - {file}")
        
        # 构造完整的输出路径
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        full_output_path = output_dir / args.output
        
        print(f"\n输出目录: {output_dir}")
        print(f"输出文件: {full_output_path}")
        
        # 合并文件
        merger.merge_files(
            files, 
            full_output_path,
            merge_strategy=args.strategy,
            fill_missing=args.fill,
            include_source=not args.no_source
        )
        
        print(f"\n✅ 合并完成! 输出文件: {full_output_path}")
        print(f"📄 报告文件: {full_output_path.parent / f'{full_output_path.stem}_report.txt'}")
        
    except Exception as e:
        print(f"错误: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())