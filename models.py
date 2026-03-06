"""
FP-Recognizer 数据模型
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
import json

db = SQLAlchemy()

class Project(db.Model):
    """项目表"""
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    domain = db.Column(db.String(50))  # 领域：电力/政务/金融等
    status = db.Column(db.String(20), default='draft')  # draft/recognized/annotated/completed
    estimation_method = db.Column(db.String(20), default='estimated')  # indicative/estimated/detailed
    
    # 原始需求
    raw_requirements = db.Column(db.Text)
    
    # 统计字段
    total_fp = db.Column(db.Integer, default=0)
    ilf_count = db.Column(db.Integer, default=0)
    eif_count = db.Column(db.Integer, default=0)
    ei_count = db.Column(db.Integer, default=0)
    eo_count = db.Column(db.Integer, default=0)
    eq_count = db.Column(db.Integer, default=0)
    
    # 标注统计
    gold_annotations = db.Column(db.Integer, default=0)
    silver_annotations = db.Column(db.Integer, default=0)
    disputed_annotations = db.Column(db.Integer, default=0)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联
    functions = db.relationship('FunctionPoint', backref='project', lazy=True, cascade='all, delete-orphan')
    annotations = db.relationship('Annotation', backref='project', lazy=True, cascade='all, delete-orphan')


class FunctionPoint(db.Model):
    """功能点表"""
    __tablename__ = 'function_points'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    
    # 功能点信息
    module = db.Column(db.String(100))  # 功能模块
    name = db.Column(db.String(200), nullable=False)  # 功能名称
    description = db.Column(db.Text)  # 功能描述
    
    # NESMA 分类
    fp_type = db.Column(db.String(10), nullable=False)  # ILF/EIF/EI/EO/EQ
    complexity = db.Column(db.String(10), default='average')  # low/average/high
    fp_value = db.Column(db.Integer, default=0)  # 功能点数值
    
    # 关联关系（JSON格式存储关联的功能点ID）
    related_functions = db.Column(db.Text)  # JSON 数组
    
    # 识别来源
    source = db.Column(db.String(20), default='ai')  # ai/manual
    confidence = db.Column(db.Float, default=0.8)  # AI置信度
    
    # 状态
    status = db.Column(db.String(20), default='pending')  # pending/confirmed/rejected/modified
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联
    annotations = db.relationship('Annotation', backref='function_point', lazy=True)
    
    def get_related_functions(self):
        """获取关联的功能点ID列表"""
        if self.related_functions:
            return json.loads(self.related_functions)
        return []
    
    def set_related_functions(self, ids):
        """设置关联的功能点ID列表"""
        self.related_functions = json.dumps(ids)


class Annotation(db.Model):
    """标注表"""
    __tablename__ = 'annotations'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    function_point_id = db.Column(db.Integer, db.ForeignKey('function_points.id'), nullable=False)
    
    # 标注人员
    annotator = db.Column(db.String(50), nullable=False)
    
    # 错误类型（如果是修正）
    error_type = db.Column(db.String(30))  # false_negative/false_positive/type_confusion/...
    
    # 修正内容
    original_name = db.Column(db.String(200))  # 原名称
    corrected_name = db.Column(db.String(200))  # 修正后名称
    original_type = db.Column(db.String(10))  # 原类型
    corrected_type = db.Column(db.String(10))  # 修正后类型
    original_complexity = db.Column(db.String(10))
    corrected_complexity = db.Column(db.String(10))
    
    # 判定依据
    justification = db.Column(db.Text)  # 判定依据说明
    nesma_reference = db.Column(db.String(200))  # NESMA标准引用
    key_evidence = db.Column(db.Text)  # 关键证据（否定证据或确认证据）
    
    # 标注级别
    level = db.Column(db.String(10), default='silver')  # gold/silver/disputed
    
    # 审核状态
    review_status = db.Column(db.String(20), default='pending')  # pending/approved/rejected
    reviewer = db.Column(db.String(50))  # 审核人
    review_comment = db.Column(db.Text)  # 审核意见
    
    # 是否用于训练
    used_for_training = db.Column(db.Boolean, default=False)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联
    rag_entries = db.relationship('RAGEntry', backref='annotation', lazy=True)


class RAGEntry(db.Model):
    """RAG知识库条目"""
    __tablename__ = 'rag_entries'
    
    id = db.Column(db.Integer, primary_key=True)
    annotation_id = db.Column(db.Integer, db.ForeignKey('annotations.id'), nullable=False)
    
    # 语义索引
    embedding_id = db.Column(db.String(100))  # 向量数据库ID
    
    # 内容
    scenario = db.Column(db.String(200))  # 业务场景
    requirement_text = db.Column(db.Text)  # 需求原文
    correct_fp_type = db.Column(db.String(10))  # 正确类型
    correct_complexity = db.Column(db.String(10))  # 正确复杂度
    reasoning = db.Column(db.Text)  # 推理逻辑
    
    # 相似度检索用
    keywords = db.Column(db.String(500))  # 关键词
    domain = db.Column(db.String(50))  # 领域
    
    # 质量评分
    quality_score = db.Column(db.Float, default=0.8)  # 质量分
    usage_count = db.Column(db.Integer, default=0)  # 使用次数
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ErrorPattern(db.Model):
    """错误模式表（用于动态Prompt优化）"""
    __tablename__ = 'error_patterns'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # 错误模式
    error_type = db.Column(db.String(30), nullable=False)
    pattern_description = db.Column(db.Text)
    
    # 频次统计
    occurrence_count = db.Column(db.Integer, default=0)
    last_occurrence = db.Column(db.DateTime)
    
    # 示例
    example_requirement = db.Column(db.Text)  # 触发该错误的需求示例
    example_correction = db.Column(db.Text)  # 正确做法示例
    
    # 是否激活
    is_active = db.Column(db.Boolean, default=True)
    
    # Prompt增强文本
    prompt_warning = db.Column(db.Text)  # 插入Prompt的警告文本
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LearningHistory(db.Model):
    """学习历史表"""
    __tablename__ = 'learning_history'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # 学习类型
    learning_type = db.Column(db.String(50))  # prompt_optimization/rag_enhancement/finetune
    
    # 学习内容
    description = db.Column(db.Text)
    affected_patterns = db.Column(db.Text)  # JSON 数组，影响的错误模式
    
    # 效果评估
    before_accuracy = db.Column(db.Float)
    after_accuracy = db.Column(db.Float)
    
    # 状态
    status = db.Column(db.String(20), default='completed')  # pending/completed/failed
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class DomainRule(db.Model):
    """领域规则表（技术委员会仲裁结果）"""
    __tablename__ = 'domain_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # 规则信息
    domain = db.Column(db.String(50), nullable=False)  # 领域：电力/政务/金融
    rule_name = db.Column(db.String(200), nullable=False)
    rule_description = db.Column(db.Text)
    
    # 规则内容
    trigger_pattern = db.Column(db.Text)  # 触发条件（关键词/正则）
    fp_type_rule = db.Column(db.String(10))  # 强制类型
    complexity_rule = db.Column(db.String(10))  # 强制复杂度
    
    # 规则来源
    arbitration_case = db.Column(db.Text)  # 仲裁案例
    committee_members = db.Column(db.String(500))  # 参与仲裁的专家
    
    # 状态
    is_active = db.Column(db.Boolean, default=True)
    priority = db.Column(db.Integer, default=1)  # 规则优先级
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# 事件监听：自动更新时间戳
@event.listens_for(Project, 'before_update')
def update_project_timestamp(mapper, connection, target):
    target.updated_at = datetime.utcnow()

@event.listens_for(FunctionPoint, 'before_update')
def update_fp_timestamp(mapper, connection, target):
    target.updated_at = datetime.utcnow()
