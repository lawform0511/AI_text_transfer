from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    source_type: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="uploaded")
    original_filename: Mapped[str] = mapped_column(String, nullable=False)
    summary_type: Mapped[str | None] = mapped_column(String, nullable=True)
    summary_model: Mapped[str | None] = mapped_column(String, nullable=True)
    recording_duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)
    transcript_completed_at: Mapped[str | None] = mapped_column(String, nullable=True)
    summary_completed_at: Mapped[str | None] = mapped_column(String, nullable=True)

    artifacts: Mapped[list["JobArtifact"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )
    meeting_segments: Mapped[list["MeetingSegment"]] = relationship(
        back_populates="job",
    )


class MeetingSession(Base):
    """장시간 녹음 세션 (Phase B)."""

    __tablename__ = "meeting_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    session_type: Mapped[str] = mapped_column(String, nullable=False, default="general_meeting")
    status: Mapped[str] = mapped_column(String, nullable=False, default="recording")
    segment_slice_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)
    completed_at: Mapped[str | None] = mapped_column(String, nullable=True)

    segments: Mapped[list["MeetingSegment"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="MeetingSegment.seq",
    )


class MeetingSegment(Base):
    """세션 내 30분 구간 1개 = Job 1개."""

    __tablename__ = "meeting_segments"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("meeting_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    slice_index: Mapped[int] = mapped_column(Integer, nullable=False)
    recording_duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_reason: Mapped[str] = mapped_column(String, nullable=False, default="manual")
    review_status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    approved_summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_at: Mapped[str | None] = mapped_column(String, nullable=True)
    sent_at: Mapped[str | None] = mapped_column(String, nullable=True)
    started_at: Mapped[str | None] = mapped_column(String, nullable=True)
    ended_at: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)

    session: Mapped["MeetingSession"] = relationship(back_populates="segments")
    job: Mapped["Job"] = relationship(back_populates="meeting_segments")


class JobArtifact(Base):
    __tablename__ = "job_artifacts"
    __table_args__ = (UniqueConstraint("job_id", "artifact_kind", name="uq_job_artifact_kind"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(String, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    artifact_kind: Mapped[str] = mapped_column(String, nullable=False)
    storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String, nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)

    job: Mapped["Job"] = relationship(back_populates="artifacts")
