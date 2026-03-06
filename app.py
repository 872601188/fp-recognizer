#!/usr/bin/env python3
"""
FP-Recognizer Flask 主应用
"""
import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash

from config import Config
from models import db, Project, FunctionPoint, Annotation, RAGEntry, ErrorPattern, LearningHistory, DomainRule
from utils.ai_client import AIRecognizer
from utils.fp_calculator import calculate_fp, validate_completeness

# 创建应用
app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# 初始化 AI 识别器
ai_recognizer = AIRecognizer()

# 路由定义
@app.route('/')
def index():
    """首页"""
    # 统计数据
    stats = {
        'total_projects': Project.query.count(),
        'total_functions': FunctionPoint.query.count(),
        'total_annotations': Annotation.query.count(),
        'gold_annotations': Annotation.query.filter_by(level='gold').count(),
        'silver_annotations': Annotation.query.filter_by(level='silver').count(),
        'recent_projects': Project.query.order_by(Project.created_at.desc()).limit(5).all()
    }
    return render_template('index.html', stats=stats)

@app.route('/projects')
def projects():
    """项目列表"""
    page = request.args.get('page', 1, type=int)
    projects = Project.query.order_by(Project.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False
    )
    return render_template('projects.html', projects=projects)

@app.route('/project/create', methods=['GET', 'POST'])
def create_project():
    """创建项目"""
    if request.method == 'POST':
        project = Project(
            name=request.form['name'],
            description=request.form.get('description', ''),
            domain=request.form.get('domain', ''),
            raw_requirements=request.form.get('raw_requirements', ''),
            estimation_method=request.form.get('estimation_method', 'estimated')
        )
        db.session.add(project)
        db.session.commit()
        flash('项目创建成功', 'success')
        return redirect(url_for('recognize', project_id=project.id))
    
    return render_template('create_project.html', 
                         estimation_methods=Config.ESTIMATION_METHODS)

@app.route('/project/<int:project_id>')
def project_detail(project_id):
    """项目详情"""
    project = Project.query.get_or_404(project_id)
    functions = FunctionPoint.query.filter_by(project_id=project_id).all()
    annotations = Annotation.query.filter_by(project_id=project_id).all()
    return render_template('project_detail.html', 
                         project=project, 
                         functions=functions,
                         annotations=annotations,
                         error_types=Config.ERROR_TYPES)

@app.route('/recognize/<int:project_id>', methods=['GET', 'POST'])
def recognize(project_id):
    """功能点识别"""
    project = Project.query.get_or_404(project_id)
    
    if request.method == 'POST':
        # 获取动态Prompt增强
        prompt_enhancement = get_prompt_enhancement()
        
        # 调用 AI 识别
        result = ai_recognizer.recognize(
            requirements=project.raw_requirements,
            domain=project.domain,
            prompt_enhancement=prompt_enhancement
        )
        
        # 应用领域规则
        result = apply_domain_rules(result, project.domain)
        
        # 保存识别结果
        save_recognition_result(project_id, result)
        
        # 更新项目状态
        project.status = 'recognized'
        db.session.commit()
        
        flash('功能点识别完成', 'success')
        return redirect(url_for('project_detail', project_id=project_id))
    
    return render_template('recognize.html', project=project)

@app.route('/annotate/<int:function_id>', methods=['GET', 'POST'])
def annotate(function_id):
    """功能点标注"""
    fp = FunctionPoint.query.get_or_404(function_id)
    project = Project.query.get(fp.project_id)
    
    if request.method == 'POST':
        # 创建标注
        annotation = Annotation(
            project_id=fp.project_id,
            function_point_id=function_id,
            annotator=request.form['annotator'],
            error_type=request.form.get('error_type'),
            original_name=fp.name,
            corrected_name=request.form.get('corrected_name', fp.name),
            original_type=fp.fp_type,
            corrected_type=request.form.get('corrected_type', fp.fp_type),
            original_complexity=fp.complexity,
            corrected_complexity=request.form.get('corrected_complexity', fp.complexity),
            justification=request.form.get('justification', ''),
            nesma_reference=request.form.get('nesma_reference', ''),
            key_evidence=request.form.get('key_evidence', ''),
            level=request.form.get('level', 'silver'),
            review_status='pending'
        )
        db.session.add(annotation)
        
        # 更新功能点状态
        fp.status = 'annotated'
        
        # 如果标注级别为黄金级，直接应用修正
        if annotation.level == 'gold':
            apply_annotation_correction(fp, annotation)
        
        db.session.commit()
        
        # 触发学习流程
        trigger_learning(annotation)
        
        flash('标注已保存', 'success')
        return redirect(url_for('project_detail', project_id=fp.project_id))
    
    # 获取 RAG 相关案例
    rag_cases = get_rag_cases(fp.name, fp.fp_type, project.domain)
    
    return render_template('annotate.html',
                         function_point=fp,
                         project=project,
                         error_types=Config.ERROR_TYPES,
                         annotation_levels=Config.ANNOTATION_LEVELS,
                         rag_cases=rag_cases)

