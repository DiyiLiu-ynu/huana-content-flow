"""
大模型调用封装

设计要点：
- 统一接口：generate_topics / generate_copy / generate_image_prompts / generate_image
- USE_MOCK=true  时返回假数据（验证流程用）
- USE_MOCK=false 时通过 langchain ChatOpenAI 调阿里云百炼
- 只改这个文件，workflow.py 完全不用动
"""
import json
import os
import config


# ═══════════════════════════════════════════════
#  工具函数
# ═══════════════════════════════════════════════

def _get_llm(temperature: float = 0.7):
    """创建 langchain ChatOpenAI 实例（连接百炼）"""
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=config.LLM_MODEL,
        temperature=temperature,
        max_tokens=None,
        timeout=60,
        max_retries=2,
    )


def _call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
    """统一调用 LLM，返回纯文本"""
    from langchain_core.messages import SystemMessage, HumanMessage
    llm = _get_llm(temperature)
    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ])
    return response.content


def _extract_json(text: str):
    """从 LLM 响应中提取 JSON（处理 markdown 代码块包裹的情况）"""
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    return json.loads(text.strip())


# ═══════════════════════════════════════════════
#  Mock 版本 —— 返回写死的假数据
# ═══════════════════════════════════════════════

def _mock_topics(input_text: str) -> list[dict]:
    return [
        {
            "title": "谷雨雅集：在长安十二时辰遇见最美人间四月天",
            "description": "以谷雨节气为切入点，展现街区雅集活动的文化内涵与沉浸式体验"
        },
        {
            "title": "春末最后一场仪式感 | 谷雨雅集全攻略",
            "description": "攻略类选题，从入园到离园，详细规划游客一天的体验路线"
        },
        {
            "title": "穿越千年，在长安十二时辰过谷雨是什么体验？",
            "description": "沉浸式体验视角，第一人称叙事，带读者感受盛唐谷雨"
        },
        {
            "title": "谷雨时节，NPC邀你赴一场长安雅集",
            "description": "以 NPC 互动为亮点，展现街区角色扮演的趣味性和参与感"
        },
        {
            "title": "汉服打卡指南 | 谷雨限定的长安美学",
            "description": "结合汉服打卡与谷雨节气元素，突出视觉美学与出片攻略"
        },
    ]


def _mock_copy(topic_title: str, input_text: str) -> str:
    return f"""# {topic_title}

谷雨，春季的最后一个节气，意味着寒潮天气基本结束，气温回升加快。古人说"谷雨前后，种瓜点豆"，这是一个充满生机与希望的时节。

而在西安的长安十二时辰主题街区，这个古老的节气被赋予了全新的生命力。

## 走进盛唐的谷雨

踏入街区的那一刻，时光仿佛倒流千年。飞檐斗拱间悬挂着谷雨时节的灯笼，NPC 身着华服穿梭于市井之间，空气中弥漫着茶香与花香。这里不是博物馆，而是一个活生生的盛唐市井。

## 雅集之美

谷雨雅集，是街区为这个节气精心策划的主题活动。所谓雅集，自古便是文人墨客相聚品茗、吟诗作画的高雅聚会。在长安十二时辰，你可以：

🍵 **品一盏谷雨茶**：街区特供的谷雨新茶，由专业茶艺师现场冲泡，茶汤清冽，回味悠长

🎵 **赏一场古乐**：古筝、琵琶、笛箫交织，奏响属于春天的尾声

🎨 **体验非遗技艺**：亲手制作一把团扇，或是学习传统的拓印技艺

🎭 **与 NPC 互动**：街区的 NPC 们换上了谷雨主题服饰，邀请你参与投壶、飞花令等古风游戏

## 汉服打卡攻略

谷雨时节，街区特别增加了牡丹、芍药等花卉元素，配合古色古香的建筑，是汉服打卡的绝佳时机。推荐几个出片点位：

📍 **花萼相辉楼前**：以大面积花卉为背景，适合拍全景
📍 **西市街巷**：灯笼与店铺的烟火气，适合拍人文风
📍 **水边亭台**：倒影与雾气营造的仙境感，适合拍意境照

## 夜游推荐

当夜幕降临，街区的灯光次第亮起，又是另一番景象：

🏮 灯笼许愿：在特制的花灯上写下心愿
🌙 夜间游园：跟随 NPC 的脚步，聆听盛唐的故事
🍜 美食夜市：品尝唐代复原美食与现代创意小吃

谷雨是春天的告别，但在长安十二时辰，这场告别被演绎成了一场盛大的仪式。穿上你最美的汉服，赴一场跨越千年的谷雨之约吧！

> 📍 地址：西安市 · 长安十二时辰主题街区
> 🕐 活动时间：谷雨节气期间
> 💡 建议游玩时长：半天至一天
> 🎫 门票信息：详见官方公众号

#长安十二时辰 #谷雨雅集 #西安旅游 #汉服打卡 #非遗体验 #沉浸式文旅"""


