# 🛒 拼多多商品获取器 & 📊 Excel批量合并器

集成拼多多商品信息获取和Excel文件批量处理的Python工具套件。

## 🌟 主要功能

### 🛒 拼多多商品获取器
- ✅ **万+格式销量解析** - 自动识别"总售68.5万+件"等格式
- ✅ **智能Cookies管理** - 自动检测失效，提供更新提示
- ✅ **可控访问速度** - 1秒可调间隔，防封策略
- ✅ **Excel结果输出** - 自动保存为Excel格式，方便分析
- ✅ **完整错误处理** - 详细的错误信息和解决建议

### 📊 Excel批量合并器
- 🔄 **多格式支持**: 支持CSV、XLS、XLSX格式文件
- 🧠 **智能字段识别**: 自动识别和对齐不同文件的字段
- 📊 **多种合并策略**: 支持并集(union)和交集(intersection)合并
- 📝 **详细报告**: 生成合并过程的详细报告
- 🌐 **编码自适应**: 自动检测CSV文件编码
- 📁 **递归搜索**: 支持递归搜索子目录中的文件

## 🚀 快速开始

### 🛒 拼多多商品获取器

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置cookies.txt文件
# 登录拼多多网页版，获取cookies并填入文件

# 3. 准备goodsid.txt文件
# 每行填写一个商品ID

# 4. 运行主获取器
python3 拼多多商品获取器.py

# 5. 调整获取速度（可选）
# 编辑文件顶部的 DELAY_SECONDS = 1  # 1秒一个商品
```

#### 支持的销量格式
- `总售68.5万+件` → 685,000 件
- `已抢125.8万+个` → 1,258,000 个
- `销量50.2万+` → 502,000 件
- `已抢5000件` → 5,000 件
- `1258人已购买` → 1,258 人

### 📊 Excel批量合并器

```bash
# 合并指定目录下的所有文件
python file_merger.py sample_data -o merged_result.xlsx

# 递归搜索子目录
python file_merger.py data_folder -r -o output.csv

# 使用交集策略（只保留所有文件都有的字段）
python file_merger.py sample_data -s intersection -o common_fields.xlsx
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 🛒 拼多多获取器详细说明

### 获取Cookies方法
1. **登录拼多多网页版** - https://yangkeduo.com
2. **打开开发者工具** - 按F12键
3. **切换到Network标签**
4. **刷新页面或点击任意商品**
5. **找到任意请求** - 右键选择任一请求
6. **复制Cookie值** - Request Headers中的Cookie值
7. **粘贴到cookies.txt** - 完整粘贴到配置文件

### 速度控制说明
| 设置值 | 效果 | 安全性 |
|--------|------|--------|
| `DELAY_SECONDS = 1` | 🚀 每秒1个（当前设置） | ⚠️ 高速但需注意 |
| `DELAY_SECONDS = 3` | 🚶 每3秒1个 | ✅ 推荐日常 |
| `DELAY_SECONDS = 8` | 🛡️ 每8秒1个 | 🔒 最安全 |

### 输出Excel字段
- **商品ID** - 拼多多商品唯一标识
- **商品标题** - 商品名称
- **商品价格** - 当前价格
- **店铺名称** - 商家店铺名
- **销量信息** - 各种销量数据（支持万+格式）
- **销量原文** - 原始销量文本
- **获取状态** - 成功/失败状态
- **错误信息** - 失败时的具体原因

### 注意事项
- **防封建议**: 使用适当请求间隔，不要短时间内处理大量商品
- **Cookies管理**: 定期更新cookies（建议每日更新）
- **批量处理**: 建议每次处瘅50个以下的商品

## 📊 Excel合并器详细说明

## 安装依赖

```bash
pip install -r requirements.txt
```

## 快速开始

### 1. 基本用法

```bash
# 合并指定目录下的所有文件
python file_merger.py sample_data -o merged_result.xlsx

# 递归搜索子目录
python file_merger.py data_folder -r -o output.csv

# 使用交集策略（只保留所有文件都有的字段）
python file_merger.py sample_data -s intersection -o common_fields.xlsx
```

### 2. Python代码使用

```python
from file_merger import FileMerger

# 创建合并器
merger = FileMerger()

# 查找文件
files = merger.find_files('sample_data', recursive=True)

# 合并文件
merged_df = merger.merge_files(
    files, 
    'output.xlsx',
    merge_strategy='union',
    fill_missing='N/A',
    include_source=True
)

print(f"合并完成，共 {len(merged_df)} 行数据")
```

