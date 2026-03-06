# FP-Recognizer
# NESMA功能点识别与标注系统

基于 NESMA 国际标准的功能点识别工具，支持人工标注和模型强化学习。

## 核心特性

- **AI 自动识别**：基于 NESMA 标准自动识别 ILF/EIF/EI/EO/EQ
- **人工标注体系**：三级质量门禁（黄金/白银/争议）
- **强化学习**：动态 Prompt 优化 + RAG 知识库
- **审计追溯**：完整的标注记录和规则引用

## 技术栈

- **前端**：Bootstrap 5 + jQuery
- **后端**：Python Flask
- **数据库**：SQLite
- **AI 模型**：支持 OpenAI / Kimi / Claude 等

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 初始化数据库
python init_db.py

# 启动服务
python app.py

# 访问 http://localhost:5000
```

## 项目结构

```
fp-recognizer/
├── app.py              # Flask 主应用
├── init_db.py          # 数据库初始化
├── models.py           # 数据模型
├── config.py           # 配置文件
├── requirements.txt    # 依赖列表
├── static/             # 静态资源
│   ├── css/
│   ├── js/
│   └── img/
├── templates/          # HTML 模板
│   ├── base.html
│   ├── index.html
│   ├── projects.html
│   ├── recognize.html
│   ├── annotate.html
│   └── reports.html
└── data/               # SQLite 数据库
    └── fp_recognizer.db
```

## 核心流程

1. **需求输入**：录入系统需求描述
2. **AI 识别**：自动识别功能点
3. **人工复核**：审核员进行标注修正
4. **数据分级**：黄金/白银/争议三级分类
5. **模型优化**：动态 Prompt + RAG 增强

## 错误类型标签

- **False Negative**：漏识
- **False Positive**：误识
- **Type Confusion**：类型错配（ILF↔EIF 等）
- **Complexity Deviation**：复杂度偏差
- **Boundary Dispute**：边界争议
- **Naming Violation**：命名不规范

## 许可证

MIT
