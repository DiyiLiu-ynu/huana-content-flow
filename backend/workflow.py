from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver
import llm_client


class ContentState(TypedDict):
    project_id: int
    input_text: str
    topics: list[dict]
    selected_topic_index: int
    copy_content: str
    copy_version: int
    copy_approved: bool
    images: list[dict]
    images_approved: bool
    current_step: str


def node_generate_topics(state: ContentState) -> dict:
    print(f"[节点1] 生成选题，输入: {state['input_text'][:40]}...")
    topics = llm_client.generate_topics(state["input_text"])
    return {
        "topics": topics,
        "current_step": "selecting_topic",
    }


def node_select_topic(state: ContentState) -> dict:
    print("[节点2] 等待人工选择选题...")
    human_input = interrupt({
        "step": "select_topic",
        "message": "AI 已生成 5 个选题，请选择一个",
        "topics": state["topics"],
    })

    selected_index = human_input["topic_index"]
    print(f"[节点2] 人工选择了第 {selected_index} 个选题")
    return {
        "selected_topic_index": selected_index,
        "current_step": "generating_copy",
    }


def node_generate_copy(state: ContentState) -> dict:
    topic = state["topics"][state["selected_topic_index"]]
    print(f"[节点3] 生成文案，选题: {topic['title'][:30]}...")
    copy_content = llm_client.generate_copy(topic["title"], state["input_text"])
    version = state.get("copy_version", 0) + 1
    return {
        "copy_content": copy_content,
        "copy_version": version,
        "copy_approved": False,
        "current_step": "reviewing_copy",
    }


def node_review_copy(state: ContentState) -> dict:
    topic = state["topics"][state["selected_topic_index"]]
    print(f"[节点4] 等待人工审核文案 (v{state['copy_version']})...")
    human_input = interrupt({
        "step": "review_copy",
        "message": f"请审核 AI 生成的文案（第{state['copy_version']}版）",
        "topic_title": topic["title"],
        "copy_content": state["copy_content"],
        "version": state["copy_version"],
    })

    approved = human_input["approved"]
    print(f"[节点4] 文案审核: {'通过' if approved else '拒绝，将重新生成'}")
    return {
        "copy_approved": approved,
        "current_step": "copy_decided",
    }


def route_after_copy(state: ContentState) -> str:
    if state["copy_approved"]:
        return "generate_images"
    return "generate_copy"


def node_generate_images(state: ContentState) -> dict:
    print("[节点5] 生成图片描述和图片...")
    prompts = llm_client.generate_image_prompts(state["copy_content"])

    images = []
    for i, prompt in enumerate(prompts):
        print(f"[节点5]   生成第 {i + 1}/{len(prompts)} 张图片...")
        path = llm_client.generate_image(prompt, state["project_id"], i)
        images.append({"prompt": prompt, "path": path})

    return {
        "images": images,
        "images_approved": False,
        "current_step": "reviewing_images",
    }


def node_review_images(state: ContentState) -> dict:
    print("[节点6] 等待人工审核图片...")
    human_input = interrupt({
        "step": "review_images",
        "message": "请审核 AI 生成的图片",
        "images": state["images"],
    })

    approved = human_input["approved"]
    print(f"[节点6] 图片审核: {'通过' if approved else '拒绝，将重新生成'}")
    return {
        "images_approved": approved,
        "current_step": "images_decided",
    }


def route_after_images(state: ContentState) -> str:
    if state["images_approved"]:
        return "export"
    return "generate_images"


def node_export(state: ContentState) -> dict:
    print("[节点7] 内容生成完成！")
    return {
        "current_step": "completed",
    }


def build_graph():
    builder = StateGraph(ContentState)

    builder.add_node("generate_topics",  node_generate_topics)
    builder.add_node("select_topic",     node_select_topic)
    builder.add_node("generate_copy",    node_generate_copy)
    builder.add_node("review_copy",      node_review_copy)
    builder.add_node("generate_images",  node_generate_images)
    builder.add_node("review_images",    node_review_images)
    builder.add_node("export",           node_export)

    builder.add_edge(START,              "generate_topics")
    builder.add_edge("generate_topics",  "select_topic")
    builder.add_edge("select_topic",     "generate_copy")
    builder.add_edge("generate_copy",    "review_copy")
    builder.add_edge("generate_images",  "review_images")
    builder.add_edge("export",           END)

    builder.add_conditional_edges(
        "review_copy",
        route_after_copy,
        {
            "generate_images": "generate_images",
            "generate_copy":   "generate_copy",
        },
    )

    builder.add_conditional_edges(
        "review_images",
        route_after_images,
        {
            "export":          "export",
            "generate_images": "generate_images",
        },
    )

    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


_graph = None


def _get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def _config(project_id: int) -> dict:
    return {"configurable": {"thread_id": f"project_{project_id}"}}


def start(project_id: int, input_text: str) -> dict:
    graph = _get_graph()
    initial_state = {
        "project_id": project_id,
        "input_text": input_text,
        "topics": [],
        "selected_topic_index": -1,
        "copy_content": "",
        "copy_version": 0,
        "copy_approved": False,
        "images": [],
        "images_approved": False,
        "current_step": "start",
    }
    return graph.invoke(initial_state, _config(project_id))


def resume(project_id: int, human_input: dict) -> dict:
    graph = _get_graph()
    return graph.invoke(Command(resume=human_input), _config(project_id))


def get_state(project_id: int) -> dict | None:
    graph = _get_graph()
    snapshot = graph.get_state(_config(project_id))
    if snapshot and snapshot.values:
        return snapshot.values
    return None