def _mock_image_prompts(copy_content: str) -> list[str]:
    return [
        "长安十二时辰街区全景俯瞰，谷雨时节，古色古香唐代建筑群，灯笼高挂，花卉装饰，穿汉服游客漫步，温暖春日光线，电影质感，4K",
        "谷雨雅集茶道场景，身着唐代服饰的茶艺师在古风亭台中专注泡茶，茶烟袅袅，精致茶具和时令花卉，柔和侧光，中国风美学",
        "汉服少女在长安十二时辰街区打卡拍照，手持团扇半遮面，身后飞檐斗拱和盛开牡丹，微风吹动衣袂，古风写真风格，柔光效果",
        "长安十二时辰夜景全景，灯火辉煌唐代街市，红灯笼映照水面倒影，NPC 与游客桥上互动，层叠古建筑轮廓，梦幻夜游氛围",
        "非遗手工艺特写，巧手在传统木桌上制作精美团扇，矿物颜料毛笔半成品，窗外温暖自然光，匠心之美，微距摄影风格",
    ]


def _mock_image(prompt: str, project_id: int, index: int) -> str:
    """Mock：创建一个占位文本文件，模拟图片"""
    dir_path = os.path.join(config.STORAGE_PATH, f"project_{project_id}")
    os.makedirs(dir_path, exist_ok=True)
    path = os.path.join(dir_path, f"img_{index}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"[Mock Image Placeholder]\n\nPrompt:\n{prompt}")
    return path


# ═══════════════════════════════════════════════
#  真实版本 —— 通过 langchain ChatOpenAI 调百炼
# ═══════════════════════════════════════════════

def _real_topics(input_text: str) -> list[dict]:
    system = (
        "你是资深新媒体内容策划师，专注文化旅游领域。\n"
        "根据用户输入的活动信息，生成5个适合小红书/公众号的内容选题。\n"
        "要求：标题有吸引力，覆盖攻略/体验/美学/文化/趣味不同角度。\n"
        "严格以JSON数组返回，不要输出其他内容：\n"
        '[{"title":"选题标题","description":"2-3句描述"},...]'
    )
    user = f"活动信息：{input_text}"
    result = _call_llm(system, user, temperature=0.8)
    return _extract_json(result)[:5]


def _real_copy(topic_title: str, input_text: str) -> str:
    system = (
        "你是资深新媒体文案写手，擅长文化旅游类内容创作。\n"
        "根据选题和活动信息，撰写约1000字的图文内容文案。\n"
        "要求：适合小红书/公众号发布，文风生动有感染力，"
        "适当使用emoji，段落清晰有小标题，结尾有互动引导。\n"
        "直接输出文案内容，不要输出其他说明。"
    )
    user = f"选题：{topic_title}\n活动信息：{input_text}"
    return _call_llm(system, user, temperature=0.7)


def _real_image_prompts(copy_content: str) -> list[str]:
    system = (
        "根据文案内容，生成3~5个AI图片生成的描述prompt。\n"
        "每个prompt描述一个与文案相关的场景画面，包含风格描述。\n"
        "严格以JSON数组返回，不要输出其他内容：\n"
        '["prompt1","prompt2",...]'
    )
    user = f"文案：\n{copy_content}"
    result = _call_llm(system, user, temperature=0.7)
    return _extract_json(result)


def _real_image(prompt: str, project_id: int, index: int) -> str:
    """
    真实图片生成 —— 当前阶段仍用 mock 占位
    后续接入百炼 wanx 或 DALL-E 时替换这里
    """
    dir_path = os.path.join(config.STORAGE_PATH, f"project_{project_id}")
    os.makedirs(dir_path, exist_ok=True)
    path = os.path.join(dir_path, f"img_{index}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"[待接入真实图片API]\n\nPrompt:\n{prompt}")
    return path


# ═══════════════════════════════════════════════
#  统一入口 —— workflow.py 只调用这 4 个函数
# ═══════════════════════════════════════════════

def generate_topics(input_text: str) -> list[dict]:
    if config.USE_MOCK:
        return _mock_topics(input_text)
    return _real_topics(input_text)


def generate_copy(topic_title: str, input_text: str) -> str:
    if config.USE_MOCK:
        return _mock_copy(topic_title, input_text)
    return _real_copy(topic_title, input_text)


def generate_image_prompts(copy_content: str) -> list[str]:
    if config.USE_MOCK:
        return _mock_image_prompts(copy_content)
    return _real_image_prompts(copy_content)

def generate_image(prompt: str, project_id: int, index: int) -> str:
    if config.USE_MOCK:
        return _mock_image(prompt, project_id, index)
    return _real_image(prompt, project_id, index)