@app.route('/api/validate/<int:project_id>')
def validate_project(project_id):
    """验证项目完整性"""
    project = Project.query.get_or_404(project_id)
    functions = FunctionPoint.query.filter_by(project_id=project_id).all()
    
    issues = validate_completeness(functions)
    
    return jsonify({
        'valid': len(issues) == 0,
        'issues': issues
    })

@app.route('/api/stats')
def api_stats():
    """API: 统计数据"""
    stats = {
        'projects': Project.query.count(),
        'functions': FunctionPoint.query.count(),
        'annotations': Annotation.query.count(),
        'gold': Annotation.query.filter_by(level='gold').count(),
        'silver': Annotation.query.filter_by(level='silver').count(),
        'disputed': Annotation.query.filter_by(level='disputed').count()
    }
    return jsonify(stats)

# 辅助函数
def get_prompt_enhancement():
    """获取动态Prompt增强"""
    # 获取近期高频错误模式
    patterns = ErrorPattern.query.filter_by(is_active=True).order_by(
        ErrorPattern.occurrence_count.desc()
    ).limit(3).all()
    
    enhancement = []
    for pattern in patterns:
        if pattern.prompt_warning:
            enhancement.append(pattern.prompt_warning)
    
    return '\n'.join(enhancement) if enhancement else ''

def apply_domain_rules(recognition_result, domain):
    """应用领域规则"""
    rules = DomainRule.query.filter(
        DomainRule.domain.in_([domain, '通用']),
        DomainRule.is_active == True
    ).order_by(DomainRule.priority.desc()).all()
    
    # 应用规则逻辑（简化版）
    for rule in rules:
        for fp in recognition_result.get('functions', []):
            if rule.trigger_pattern in fp.get('name', ''):
                fp['fp_type'] = rule.fp_type_rule
                fp['complexity'] = rule.complexity_rule
    
    return recognition_result

def save_recognition_result(project_id, result):
    """保存识别结果"""
    # 清空旧结果
    FunctionPoint.query.filter_by(project_id=project_id).delete()
    
    # 保存新结果
    for func_data in result.get('functions', []):
        fp = FunctionPoint(
            project_id=project_id,
            module=func_data.get('module', ''),
            name=func_data.get('name', ''),
            description=func_data.get('description', ''),
            fp_type=func_data.get('fp_type', ''),
            complexity=func_data.get('complexity', 'average'),
            fp_value=calculate_fp(func_data.get('fp_type'), func_data.get('complexity')),
            confidence=func_data.get('confidence', 0.8),
            source='ai'
        )
        db.session.add(fp)
    
    db.session.commit()

def apply_annotation_correction(fp, annotation):
    """应用标注修正"""
    fp.name = annotation.corrected_name
    fp.fp_type = annotation.corrected_type
    fp.complexity = annotation.corrected_complexity
    fp.fp_value = calculate_fp(annotation.corrected_type, annotation.corrected_complexity)

def trigger_learning(annotation):
    """触发学习流程"""
    # 更新错误模式频次
    if annotation.error_type:
        pattern = ErrorPattern.query.filter_by(error_type=annotation.error_type).first()
        if pattern:
            pattern.occurrence_count += 1
            pattern.last_occurrence = datetime.utcnow()
            db.session.commit()
    
    # 创建 RAG 条目（白银级以上）
    if annotation.level in ['gold', 'silver']:
        create_rag_entry(annotation)

def create_rag_entry(annotation):
    """创建 RAG 知识库条目"""
    fp = FunctionPoint.query.get(annotation.function_point_id)
    project = Project.query.get(annotation.project_id)
    
    rag = RAGEntry(
        annotation_id=annotation.id,
        scenario=project.domain or '通用',
        requirement_text=project.raw_requirements[:500] if project.raw_requirements else '',
        correct_fp_type=annotation.corrected_type,
        correct_complexity=annotation.corrected_complexity,
        reasoning=annotation.justification,
        keywords=f"{annotation.corrected_name},{annotation.error_type}",
        domain=project.domain or '通用',
        quality_score=0.9 if annotation.level == 'gold' else 0.8
    )
    db.session.add(rag)
    db.session.commit()

def get_rag_cases(function_name, fp_type, domain):
    """获取 RAG 相关案例"""
    # 简化版：基于关键词匹配
    entries = RAGEntry.query.filter(
        RAGEntry.keywords.contains(function_name) | 
        RAGEntry.domain == domain
    ).order_by(RAGEntry.quality_score.desc()).limit(5).all()
    
    return entries

if __name__ == '__main__':
    # 确保数据目录存在
    os.makedirs('data', exist_ok=True)
    
    with app.app_context():
        db.create_all()
    
    app.run(debug=True, host='0.0.0.0', port=5000)
