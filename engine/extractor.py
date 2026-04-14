"""
AI智能提取器
实现一次性提取所有信息：情节、实体、关系、教训等
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Optional


class AIExtractor:
    """AI智能提取器 - 一次性提取所有信息"""

    def ai_extract_all(self, user_input: str, ai_context=None) -> Dict:
        """
        AI一次性提取所有信息

        Args:
            user_input: 用户输入文本
            ai_context: AI上下文（如果有的话）

        Returns:
            {
                'episode': {...},
                'entities': [...],
                'relations': [...],
                'lesson': {...} or None,
                'industry_detection': {...},
                'related_world_knowledge': [...],
                'risk_assessment': {...}
            }
        """
        # 如果有AI上下文，使用真实AI提取
        if ai_context:
            return self._real_ai_extraction(user_input, ai_context)

        # 否则使用模拟提取
        return self._simulate_ai_extraction(user_input)

    def _real_ai_extraction(self, user_input: str, ai_context) -> Dict:
        """
        真实AI提取（当有AI上下文时使用）

        这里预留AI接口，实际使用时会调用Claude或其他AI
        """
        prompt = f"""请从以下用户输入中提取所有结构化信息：

用户输入：
{user_input}

请严格按照JSON格式输出（参考设计文档）。
"""

        try:
            result = ai_context.ask_ai(prompt)
            return json.loads(result)
        except Exception as e:
            print(f"⚠️  AI提取失败: {e}，使用降级方案")
            return self._simulate_ai_extraction(user_input)

    def _simulate_ai_extraction(self, user_input: str) -> Dict:
        """
        模拟AI提取（降级方案）

        使用规则和关键词进行基础提取
        """
        # 提取情节
        episode = self._extract_episode(user_input)

        # 提取实体
        entities = self._extract_entities(user_input)

        # 提取关系
        relations = self._extract_relations(user_input, entities)

        # 行业检测
        industry = self._detect_industry(user_input)

        # 风险评估
        risk = self._assess_risk(user_input)

        # 提取教训（如果重要）
        lesson = self._extract_lesson(user_input, episode, risk)

        return {
            'episode': episode,
            'entities': entities,
            'relations': relations,
            'lesson': lesson,
            'industry_detection': industry,
            'related_world_knowledge': [],
            'risk_assessment': risk
        }

    def _extract_episode(self, text: str) -> Dict:
        """提取情节记忆结构"""
        # 时间提取
        timestamp = datetime.now().strftime('%Y-%m-%d')

        # 地点提取
        location_patterns = [
            r'在([^\s，。！？]+?)(?:发生了|遇到了|玩|游|工作)',
            r'去([^\s，。！？]+?)(?:旅游|出差|办事)',
            r'([^\s，。！？]+?)(?:的街道|路|河|山|湖|海边)'
        ]
        location = None
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                location = match.group(1)
                break

        # 天气提取
        weather_keywords = {
            '下雨': '下雨', '下雪': '下雪', '晴天': '晴天',
            '阴天': '阴天', '暴风雪': '暴风雪', '台风': '台风'
        }
        weather = None
        for keyword, value in weather_keywords.items():
            if keyword in text:
                weather = value
                break

        # 人物提取
        persons = []
        person_pattern = r'([^\s，。！？]+?)(?:和我|跟我|一起)'
        matches = re.finditer(person_pattern, text)
        for match in matches:
            persons.append(match.group(1))

        # 事件概括（取前50字符）
        event = text[:50] if len(text) > 50 else text

        # 原因提取
        cause = None
        cause_patterns = [
            r'因为([^\s，。！？]+)',
            r'原因是([^\s，。！？]+)'
        ]
        for pattern in cause_patterns:
            match = re.search(pattern, text)
            if match:
                cause = match.group(1)
                break

        return {
            'timestamp': timestamp,
            'location': location,
            'weather': weather,
            'persons': persons,
            'event': event,
            'cause': cause,
            'content': text
        }

    def _extract_entities(self, text: str) -> List[Dict]:
        """提取实体"""
        entities = []

        # 地点实体
        location_keywords = ['北京', '上海', '广州', '深圳', '西伯利亚', '野外', '河边']
        for keyword in location_keywords:
            if keyword in text:
                entities.append({
                    'type': 'location',
                    'name': keyword,
                    'tags': [f'#{keyword}', '#地点']
                })

        # 天气实体
        weather_keywords = ['下雨', '下雪', '晴天', '阴天', '暴风雪', '台风']
        for keyword in weather_keywords:
            if keyword in text:
                entities.append({
                    'type': 'weather',
                    'name': keyword,
                    'tags': [f'#{keyword}', '#天气']
                })

        # 动作实体
        action_keywords = {
            '开车': 'driving',
            '游泳': 'swimming',
            '工作': 'working',
            '爬山': 'climbing'
        }
        for keyword, action_type in action_keywords.items():
            if keyword in text:
                entities.append({
                    'type': 'action',
                    'name': keyword,
                    'tags': [f'#{keyword}', '#动作']
                })

        # 事件实体
        event_keywords = ['追尾', '撞车', '溺水', '受伤', '事故', '中奖', '升职']
        for keyword in event_keywords:
            if keyword in text:
                entities.append({
                    'type': 'event',
                    'name': keyword,
                    'tags': [f'#{keyword}', '#事件']
                })

        return entities

    def _extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        """提取实体间关系"""
        relations = []

        # 极值关系
        extreme_patterns = {
            '最远': r'([^\s]+)是我去过最远的地方',
            '最冷': r'([^\s]+)是最冷的',
            '最热': r'([^\s]+)是最热的',
            '最好': r'([^\s]+)是最好的'
        }

        for relation_type, pattern in extreme_patterns.items():
            match = re.search(pattern, text)
            if match:
                entity_name = match.group(1)
                relations.append({
                    'from_entity': entity_name,
                    'relation_type': relation_type,
                    'to_entity': None,
                    'to_value': None
                })

        # 因果关系
        cause_pattern = r'因为([^\s]+)，所以([^\s]+)'
        match = re.search(cause_pattern, text)
        if match:
            relations.append({
                'from_entity': match.group(1),
                'relation_type': '导致',
                'to_entity': match.group(2),
                'to_value': None
            })

        return relations

    def _detect_industry(self, text: str) -> Dict:
        """行业检测"""
        industry_keywords = {
            'computer-it': ['代码', '数据库', '服务器', 'Git', '命令', 'API', '程序', '开发'],
            'construction': ['施工', '建筑', '工地', '脚手架', '高空作业'],
            'medical': ['医院', '病人', '药物', '治疗', '诊断'],
            'food-service': ['餐厅', '做饭', '食品', '厨房', '食材'],
            'transportation': ['开车', '交通', '车祸', '驾驶']
        }

        detected = {}
        max_count = 0
        primary = 'general'

        for industry, keywords in industry_keywords.items():
            count = sum(1 for kw in keywords if kw in text)
            if count > max_count:
                max_count = count
                primary = industry

        return {
            'primary_industry': primary if max_count > 0 else 'general',
            'confidence': min(max_count / 3.0, 1.0) if max_count > 0 else 0.5
        }

    def _assess_risk(self, text: str) -> Dict:
        """风险评估"""
        # 危险关键词
        critical_keywords = ['死', '致命', '高压电', '溺水', '坠落', '火灾', '爆炸']
        high_keywords = ['受伤', '事故', '撞', '摔', '烫伤', '中毒']
        medium_keywords = ['差点', '险些', '几乎', '危险']

        danger_keywords = critical_keywords + high_keywords + medium_keywords

        immediate_danger = any(kw in text for kw in critical_keywords)
        has_danger = any(kw in text for kw in danger_keywords)

        # 风险等级
        if immediate_danger:
            level = 'P0'
            reason = '检测到严重安全隐患'
        elif any(kw in text for kw in high_keywords):
            level = 'P1'
            reason = '检测到安全风险'
        elif any(kw in text for kw in medium_keywords):
            level = 'P2'
            reason = '检测到潜在风险'
        else:
            level = 'P3'
            reason = '无明显风险'

        return {
            'level': level,
            'reason': reason,
            'immediate_danger': immediate_danger,
            'safety_keywords': [kw for kw in danger_keywords if kw in text]
        }

    def _extract_lesson(self, text: str, episode: Dict, risk: Dict) -> Optional[Dict]:
        """提取教训规则"""
        # 如果风险等级较低，不提取教训
        if risk['level'] == 'P3':
            return None

        # 构建条件
        condition = {}

        if episode.get('weather'):
            condition['weather'] = episode['weather']

        # 检测动作
        action_keywords = {
            '开车': 'driving',
            '游泳': 'swimming',
            '爬山': 'climbing'
        }
        for keyword, action_type in action_keywords.items():
            if keyword in text:
                condition['action'] = keyword
                break

        # 检测场景
        if '野外' in text:
            condition['location_type'] = '野外'
        elif '生产环境' in text:
            condition['environment'] = 'production'

        # 生成建议
        advice = self._generate_advice(condition, risk['level'])

        return {
            'rule_condition': condition,
            'rule_action': advice,
            'rule_priority': risk['level']
        }

    def _generate_advice(self, condition: Dict, risk_level: str) -> str:
        """生成预警建议"""
        # 预定义建议模板
        advice_templates = {
            ('weather', '下雨', 'action', '开车'): '雨天路滑，减速慢行，增加跟车距离，车速控制在60km/h以下',
            ('action', '游泳', 'location_type', '野外'): '野外水域危险，必须在正规泳池游泳',
            ('environment', 'production'): '生产环境操作需谨慎，提前备份，仔细确认',
        }

        # 查找匹配的建议
        for (k1, v1, k2, v2), advice in advice_templates.items():
            if condition.get(k1) == v1 and condition.get(k2) == v2:
                return advice

        # 默认建议
        if risk_level == 'P0':
            return '存在严重安全风险，请立即采取防护措施'
        elif risk_level == 'P1':
            return '存在安全风险，请注意防范'
        elif risk_level == 'P2':
            return '注意潜在风险，谨慎行事'
        else:
            return '保持警惕，注意安全'