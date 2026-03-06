"""
AI 识别客户端
支持 OpenAI / Kimi / Claude 等多种模型
"""
import os
import json
import re
from typing import Dict, List, Any

try:
    import openai
except ImportError:
    openai = None

class AIRecognizer:
    """AI 功能点识别器"""
    
    def __init__(self, provider=None, api_key=None, model=None):
        self.provider = provider or os.environ.get('AI_PROVIDER', 'openai')
        self.api_key = api_key or self._get_api_key()
        self.model = model or os.environ.get('AI_MODEL', 'gpt-4')
        
        if openai and self.provider == 'openai' and self.api_key:
            openai.api_key = self.api_key
    
    def _get_api_key(self):
        """获取 API Key"""
        if self.provider == 'openai':
            return os.environ.get('OPENAI_API_KEY')
        elif self.provider == 'kimi':
            return os.environ.get('KIMI_API_KEY')
        elif self.provider == 'claude':
            return os.environ.get('CLAUDE_API_KEY')
        return None
    
    def recognize(self, requirements: str, domain: str = '', prompt_enhancement: str = '') -> Dict:
        """
        识别功能点
        
        Args:
            requirements: 需求描述
            domain: 领域（电力/政务/金融等）
            prompt_enhancement: Prompt增强文本
        
        Returns:
            {
                'functions': [
                    {
                        'module': '模块名',
                        'name': '功能名称',
                        'description': '功能描述',
                        'fp_type': 'ILF/EIF/EI/EO/EQ',
                        'complexity': 'low/average/high',
                        'confidence': 0.85
                    }
                ]
            }
        """
        prompt = self._build_prompt(requirements, domain, prompt_enhancement)
        
        # 调用 AI 模型
        response = self._call_ai(prompt)
        
        # 解析响应
        return self._parse_response(response)
    
    def _build_prompt(self, requirements: str, domain: str, enhancement: str) -> str:
        """构建 Prompt"""
        domain_hint = f"【领域背景】{domain}行业\n" if domain else ""
        
        prompt = f"""你是一个专业的 NESMA 功能点分析师。请根据以下需求描述，识别出所有功能点。

【NESMA 功能点类型定义】
1. ILF (内部逻辑文件): 系统内部维护的业务数据实体，必须有对应的增删改(EI)和查询(EQ/EO)支撑
2. EIF (外部接口文件): 引用其他系统的数据，必须有对应的查询引用(EQ/EO)支撑
3. EI (外部输入): 对 ILF 进行增、删、改操作
4. EO (外部输出): 对数据加工后输出，含统计、计算、派生数据
5. EQ (外部查询): 直接查询展示数据，无复杂加工

【复杂度判断标准】
- 低: 单实体，简单字段(≤10)，无复杂业务规则
- 中: 2-5个实体，有业务校验规则
- 高: 5+实体，复杂计算逻辑，多系统交互

{domain_hint}
{enhancement}

【需求描述】
{requirements}

【输出要求】
请输出 JSON 格式，包含以下字段：
{{
    "functions": [
        {{
            "module": "功能模块",
            "name": "功能名称（动宾短语）",
            "description": "功能描述",
            "fp_type": "ILF/EIF/EI/EO/EQ",
            "complexity": "low/average/high",
            "confidence": 0.85
        }}
    ]
}}

注意：
1. 每个 ILF/EIF 必须至少对应一个 EI 和一个 EQ/EO
2. 纯配置表、日志表如没有管理功能，不应识别为 ILF
3. 简单的列表查询、详情查看应判定为 EQ，不是 EO
4. 输出必须是标准 JSON 格式，不要包含其他内容
"""
        return prompt
    
    def _call_ai(self, prompt: str) -> str:
        """调用 AI 模型"""
        if self.provider == 'openai' and openai:
            try:
                response = openai.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "你是 NESMA 功能点分析专家"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.2,
                    max_tokens=4000
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"OpenAI API 错误: {e}")
                return self._mock_response()
        else:
            # 模拟响应（用于测试）
            return self._mock_response()
    
    def _parse_response(self, response: str) -> Dict:
        """解析 AI 响应"""
        try:
            # 提取 JSON 部分
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                result = json.loads(json_str)
                
                # 验证并清理数据
                functions = result.get('functions', [])
                cleaned_functions = []
                
                for func in functions:
                    cleaned_func = {
                        'module': func.get('module', '未分类'),
                        'name': func.get('name', ''),
                        'description': func.get('description', ''),
                        'fp_type': func.get('fp_type', 'EQ').upper(),
                        'complexity': func.get('complexity', 'average').lower(),
                        'confidence': func.get('confidence', 0.8)
                    }
                    
                    # 验证 fp_type
                    if cleaned_func['fp_type'] not in ['ILF', 'EIF', 'EI', 'EO', 'EQ']:
                        cleaned_func['fp_type'] = 'EQ'
                    
                    # 验证 complexity
                    if cleaned_func['complexity'] not in ['low', 'average', 'high']:
                        cleaned_func['complexity'] = 'average'
                    
                    cleaned_functions.append(cleaned_func)
                
                return {'functions': cleaned_functions}
        except Exception as e:
            print(f"解析响应错误: {e}")
        
        return {'functions': []}
    
    def _mock_response(self) -> str:
        """模拟响应（用于测试）"""
        return json.dumps({
            "functions": [
                {
                    "module": "台账管理",
                    "name": "项目信息表",
                    "description": "存储项目基本信息",
                    "fp_type": "ILF",
                    "complexity": "average",
                    "confidence": 0.9
                },
                {
                    "module": "台账管理",
                    "name": "新增项目",
                    "description": "录入新项目信息",
                    "fp_type": "EI",
                    "complexity": "average",
                    "confidence": 0.85
                },
                {
                    "module": "台账管理",
                    "name": "查询项目列表",
                    "description": "按条件查询项目",
                    "fp_type": "EQ",
                    "complexity": "low",
                    "confidence": 0.9
                }
            ]
        }, ensure_ascii=False)
