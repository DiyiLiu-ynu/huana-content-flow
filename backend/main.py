from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import workflow
import models
import schemas
from database import SessionLocal, init_db
from config import STORAGE_PATH


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print("=" * 50)
    print("  华纳文化 · 自媒体内容生成平台")
    print("  API 文档: http://localhost:8000/docs")
    print("=" * 50)
    yield


app = FastAPI(
    title="华纳文化 · 自媒体内容生成平台",
    description="输入活动短文本 → AI选题 → AI文案 → AI配图 → 导出发布",
    version="0.1.0",
    lifespan=lifespan,
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/storage", StaticFiles(directory="storage"), name="storage")

# 挂载前端静态文件
import os
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/app", StaticFiles(directory=frontend_dir, html=True), name="frontend")


def _save_topics_to_db(project_id: int, topics: list[dict]):
    db = SessionLocal()
    try:
        for t in topics:
            db.add(models.Topic(
                project_id=project_id,
                title=t["title"],
                description=t["description"],
            ))
        db.commit()
    finally:
        db.close()


def _save_copy_to_db(project_id: int, topic_index: int, content: str, version: int):
    db = SessionLocal()
    try:
        topics = db.query(models.Topic).filter(
            models.Topic.project_id == project_id
        ).order_by(models.Topic.id).all()
        if topic_index < len(topics):
            db.add(models.Copy(
                topic_id=topics[topic_index].id,
                content=content,
                version=version,
            ))
            db.commit()
    finally:
        db.close()


def _save_images_to_db(project_id: int, topic_index: int, images: list[dict]):
    db = SessionLocal()
    try:
        topics = db.query(models.Topic).filter(
            models.Topic.project_id == project_id
        ).order_by(models.Topic.id).all()
        if topic_index >= len(topics):
            return
        copy = db.query(models.Copy).filter(
            models.Copy.topic_id == topics[topic_index].id
        ).order_by(models.Copy.version.desc()).first()
        if copy:
            for i, img in enumerate(images):
                db.add(models.Image(
                    copy_id=copy.id,
                    order_index=i,
                    prompt=img["prompt"],
                    image_path=img["path"],
                ))
            db.commit()
    finally:
        db.close()


def _mark_topic_selected(project_id: int, topic_index: int):
    db = SessionLocal()
    try:
        topics = db.query(models.Topic).filter(
            models.Topic.project_id == project_id
        ).order_by(models.Topic.id).all()
        for i, t in enumerate(topics):
            t.is_selected = (i == topic_index)
        db.commit()
    finally:
        db.close()


def _build_response(state: dict) -> dict:
    step = state.get("current_step", "unknown")

    messages = {
        "selecting_topic":  "AI 已生成 5 个选题，请选择一个",
        "generating_copy":  "正在生成文案...",
        "reviewing_copy":   "AI 已生成文案，请审核",
        "reviewing_images": "AI 已生成图片，请审核",
        "completed":        "内容生成完成！可导出使用",
    }

    resp = {
        "project_id": state["project_id"],
        "current_step": step,
        "message": messages.get(step, step),
    }

    if step == "selecting_topic":
        resp["topics"] = [
            {"index": i, "title": t["title"], "description": t["description"]}
            for i, t in enumerate(state["topics"])
        ]

    if step in ("reviewing_copy", "completed"):
        resp["copy_content"] = state["copy_content"]
        resp["copy_version"] = state["copy_version"]

    if step in ("reviewing_images", "completed"):
        resp["images"] = [
            {"index": i, "prompt": img["prompt"], "path": img["path"]}
            for i, img in enumerate(state["images"])
        ]

    return resp


@app.get("/")
def root():
    return {
        "name": "华纳文化 · 自媒体内容生成平台",
        "docs": "http://localhost:8000/docs",
    }


@app.post("/api/projects")
def create_project(req: schemas.ProjectCreate):
    db = SessionLocal()
    try:
        project = models.Project(input_text=req.input_text, status="in_progress")
        db.add(project)
        db.commit()
        db.refresh(project)
        project_id = project.id
        project.thread_id = f"project_{project_id}"
        db.commit()
    finally:
        db.close()

    try:
        state = workflow.start(project_id, req.input_text)
    except Exception as e:
        raise HTTPException(500, f"工作流启动失败: {e}")

    if state.get("topics"):
        _save_topics_to_db(project_id, state["topics"])

    return _build_response(state)


@app.get("/api/projects")
def list_projects():
    db = SessionLocal()
    try:
        projects = db.query(models.Project).order_by(models.Project.id.desc()).all()
        return [
            {
                "id": p.id,
                "input_text": p.input_text[:80] + "..." if len(p.input_text) > 80 else p.input_text,
                "status": p.status,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in projects
        ]
    finally:
        db.close()


@app.get("/api/projects/{project_id}")
def get_project(project_id: int):
    state = workflow.get_state(project_id)
    if state is None:
        raise HTTPException(404, "项目不存在或工作流状态已丢失（服务器可能重启过）")
    return _build_response(state)


@app.post("/api/projects/{project_id}/select-topic")
def select_topic(project_id: int, req: schemas.SelectTopicRequest):
    if not 0 <= req.topic_index <= 4:
        raise HTTPException(400, "topic_index 必须在 0~4 之间")

    state = workflow.get_state(project_id)
    if state is None:
        raise HTTPException(404, "项目不存在或工作流状态已丢失")
    if state["current_step"] != "selecting_topic":
        raise HTTPException(400, f"当前处于 '{state['current_step']}' 阶段，不在选题阶段")

    _mark_topic_selected(project_id, req.topic_index)

    try:
        state = workflow.resume(project_id, {"topic_index": req.topic_index})
    except Exception as e:
        raise HTTPException(500, f"工作流恢复失败: {e}")

    if state.get("copy_content"):
        _save_copy_to_db(
            project_id,
            state["selected_topic_index"],
            state["copy_content"],
            state["copy_version"],
        )

    return _build_response(state)


@app.post("/api/projects/{project_id}/review-copy")
def review_copy(project_id: int, req: schemas.ReviewCopyRequest):
    state = workflow.get_state(project_id)
    if state is None:
        raise HTTPException(404, "项目不存在或工作流状态已丢失")
    if state["current_step"] != "reviewing_copy":
        raise HTTPException(400, f"当前处于 '{state['current_step']}' 阶段，不在文案审核阶段")

    try:
        state = workflow.resume(project_id, {"approved": req.approved})
    except Exception as e:
        raise HTTPException(500, f"工作流恢复失败: {e}")

    if not req.approved and state.get("copy_content"):
        _save_copy_to_db(
            project_id,
            state["selected_topic_index"],
            state["copy_content"],
            state["copy_version"],
        )

    if req.approved and state.get("images"):
        _save_images_to_db(project_id, state["selected_topic_index"], state["images"])

    return _build_response(state)


@app.post("/api/projects/{project_id}/review-images")
def review_images(project_id: int, req: schemas.ReviewImagesRequest):
    state = workflow.get_state(project_id)
    if state is None:
        raise HTTPException(404, "项目不存在或工作流状态已丢失")
    if state["current_step"] != "reviewing_images":
        raise HTTPException(400, f"当前处于 '{state['current_step']}' 阶段，不在图片审核阶段")

    try:
        state = workflow.resume(project_id, {"approved": req.approved})
    except Exception as e:
        raise HTTPException(500, f"工作流恢复失败: {e}")

    if not req.approved and state.get("images"):
        _save_images_to_db(project_id, state["selected_topic_index"], state["images"])

    if req.approved:
        db = SessionLocal()
        try:
            project = db.query(models.Project).get(project_id)
            if project:
                project.status = "completed"
                db.commit()
        finally:
            db.close()

    return _build_response(state)


@app.get("/api/projects/{project_id}/export")
def export_project(project_id: int):
    state = workflow.get_state(project_id)
    if state is None:
        raise HTTPException(404, "项目不存在")
    if state["current_step"] != "completed":
        raise HTTPException(400, f"项目尚未完成（当前: {state['current_step']}）")

    topic = state["topics"][state["selected_topic_index"]]
    return {
        "project_id": project_id,
        "topic_title": topic["title"],
        "copy_for_wechat": state["copy_content"],
        "images_for_xiaohongshu": [img["path"] for img in state["images"]],
    }