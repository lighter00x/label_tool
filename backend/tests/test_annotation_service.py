"""核心业务服务单元测试"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models.user import User, UserRole
from app.models.source_data import SourceData, DataStatus
from app.models.annotation import (
    AnnotationRecord,
    AnnotationStatus,
    AnnotationStatistics,
)
from app.services.annotation_service import AnnotationService


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()


def create_annotator(db):
    user = User(
        username="tester",
        password_hash="not-used",
        real_name="测试用户",
        role=UserRole.ANNOTATOR,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(AnnotationStatistics(annotator_id=user.id))
    db.commit()
    return user


def create_source(db, status=DataStatus.PENDING):
    source = SourceData(
        filename="sample",
        file_path="sample/data.json",
        title="测试数据",
        status=status,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


def test_review_pending_annotation(db):
    user = create_annotator(db)
    source = create_source(db, DataStatus.ANNOTATED)
    record = AnnotationRecord(
        source_data_id=source.id,
        annotator_id=user.id,
        original_data={"a": 1},
        annotated_data={"a": 2},
        status=AnnotationStatus.PENDING,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    reviewed = AnnotationService.review_annotation(db, record.id, "passed")

    assert reviewed.status == AnnotationStatus.PASSED
    assert reviewed.source_data.status == DataStatus.APPROVED
    stats = db.query(AnnotationStatistics).filter_by(annotator_id=user.id).first()
    assert stats.passed == 1
    assert stats.total_annotated == 1


def test_review_pending_annotation_rejected(db):
    user = create_annotator(db)
    source = create_source(db, DataStatus.ANNOTATED)
    record = AnnotationRecord(
        source_data_id=source.id,
        annotator_id=user.id,
        original_data={"a": 1},
        annotated_data={"a": 2},
        status=AnnotationStatus.PENDING,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    reviewed = AnnotationService.review_annotation(db, record.id, "rejected")

    assert reviewed.status == AnnotationStatus.REJECTED
    assert reviewed.source_data.status == DataStatus.PENDING
    stats = db.query(AnnotationStatistics).filter_by(annotator_id=user.id).first()
    assert stats.rejected == 1


def test_delete_draft_annotation(db):
    user = create_annotator(db)
    source = create_source(db, DataStatus.ANNOTATING)
    source.is_locked = True
    source.locked_by = user.id
    db.add(source)
    db.commit()

    record = AnnotationRecord(
        source_data_id=source.id,
        annotator_id=user.id,
        original_data={"a": 1},
        annotated_data={"a": 1},
        status=AnnotationStatus.DRAFT,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    AnnotationService.delete_annotation(db, record.id, user)

    assert db.query(AnnotationRecord).filter_by(id=record.id).first() is None
    db.refresh(source)
    assert source.status == DataStatus.PENDING
    assert source.is_locked is False
    assert source.locked_by is None


def test_compute_changes(db):
    changes = AnnotationService._compute_changes(
        {"a": 1, "b": {"c": 2}},
        {"a": 2, "b": {"c": 3}},
    )
    assert changes == {"a": "1 -> 2", "b.c": "2 -> 3"}


def test_submit_annotation_rejects_double_submission(db):
    from fastapi import HTTPException

    user = create_annotator(db)
    source = create_source(db, DataStatus.ANNOTATING)
    record = AnnotationRecord(
        source_data_id=source.id,
        annotator_id=user.id,
        original_data={"a": 1},
        annotated_data={"a": 2},
        status=AnnotationStatus.DRAFT,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    AnnotationService.submit_annotation(db, record.id, "passed")

    with pytest.raises(HTTPException) as exc_info:
        AnnotationService.submit_annotation(db, record.id, "passed")

    assert exc_info.value.status_code == 400


def test_get_next_task_returns_existing_draft(db, tmp_path, monkeypatch):
    from app.services.file_service import FileService

    monkeypatch.setattr(FileService, "JSON_DIR", tmp_path)
    dataset = tmp_path / "sample"
    dataset.mkdir()
    (dataset / "data.json").write_text('{"a": 1}', encoding="utf-8")

    user = create_annotator(db)
    source = create_source(db, DataStatus.ANNOTATING)
    source.is_locked = True
    source.locked_by = user.id
    db.add(source)
    db.commit()

    record = AnnotationRecord(
        source_data_id=source.id,
        annotator_id=user.id,
        original_data={"a": 1},
        annotated_data={"a": 2},
        status=AnnotationStatus.DRAFT,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    task = AnnotationService.get_next_annotation_task(db, user.id)

    assert task is not None
    assert task["record_id"] == record.id
    assert task["json_data"] == {"a": 2}


def test_get_next_task_returns_rejected_record_as_revision(db):
    user = create_annotator(db)
    source = create_source(db, DataStatus.PENDING)
    record = AnnotationRecord(
        source_data_id=source.id,
        annotator_id=user.id,
        original_data={"a": 1},
        annotated_data={"a": 2},
        status=AnnotationStatus.REJECTED,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    task = AnnotationService.get_next_annotation_task(db, user.id)

    assert task is not None
    assert task["record_id"] == record.id
    assert task["is_revision"] is True


def test_cleanup_expired_locks_returns_task_to_queue(db):
    from datetime import datetime, timedelta

    user = create_annotator(db)
    source = create_source(db, DataStatus.ANNOTATING)
    source.is_locked = True
    source.locked_by = user.id
    source.locked_at = datetime.utcnow() - timedelta(minutes=60)
    db.add(source)
    db.commit()

    count = AnnotationService.cleanup_expired_locks(db)

    assert count == 1
    db.refresh(source)
    assert source.is_locked is False
    assert source.status == DataStatus.PENDING
