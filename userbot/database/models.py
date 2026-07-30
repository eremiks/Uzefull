from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ModuleRecord(Base):
    __tablename__ = "modules"

    id = Column(Integer, primary_key=True)
    name = Column(String(128), unique=True, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    version = Column(String(32), nullable=True)
    author = Column(String(128), nullable=True)
    description = Column(Text, nullable=True)
    loaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class SettingsRecord(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True)
    key = Column(String(128), unique=True, nullable=False)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

