from pydantic import BaseModel
from typing import Optional


class ProjectCreate(BaseModel):
    input_text: str


class SelectTopicRequest(BaseModel):
    topic_index: int


class ReviewCopyRequest(BaseModel):
    approved: bool
    feedback: Optional[str] = None


class ReviewImagesRequest(BaseModel):
    approved: bool
    feedback: Optional[str] = None