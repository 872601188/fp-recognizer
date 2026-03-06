#!/usr/bin/env python3
"""
FP-Recognizer 数据库初始化脚本
"""
import os
import sys

# 确保数据目录存在
os.makedirs('data', exist_ok=True)

from config import Config
from models import db, Project, FunctionPoint, Annotation, RAGEntry, ErrorPattern, LearningHistory, DomainRule

# 创建 Flask 应用上下文
from flask import Flask
app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

def init_database():
    """初始化数据库"""
    with app.app_context():
        # 删除旧数据库（如果存在）
        db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'data', 'fp_recognizer.db')
        if os.path.exists(db_path):
            print(f"删除旧数据库: {db_path}")
            os.remove(db_path)
        
        # 创建所有表
        print("创建数据库表...")
        db.create_all()
        
        # 初始化错误模式
        print("初始化错误模式...")
        init_error_patterns()
        
        # 初始化领域规则
        print("初始化领域规则...")
        init_domain_rules()
        
        print(f"数据库初始化完成: {db_path}")

def init_error_patterns():
    """初始化常见错误模式"""
    patterns = [
        {
            'error_type': 'type_confusion',
            'pattern_description': '将 EIF（外部接口）误判为 ILF（内部逻辑）',
            'example_requirement': '同步外部HR系统组织架构',
            'example_correction': '应为 EIF，因为数据由外部系统维护，本系统只引用',
            'prompt_warning': '注意：涉及"同步"、"对接"、"集成"外部系统的数据，应判定为 EIF 而非 ILF。'
        },
        {
            'error_type': 'type_confusion',
            'pattern_description': '将 EQ（查询）误判为 EO（输出）',
            'example_requirement': '查询订单列表',
            'example_correction': '应为 EQ，因为没有派生数据计算，只是简单列表展示',
            'prompt_warning': '注意：简单的列表查询、详情查看应判定为 EQ；只有包含统计计算、派生数据生成时才判定为 EO。'
        },
        {
            'error_type': 'type_confusion',
            'pattern_description': '将配置表误判为 ILF',
            'example_requirement': '系统参数配置、数据字典',
            'example_correction': '如没有独立的管理功能，不应单独计为 ILF',
            'prompt_warning': '注意：配置表、字典表如没有对应的增删改查管理功能，不应识别为独立 ILF。'
        },
        {
            'error_type': 'false_positive',
            'pattern_description': '将日志记录误判为独立功能点',
            'example_requirement': '操作日志记录',
            'example_correction': '如没有日志查询/报表功能，不应识别',
            'prompt_warning': '注意：日志表、审计表如没有对应的查询/统计功能，不应识别为 ILF。'
        },
        {
            'error_type': 'complexity_deviation',
            'pattern_description': '复杂度评估偏高',
            'example_requirement': '简单的单表增删改查',
            'example_correction': '应为低复杂度，不是中复杂度',
            'prompt_warning': '注意：单表操作、字段少于10个的功能应判定为低复杂度。'
        }
    ]
    
    for pattern_data in patterns:
        pattern = ErrorPattern(**pattern_data)
        db.session.add(pattern)
    
    db.session.commit()

def init_domain_rules():
    """初始化领域规则"""
    rules = [
        {
            'domain': '电力',
            'rule_name': '实时告警推送',
            'rule_description': '在电力监控系统中，实时告警推送包含告警级别计算逻辑，应判定为 EO',
            'trigger_pattern': '实时告警|告警推送|告警级别',
            'fp_type_rule': 'EO',
            'complexity_rule': 'high',
            'arbitration_case': '电力调度系统项目争议：告警推送是否包含计算逻辑',
            'committee_members': '张工、李工、王专家',
            'priority': 2
        },
        {
            'domain': '政务',
            'rule_name': '公文流转',
            'rule_description': '公文流转涉及多级审批，应判定为高复杂度',
            'trigger_pattern': '公文流转|多级审批|会签',
            'fp_type_rule': 'EI',
            'complexity_rule': 'high',
            'arbitration_case': 'OA系统项目：公文流转复杂度评估',
            'committee_members': '赵工、钱工',
            'priority': 2
        },
        {
            'domain': '通用',
            'rule_name': '批量导入导出',
            'rule_description': '批量导入导出功能通常为中高复杂度',
            'trigger_pattern': '批量导入|批量导出|Excel导入|Excel导出',
            'fp_type_rule': 'EI',
            'complexity_rule': 'average',
            'arbitration_case': '通用规则',
            'committee_members': '技术委员会',
            'priority': 1
        }
    ]
    
    for rule_data in rules:
        rule = DomainRule(**rule_data)
        db.session.add(rule)
    
    db.session.commit()

if __name__ == '__main__':
    init_database()
