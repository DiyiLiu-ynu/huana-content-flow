from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    input_text = Column(Text, nullable=False)
    status = Column(String(50), default="in_progress")
    thread_id = Column(String(100), unique=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    topics = relationship("Topic", back_populates="project", cascade="all, delete-orphan")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    is_selected = Column(Boolean, default=False)

    project = relationship("Project", back_populates="topics")
    copies = relationship("Copy", back_populates="topic", cascade="all, delete-orphan")


class Copy(Base):
    __tablename__ = "copies"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    content = Column(Text, nullable=False)
    version = Column(Integer, default=1)
    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    topic = relationship("Topic", back_populates="copies")
    images = relationship("Image", back_populates="copy", cascade="all, delete-orphan")


class Image(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    copy_id = Column(Integer, ForeignKey("copies.id"), nullable=False)
    order_index = Column(Integer, default=0)
    prompt = Column(Text)
    image_path = Column(String(500))
    is_approved = Column(Boolean, default=False)

    copy = relationship("Copy", back_populates="images")