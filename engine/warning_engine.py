"""
预警引擎
实现场景检测、教训匹配和预警生成
"""

from typing import List, Dict
import json


class WarningEngine:
    """预警引擎"""

    def __init__(self):
        """初始化预警引擎"""
        # 预警级别阈值
        self.level_thresholds = {
            'P0': 8.0,   # 生命危险
            'P1': 6.0,   # 安全风险
            'P2': 3.0,   # 一般建议
            'P3': 0.0    # 参考信息
        }

    def detect_scenario(self, text: str, extractor=None) -> Dict:
        """
        场景检测

        Args:
            text: 用户输入文本
            extractor: 提取器实例（可选）

        Returns:
            {
                'entities': [...],
                'risk_level': 'P0'/'P1'/'P2'/'P3',
                'keywords': [...]
            }
        """
        # 如果有提取器，使用提取器提取实体
        if extractor:
            extracted = extractor.ai_extract_all(text)
            entities = extracted.get('entities', [])
            risk = extracted.get('risk_assessment', {})
            return {
                'entities': entities,
                'risk_level': risk.get('level', 'P3'),
                'keywords': risk.get('safety_keywords', [])
            }

        # 否则使用简单关键词检测
        return self._simple_scenario_detection(text)

    def _simple_scenario_detection(self, text: str) -> Dict:
        """简单场景检测（降级方案）"""
        entities = []
        keywords = []

        # 检测关键词
        entity_keywords = {
            '下雨': {'type': 'weather', 'value': '下雨'},
            '开车': {'type': 'action', 'value': '开车'},
            '游泳': {'type': 'action', 'value': '游泳'},
            '野外': {'type': 'location_type', 'value': '野外'},
        }

        for keyword, entity_data in entity_keywords.items():
            if keyword in text:
                entities.append({
                    'type': entity_data['type'],
                    'value': entity_data['value']
                })
                keywords.append(keyword)

        # 风险评估
        risk_level = self._assess_text_risk(text)

        return {
            'entities': entities,
            'risk_level': risk_level,
            'keywords': keywords
        }

    def _assess_text_risk(self, text: str) -> str:
        """评估文本风险等级"""
        # 严重风险关键词
        critical_words = ['死', '致命', '高压电', '溺水', '坠落']
        if any(word in text for word in critical_words):
            return 'P0'

        # 高风险关键词
        high_words = ['受伤', '事故', '撞', '摔', '烫伤']
        if any(word in text for word in high_words):
            return 'P1'

        # 中风险关键词
        medium_words = ['差点', '险些', '几乎', '危险']
        if any(word in text for word in medium_words):
            return 'P2'

        return 'P3'

    def generate_warning(self, scenario: Dict,
                        matched_lessons: List[Dict],
                        related_episodes: List[Dict] = None) -> Dict:
        """
        生成预警

        Args:
            scenario: 场景信息
            matched_lessons: 匹配的教训列表
            related_episodes: 相关情节记忆（可选）

        Returns:
            {
                'level': 'P0'/'P1'/'P2'/'P3',
                'title': '预警标题',
                'suggestions': [...],
                'related_episodes': [...],
                'importance_score': float
            }
        """
        # 确定预警级别
        if matched_lessons:
            max_importance = max([abs(l.get('importance', 0)) for l in matched_lessons])
            level = self._importance_to_level(max_importance)
        else:
            level = scenario.get('risk_level', 'P3')

        # 生成标题
        title = self._generate_title(scenario)

        # 生成建议
        suggestions = []
        for lesson in matched_lessons[:3]:  # 最多3条建议
            suggestions.append({
                'advice': lesson.get('rule_action', ''),
                'source': lesson.get('source_episode_id'),
                'importance': lesson.get('importance', 0),
                'match_score': lesson.get('match_score', 0)
            })

        # 如果没有匹配的教训，生成通用建议
        if not suggestions:
            suggestions = self._generate_generic_suggestions(scenario)

        # 计算重要性分数
        importance_score = max([l.get('importance', 0) for l in matched_lessons]) if matched_lessons else 0

        return {
            'level': level,
            'title': title,
            'suggestions': suggestions,
            'related_episodes': related_episodes[:3] if related_episodes else [],
            'importance_score': importance_score
        }

    def _importance_to_level(self, importance: float) -> str:
        """将重要性转换为预警级别"""
        abs_imp = abs(importance)

        if abs_imp >= self.level_thresholds['P0']:
            return 'P0'
        elif abs_imp >= self.level_thresholds['P1']:
            return 'P1'
        elif abs_imp >= self.level_thresholds['P2']:
            return 'P2'
        else:
            return 'P3'

    def _generate_title(self, scenario: Dict) -> str:
        """生成预警标题"""
        entities = scenario.get('entities', [])

        if not entities:
            return "安全提醒"

        # 提取实体值
        keywords = [e.get('value', '') for e in entities if e.get('value')]
        if keywords:
            return f"{' '.join(keywords[:3])} 安全提醒"

        return "安全提醒"

    def _generate_generic_suggestions(self, scenario: Dict) -> List[Dict]:
        """生成通用建议（当没有匹配教训时）"""
        entities = scenario.get('entities', [])
        risk_level = scenario.get('risk_level', 'P3')

        suggestions = []

        # 根据实体类型生成建议
        for entity in entities:
            entity_type = entity.get('type')
            value = entity.get('value')

            if entity_type == 'weather' and value == '下雨':
                suggestions.append({
                    'advice': '雨天注意安全，减速慢行',
                    'source': '通用安全知识',
                    'importance': 6.0
                })
            elif entity_type == 'action' and value == '开车':
                suggestions.append({
                    'advice': '驾驶时遵守交通规则，注意安全',
                    'source': '通用安全知识',
                    'importance': 7.0
                })
            elif entity_type == 'action' and value == '游泳':
                suggestions.append({
                    'advice': '游泳需在正规泳池，注意安全',
                    'source': '通用安全知识',
                    'importance': 8.0
                })

        # 如果没有生成任何建议，添加通用建议
        if not suggestions:
            if risk_level == 'P0':
                suggestions.append({
                    'advice': '检测到严重安全隐患，请立即采取防护措施',
                    'source': '系统提醒',
                    'importance': 9.0
                })
            else:
                suggestions.append({
                    'advice': '注意安全，谨慎行事',
                    'source': '系统提醒',
                    'importance': 5.0
                })

        return suggestions

    def prioritize_warnings(self, warnings: List[Dict]) -> List[Dict]:
        """
        预警优先级排序

        Args:
            warnings: 预警列表

        Returns:
            排序后的预警列表
        """
        # 定义级别优先级
        level_priority = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}

        # 按级别和重要性排序
        sorted_warnings = sorted(
            warnings,
            key=lambda w: (
                level_priority.get(w.get('level', 'P3'), 3),
                -w.get('importance_score', 0)
            )
        )

        return sorted_warnings

    def format_warning_message(self, warning: Dict) -> str:
        """
        格式化预警消息

        Args:
            warning: 预警数据

        Returns:
            格式化的消息文本
        """
        level = warning.get('level', 'P3')
        title = warning.get('title', '安全提醒')
        suggestions = warning.get('suggestions', [])

        # 预警级别emoji
        level_emoji = {
            'P0': '⚠️⚠️⚠️',
            'P1': '⚠️⚠️',
            'P2': '⚠️',
            'P3': 'ℹ️'
        }

        # 构建消息
        lines = [
            f"\n{level_emoji.get(level, 'ℹ️')} 【{title}】",
            f"风险等级: {level}"
        ]

        # 添加建议
        if suggestions:
            lines.append("\n建议:")
            for i, suggestion in enumerate(suggestions, 1):
                lines.append(f"  {i}. {suggestion['advice']}")
                if suggestion.get('importance'):
                    lines.append(f"     (重要性: {suggestion['importance']})")

        # 添加相关记忆
        related = warning.get('related_episodes', [])
        if related:
            lines.append(f"\n相关记忆: {len(related)} 条")

        return '\n'.join(lines)