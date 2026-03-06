"""
FP-Recognizer 配置文件
"""
import os
from datetime import timedelta

# 基础配置
class Config:
    # 密钥
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'fp-recognizer-dev-key-2024'
    
    # 数据库
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'data', 'fp_recognizer.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # AI 配置
    AI_PROVIDER = os.environ.get('AI_PROVIDER') or 'openai'  # openai / kimi / claude
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    KIMI_API_KEY = os.environ.get('KIMI_API_KEY')
    CLAUDE_API_KEY = os.environ.get('CLAUDE_API_KEY')
    
    # AI 模型配置
    AI_MODEL = os.environ.get('AI_MODEL') or 'gpt-4'
    AI_TEMPERATURE = 0.2
    AI_MAX_TOKENS = 4000
    
    # 业务配置
    GOLD_THRESHOLD = 0.9  # 黄金级标注准确率阈值
    SILVER_THRESHOLD = 0.7  # 白银级标注准确率阈值
    MIN_ANNOTATIONS_FOR_FINETUNE = 500  # 触发微调的最小标注数
    
    # NESMA 复杂度权重
    COMPLEXITY_WEIGHTS = {
        'ILF': {'low': 7, 'average': 10, 'high': 15},
        'EIF': {'low': 5, 'average': 7, 'high': 10},
        'EI': {'low': 3, 'average': 4, 'high': 6},
        'EO': {'low': 4, 'average': 5, 'high': 7},
        'EQ': {'low': 3, 'average': 4, 'high': 6}
    }
    
    # 估算方法
    ESTIMATION_METHODS = {
        'indicative': {
            'name': '预估法',
            'description': '适用于需求初期，精度±50%',
            'formula': '35*ILF + 15*EIF'
        },
        'estimated': {
            'name': '估算法',
            'description': '适用于需求较完善，精度±25%',
            'formula': '7*ILF + 5*EIF + 4*EI + 5*EO + 4*EQ'
        },
        'detailed': {
            'name': '详细法',
            'description': '适用于需求明确，精度±10%',
            'formula': '逐个评估复杂度'
        }
    }
    
    # 错误类型定义
    ERROR_TYPES = {
        'false_negative': {'name': '漏识', 'description': '需求中存在但模型未识别'},
        'false_positive': {'name': '误识', 'description': '模型幻觉生成的虚假功能点'},
        'type_confusion': {'name': '类型错配', 'description': 'ILF/EIF/EI/EO/EQ之间误判'},
        'complexity_deviation': {'name': '复杂度偏差', 'description': '类型正确但复杂度判定错误'},
        'boundary_dispute': {'name': '边界争议', 'description': '需求模糊导致的NESMA灰色地带分歧'},
        'naming_violation': {'name': '命名不规范', 'description': '组件命名不符合规范'}
    }
    
    # 标注级别
    ANNOTATION_LEVELS = {
        'gold': {'name': '黄金级', 'description': '两名以上资深评估师一致确认'},
        'silver': {'name': '白银级', 'description': '单人确认但有明确标准条款支撑'},
        'disputed': {'name': '争议级', 'description': '需求表述歧义，专家意见相左'}
    }
