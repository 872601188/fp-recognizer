"""
功能点计算与校验工具
"""
from typing import List, Dict, Any

# NESMA 复杂度权重矩阵
COMPLEXITY_WEIGHTS = {
    'ILF': {'low': 7, 'average': 10, 'high': 15},
    'EIF': {'low': 5, 'average': 7, 'high': 10},
    'EI': {'low': 3, 'average': 4, 'high': 6},
    'EO': {'low': 4, 'average': 5, 'high': 7},
    'EQ': {'low': 3, 'average': 4, 'high': 6}
}

def calculate_fp(fp_type: str, complexity: str) -> int:
    """
    计算功能点数值
    
    Args:
        fp_type: ILF/EIF/EI/EO/EQ
        complexity: low/average/high
    
    Returns:
        功能点数值
    """
    fp_type = fp_type.upper()
    complexity = complexity.lower()
    
    if fp_type in COMPLEXITY_WEIGHTS and complexity in COMPLEXITY_WEIGHTS[fp_type]:
        return COMPLEXITY_WEIGHTS[fp_type][complexity]
    
    return 0

def calculate_total_fp(functions: List[Dict]) -> Dict[str, Any]:
    """
    计算总功能点
    
    Args:
        functions: 功能点列表
    
    Returns:
        {
            'total': 总功能点,
            'ilf': ILF功能点,
            'eif': EIF功能点,
            'ei': EI功能点,
            'eo': EO功能点,
            'eq': EQ功能点,
            'ilf_count': ILF数量,
            'eif_count': EIF数量,
            'ei_count': EI数量,
            'eo_count': EO数量,
            'eq_count': EQ数量
        }
    """
    result = {
        'total': 0,
        'ilf': 0, 'eif': 0, 'ei': 0, 'eo': 0, 'eq': 0,
        'ilf_count': 0, 'eif_count': 0, 'ei_count': 0, 'eo_count': 0, 'eq_count': 0
    }
    
    for func in functions:
        fp_type = func.get('fp_type', '').upper()
        complexity = func.get('complexity', 'average').lower()
        fp_value = calculate_fp(fp_type, complexity)
        
        result['total'] += fp_value
        
        if fp_type == 'ILF':
            result['ilf'] += fp_value
            result['ilf_count'] += 1
        elif fp_type == 'EIF':
            result['eif'] += fp_value
            result['eif_count'] += 1
        elif fp_type == 'EI':
            result['ei'] += fp_value
            result['ei_count'] += 1
        elif fp_type == 'EO':
            result['eo'] += fp_value
            result['eo_count'] += 1
        elif fp_type == 'EQ':
            result['eq'] += fp_value
            result['eq_count'] += 1
    
    return result

def validate_completeness(functions: List[Any]) -> List[Dict]:
    """
    验证功能点完整性
    
    校验规则：
    1. 每个 ILF 至少对应 1 个 EI
    2. 每个 ILF 至少对应 1 个 EQ 或 EO
    3. 每个 EIF 至少对应 1 个 EQ 或 EO
    4. 没有孤立的数据功能
    
    Args:
        functions: 功能点对象列表
    
    Returns:
        问题列表
    """
    issues = []
    
    # 分类功能点
    ilfs = [f for f in functions if f.fp_type == 'ILF']
    eifs = [f for f in functions if f.fp_type == 'EIF']
    eis = [f for f in functions if f.fp_type == 'EI']
    eos = [f for f in functions if f.fp_type == 'EO']
    eqs = [f for f in functions if f.fp_type == 'EQ']
    
    # 校验每个 ILF
    for ilf in ilfs:
        # 检查是否有对应的 EI
        has_ei = any(ilf.name in ei.name or ei.name in ilf.name for ei in eis)
        if not has_ei:
            issues.append({
                'type': 'missing_ei',
                'severity': 'error',
                'function_id': ilf.id,
                'function_name': ilf.name,
                'message': f'ILF "{ilf.name}" 没有对应的 EI（增删改操作）'
            })
        
        # 检查是否有对应的 EQ 或 EO
        has_query = any(ilf.name in q.name or q.name in ilf.name for q in (eos + eqs))
        if not has_query:
            issues.append({
                'type': 'missing_query',
                'severity': 'error',
                'function_id': ilf.id,
                'function_name': ilf.name,
                'message': f'ILF "{ilf.name}" 没有对应的 EQ/EO（查询操作）'
            })
    
    # 校验每个 EIF
    for eif in eifs:
        # 检查是否有对应的 EQ 或 EO
        has_query = any(eif.name in q.name or q.name in eif.name for q in (eos + eqs))
        if not has_query:
            issues.append({
                'type': 'missing_query',
                'severity': 'error',
                'function_id': eif.id,
                'function_name': eif.name,
                'message': f'EIF "{eif.name}" 没有对应的 EQ/EO（引用查询）'
            })
    
    # 检查孤立的数据功能
    data_functions = ilfs + eifs
    transaction_functions = eis + eos + eqs
    
    for df in data_functions:
        is_related = any(
            df.name in tf.name or tf.name in df.name or
            df.module == tf.module
            for tf in transaction_functions
        )
        if not is_related:
            issues.append({
                'type': 'isolated_data',
                'severity': 'warning',
                'function_id': df.id,
                'function_name': df.name,
                'message': f'"{df.name}" 可能是孤立的数据功能，未找到明显的事务支撑'
            })
    
    return issues

def estimate_by_method(method: str, counts: Dict[str, int]) -> int:
    """
    按不同方法估算功能点
    
    Args:
        method: indicative/estimated/detailed
        counts: {ilf, eif, ei, eo, eq}
    
    Returns:
        估算功能点
    """
    if method == 'indicative':
        # 预估法: 35*ILF + 15*EIF
        return 35 * counts.get('ilf', 0) + 15 * counts.get('eif', 0)
    
    elif method == 'estimated':
        # 估算法: 7*ILF + 5*EIF + 4*EI + 5*EO + 4*EQ
        # 假设数据功能复杂度=低，事务功能复杂度=中
        return (
            7 * counts.get('ilf', 0) +
            5 * counts.get('eif', 0) +
            4 * counts.get('ei', 0) +
            5 * counts.get('eo', 0) +
            4 * counts.get('eq', 0)
        )
    
    else:  # detailed
        # 详细法需要逐个计算
        return 0

def calculate_kappa(annotations1: List, annotations2: List) -> float:
    """
    计算 Cohen's Kappa 系数（评估专家间一致性）
    
    Args:
        annotations1: 专家1的标注列表
        annotations2: 专家2的标注列表
    
    Returns:
        Kappa 值 (-1 到 1)
    """
    if len(annotations1) != len(annotations2) or len(annotations1) == 0:
        return 0.0
    
    # 简化的 Kappa 计算（基于是否一致）
    agreements = sum(1 for a1, a2 in zip(annotations1, annotations2) 
                     if a1.corrected_type == a2.corrected_type)
    
    po = agreements / len(annotations1)  # 观察一致性
    
    # 简化计算，假设随机一致性为 0.2
    pe = 0.2
    
    kappa = (po - pe) / (1 - pe) if (1 - pe) != 0 else 0
    
    return round(kappa, 2)