## 命令行参数详解

| 参数 | 描述 | 默认值 |
|------|------|--------|
| `input_dir` | 输入目录路径 | 必需 |
| `-o, --output` | 输出文件路径 | merged_data.xlsx |
| `-r, --recursive` | 递归搜索子目录 | False |
| `-s, --strategy` | 合并策略 (union/intersection) | union |
| `-f, --fill` | 缺失值填充 | 空字符串 |
| `--no-source` | 不包含源文件信息 | False |
| `-v, --verbose` | 详细输出 | False |

## 合并策略说明

### Union策略（并集）
- 保留所有文件中出现的所有字段
- 如果某个文件缺少某个字段，用指定的填充值填充
- **适用场景**: 需要保留所有信息时

### Intersection策略（交集）
- 只保留所有文件都包含的字段
- 丢弃只在部分文件中出现的字段
- **适用场景**: 只需要共同字段时

## 高级用法示例

### 1. 处理特定文件类型

```python
from pathlib import Path
from file_merger import FileMerger

merger = FileMerger()

# 只处理CSV文件
csv_files = merger.find_files('data', extensions=['.csv'])
merged_df = merger.merge_files(csv_files, 'csv_only.xlsx')

# 只处理Excel文件
excel_files = merger.find_files('data', extensions=['.xlsx', '.xls'])
merged_df = merger.merge_files(excel_files, 'excel_only.csv')
```

### 2. 自定义读取参数

```python
# 为CSV文件指定分隔符
merged_df = merger.merge_files(
    files, 
    'output.xlsx',
    sep=';',  # 使用分号作为分隔符
    header=0  # 第一行作为表头
)

# 读取Excel特定工作表
merged_df = merger.merge_files(
    excel_files, 
    'output.csv',
    sheet_name='Sheet2'  # 读取第二个工作表
)
```

### 3. 处理大文件

```python
# 分块处理大文件
merger = FileMerger(log_level='DEBUG')

# 使用较小的内存占用
merged_df = merger.merge_files(
    files, 
    'output.xlsx',
    chunksize=10000  # 分块读取
)
```

## 输出文件说明

### 合并结果文件
工具会根据输出文件扩展名自动选择格式：
- `.csv`: CSV格式，使用UTF-8编码
- `.xlsx/.xls`: Excel格式

### 合并报告文件
在输出文件同目录下会生成 `{filename}_report.txt` 报告文件，包含：
- 基本统计信息
- 字段分析结果
- 数据类型信息
- 合并过程详情

## 示例数据说明

项目包含三个示例文件：

1. **employees1.csv**: 包含姓名、年龄、部门、工资字段
2. **employees2.csv**: 包含姓名、年龄、职位、入职时间字段
3. **employees3.csv**: 包含姓名、性别、年龄、部门、邮箱、电话字段

这些文件演示了不同的字段结构，适合测试合并功能。

## 测试示例

```bash
# 测试基本合并功能
python file_merger.py sample_data -o test_output.xlsx -v

# 查看生成的报告
cat test_output_report.txt

# 测试交集策略
python file_merger.py sample_data -s intersection -o common_only.csv

# 测试自定义填充值
python file_merger.py sample_data -f "缺失" -o filled_data.xlsx
```

## 注意事项

1. **编码问题**: CSV文件会自动尝试多种编码格式
2. **内存使用**: 处理大文件时请注意内存占用
3. **数据类型**: 合并时可能会发生数据类型转换
4. **重复列名**: 工具会自动处理重复的列名
5. **空文件**: 空文件或无法读取的文件会被跳过

## 错误处理

工具具有完善的错误处理机制：
- 文件读取失败时会跳过该文件并记录日志
- 编码错误时会尝试多种编码格式
- 格式不支持时会给出明确的错误信息

## 扩展开发

### 添加新的文件格式支持

```python
class CustomFileMerger(FileMerger):
    def __init__(self):
        super().__init__()
        self.supported_extensions.append('.tsv')
    
    def read_file(self, file_path, **kwargs):
        if file_path.suffix.lower() == '.tsv':
            return pd.read_csv(file_path, sep='\t', **kwargs)
        return super().read_file(file_path, **kwargs)
```

### 自定义合并逻辑

```python
def custom_merge_strategy(dataframes, analysis):
    # 实现自定义合并逻辑
    # 返回合并后的DataFrame
    pass
```

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request来改进这个工具！