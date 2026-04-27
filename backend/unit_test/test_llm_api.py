"""
LLM API 单元测试

运行方式：
    cd huana-content-flow/backend
    python -m pytest unit_test/test_llm_api.py -v

测试内容：
    1. 基础连通性 —— 能不能连上百炼
    2. 选题生成   —— 返回 5 个 JSON 选题
    3. 文案生成   —— 返回非空文案
    4. 图片描述   —— 返回 JSON 数组
"""
import sys
import os
import json

# 把 backend 目录加到 Python 路径，这样能 import 项目里的模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


# ═══════════════════════════════════════════════
#  测试 1：基础连通性
# ═══════════════════════════════════════════════

class TestLLMConnection:
    """测试能否成功调用百炼 API"""

    def test_basic_connection(self):
        """最简单的调用：发一句话，收到回复"""
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage

        llm = ChatOpenAI(
            model="qwen-plus",
            temperature=0,
            max_retries=2,
        )
        response = llm.invoke([HumanMessage(content="你好，请回复'连接成功'")])

        assert response.content is not None
        assert len(response.content) > 0
        print(f"\n  ✓ 基础连通性测试通过")
        print(f"    模型回复: {response.content[:50]}")

    def test_streaming(self):
        """测试流式输出是否正常"""
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage

        llm = ChatOpenAI(model="qwen-plus", temperature=0)
        chunks = []
        for chunk in llm.stream([HumanMessage(content="用一句话介绍西安")]):
            chunks.append(chunk.content)

        full_text = "".join(chunks)
        assert len(full_text) > 0
        print(f"\n  ✓ 流式输出测试通过")
        print(f"    收到 {len(chunks)} 个 chunk，总长 {len(full_text)} 字符")


# ═══════════════════════════════════════════════
#  测试 2：选题生成
# ═══════════════════════════════════════════════

class TestTopicGeneration:
    """测试选题生成功能"""

    def test_generate_topics(self):
        """生成 5 个选题，验证返回格式"""
        import llm_client

        input_text = "谷雨时节，长安十二时辰街区举办雅集活动，包含茶道、古乐、汉服打卡、非遗体验"
        topics = llm_client.generate_topics(input_text)

        # 基本结构检查
        assert isinstance(topics, list), "返回值应该是列表"
        assert len(topics) == 5, f"应该返回5个选题，实际返回{len(topics)}个"

        # 每个选题的字段检查
        for i, topic in enumerate(topics):
            assert "title" in topic, f"第{i+1}个选题缺少 title 字段"
            assert "description" in topic, f"第{i+1}个选题缺少 description 字段"
            assert len(topic["title"]) > 5, f"第{i+1}个选题标题太短: {topic['title']}"

        print(f"\n  ✓ 选题生成测试通过")
        for i, t in enumerate(topics):
            print(f"    {i+1}. {t['title']}")


# ═══════════════════════════════════════════════
#  测试 3：文案生成
# ═══════════════════════════════════════════════

class TestCopyGeneration:
    """测试文案生成功能"""

    def test_generate_copy(self):
        """生成文案，验证长度和基本内容"""
        import llm_client

        topic_title = "谷雨雅集：在长安十二时辰遇见最美人间四月天"
        input_text = "谷雨时节，长安十二时辰街区举办雅集活动"
        copy = llm_client.generate_copy(topic_title, input_text)

        assert isinstance(copy, str), "返回值应该是字符串"
        assert len(copy) > 200, f"文案太短，只有{len(copy)}字，期望至少200字"
        print(f"\n  ✓ 文案生成测试通过")
        print(f"    文案长度: {len(copy)} 字符")
        print(f"    开头预览: {copy[:80]}...")


# ═══════════════════════════════════════════════
#  测试 4：图片描述生成
# ═══════════════════════════════════════════════

class TestImagePromptGeneration:
    """测试图片描述生成功能"""

    def test_generate_image_prompts(self):
        """生成图片描述，验证返回格式"""
        import llm_client

        sample_copy = (
            "# 谷雨雅集\n\n"
            "谷雨时节，长安十二街区举办雅集活动。"
            "游客可以体验茶道、古乐演奏、汉服打卡和非遗手作。"
            "夜幕降临后，灯笼亮起，又是另一番景象。"
        )
        prompts = llm_client.generate_image_prompts(sample_copy)

        assert isinstance(prompts, list), "返回值应该是列表"
        assert 3 <= len(prompts) <= 5, f"应该返回3~5个prompt，实际返回{len(prompts)}个"

        for i, p in enumerate(prompts):
            assert isinstance(p, str), f"第{i+1}个prompt应该是字符串"
            assert len(p) > 10, f"第{i+1}个prompt太短: {p}"

        print(f"\n  ✓ 图片描述生成测试通过")
        for i, p in enumerate(prompts):
            print(f"    {i+1}. {p[:60]}...")


# ═══════════════════════════════════════════════
#  测试 5：Mock 模式（确保 mock 正常工作）
# ═══════════════════════════════════════════════

class TestMockMode:
    """测试 mock 模式（强制使用 mock 数据）"""

    def test_mock_topics(self):
        """Mock 模式下选题生成"""
        import config
        import llm_client

        original = config.USE_MOCK
        config.USE_MOCK = True
        try:
            topics = llm_client.generate_topics("测试输入")
            assert len(topics) == 5
            assert topics[0]["title"] == "谷雨雅集：在长安十二时辰遇见最美人间四月天"
            print(f"\n  ✓ Mock 选题测试通过")
        finally:
            config.USE_MOCK = original

    def test_mock_copy(self):
        """Mock 模式下文案生成"""
        import config
        import llm_client

        original = config.USE_MOCK
        config.USE_MOCK = True
        try:
            copy = llm_client.generate_copy("测试选题", "测试输入")
            assert len(copy) > 100
            print(f"\n  ✓ Mock 文案测试通过")
        finally:
            config.USE_MOCK = original