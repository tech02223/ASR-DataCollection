import os
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

# Load environment variables from .env file
load_dotenv()

# Database configuration from environment variables
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASS", "postgres")
DB_NAME = os.getenv("DB_NAME", "kriah_audio")

# Build connection string
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create engine
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ============================================================================
# DATABASE MODELS
# ============================================================================


class User(Base):
    """User model"""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    role = Column(String, nullable=False, default="user")
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    address_line_1 = Column(String, nullable=True)
    address_line_2 = Column(String, nullable=True)
    city = Column(String, nullable=True)
    state = Column(String, nullable=True)
    zip_code = Column(String, nullable=True)
    gender = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    reset_token = Column(String, nullable=True)
    reset_token_expires = Column(DateTime, nullable=True)

    upload_sessions = relationship("UploadSession", back_populates="user")
    recording_profiles = relationship(
        "RecordingProfile", back_populates="user", cascade="all, delete-orphan"
    )


class RecordingProfile(Base):
    """Recording profile model for tracking individual recorders (e.g., family members)"""

    __tablename__ = "recording_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="recording_profiles")
    upload_sessions = relationship("UploadSession", back_populates="recording_profile")


class UploadSession(Base):
    """Upload session model"""

    __tablename__ = "upload_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    recording_profile_id = Column(
        Integer, ForeignKey("recording_profiles.id"), nullable=True, index=True
    )
    chapter = Column(Integer, nullable=False)
    filename = Column(String, nullable=False)
    status = Column(String, nullable=False)  # pending, submitted, approved, rejected
    created_at = Column(DateTime, default=datetime.utcnow)
    params_json = Column(Text, nullable=True)  # JSON string of processing params
    temp_gcp_folder = Column(String, nullable=True)  # GCP temp folder path
    user_gender = Column(String, nullable=True)
    user_age = Column(Integer, nullable=True)
    chapter_score = Column(Float, nullable=True)  # Average score for chapter completion
    meets_reward_criteria = Column(
        Integer, nullable=True
    )  # Boolean: meets reward criteria (avg>80%, no word<60%, all words)
    master_gcp_path = Column(String, nullable=True)  # GCP path for master recording

    user = relationship("User", back_populates="upload_sessions")
    recording_profile = relationship(
        "RecordingProfile", back_populates="upload_sessions"
    )
    segments = relationship(
        "Segment", back_populates="session", cascade="all, delete-orphan"
    )


class Segment(Base):
    """Segment model"""

    __tablename__ = "segments"
    __table_args__ = (
        Index("ix_segments_hebrew", "hebrew"),
        Index("ix_segments_ipa", "ipa"),
        Index("ix_segments_hebrew_ipa", "hebrew", "ipa"),
    )

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("upload_sessions.id"), nullable=False)
    segment_index = Column(Integer, nullable=False)
    ipa = Column(String, nullable=False)
    transliteration = Column(String, nullable=True)
    hebrew = Column(String, nullable=True)
    status = Column(
        String, nullable=False, default="not_reviewed"
    )  # not_reviewed, use_for_training, skip, maybe
    marked_by = Column(
        Integer, ForeignKey("users.id"), nullable=True
    )  # User who changed status
    marked_at = Column(DateTime, nullable=True)  # When status was changed
    gcp_path = Column(String, nullable=True)  # Final GCP path after approval
    temp_gcp_path = Column(String, nullable=True)  # Temporary GCP path during review
    predicted_ipa = Column(String, nullable=True)  # Predicted IPA from transcription
    score = Column(Float, nullable=True)  # Similarity score (0.0 to 1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("UploadSession", back_populates="segments")
    marked_by_user = relationship("User", foreign_keys=[marked_by])


class TehillimIPA(Base):
    """Tehillim IPA reference data model"""

    __tablename__ = "tehillim_ipa"

    id = Column(Integer, primary_key=True, index=True)
    hebrew = Column(String, nullable=False)
    transliteration = Column(String, nullable=True)
    ipa = Column(String, nullable=False)
    chapter = Column(Integer, nullable=False, index=True)
    pasuk = Column(Integer, nullable=False, index=True)
    chapter_idx = Column(Integer, nullable=False, index=True)
    ipa_alternative1 = Column(String, nullable=True)
    ipa_alternative2 = Column(String, nullable=True)
    ipa_alternative3 = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================================================
# DATABASE OPERATIONS - Users
# ============================================================================


def create_user(
    db,
    username: str,
    password_hash: str,
    role: str = "user",
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    email: Optional[str] = None,
    address_line_1: Optional[str] = None,
    address_line_2: Optional[str] = None,
    city: Optional[str] = None,
    state: Optional[str] = None,
    zip_code: Optional[str] = None,
) -> User:
    """Create a new user"""
    user = User(
        username=username,
        password_hash=password_hash,
        role=role,
        first_name=first_name,
        last_name=last_name,
        email=email,
        address_line_1=address_line_1,
        address_line_2=address_line_2,
        city=city,
        state=state,
        zip_code=zip_code,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_username(db, username: str) -> Optional[User]:
    """Get user by username"""
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db, email: str) -> Optional[User]:
    """Get user by email"""
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db, user_id: int) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.id == user_id).first()


def update_user_role(db, user_id: int, role: str) -> Optional[User]:
    """Update a user's role and return the updated user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None
    user.role = role
    db.commit()
    db.refresh(user)
    return user


def get_all_users(db):
    """Get all users"""
    return db.query(User).order_by(User.created_at.desc()).all()


# ============================================================================
# DATABASE OPERATIONS - Recording Profiles
# ============================================================================


def create_recording_profile(
    db,
    user_id: int,
    name: str,
    age: Optional[int] = None,
    gender: Optional[str] = None,
) -> RecordingProfile:
    """Create a new recording profile"""
    profile = RecordingProfile(
        user_id=user_id,
        name=name,
        age=age,
        gender=gender,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_recording_profile(db, profile_id: int) -> Optional[RecordingProfile]:
    """Get recording profile by ID"""
    return db.query(RecordingProfile).filter(RecordingProfile.id == profile_id).first()


def get_user_recording_profiles(db, user_id: int):
    """Get all recording profiles for a user"""
    return (
        db.query(RecordingProfile)
        .filter(RecordingProfile.user_id == user_id)
        .order_by(RecordingProfile.created_at.desc())
        .all()
    )


def update_recording_profile(
    db,
    profile_id: int,
    name: Optional[str] = None,
    age: Optional[int] = None,
    gender: Optional[str] = None,
) -> Optional[RecordingProfile]:
    """Update a recording profile"""
    profile = (
        db.query(RecordingProfile).filter(RecordingProfile.id == profile_id).first()
    )
    if not profile:
        return None

    if name is not None:
        profile.name = name
    if age is not None:
        profile.age = age
    if gender is not None:
        profile.gender = gender

    db.commit()
    db.refresh(profile)
    return profile


def delete_recording_profile(db, profile_id: int) -> bool:
    """Delete a recording profile"""
    profile = (
        db.query(RecordingProfile).filter(RecordingProfile.id == profile_id).first()
    )
    if not profile:
        return False

    db.delete(profile)
    db.commit()
    return True


# ============================================================================
# DATABASE OPERATIONS - Upload Sessions
# ============================================================================


def create_upload_session(
    db,
    user_id: int,
    chapter: int,
    filename: str,
    status: str,
    params_json: Optional[str] = None,
    user_gender: Optional[str] = None,
    user_age: Optional[int] = None,
    recording_profile_id: Optional[int] = None,
) -> UploadSession:
    """Create a new upload session"""
    session = UploadSession(
        user_id=user_id,
        chapter=chapter,
        filename=filename,
        status=status,
        params_json=params_json,
        user_gender=user_gender,
        user_age=user_age,
        recording_profile_id=recording_profile_id,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_upload_session(db, session_id: int) -> Optional[UploadSession]:
    """Get upload session by ID"""
    return db.query(UploadSession).filter(UploadSession.id == session_id).first()


def get_user_sessions(db, user_id: int):
    """Get all sessions for a user, ordered by creation date descending"""
    return (
        db.query(UploadSession)
        .filter(UploadSession.user_id == user_id)
        .order_by(UploadSession.created_at.desc())
        .all()
    )


def get_all_sessions(db):
    """Get all upload sessions, ordered by creation date descending"""
    return db.query(UploadSession).order_by(UploadSession.created_at.desc()).all()


def update_upload_session(db, session_id: int, **kwargs) -> None:
    """Update an upload session"""
    db.query(UploadSession).filter(UploadSession.id == session_id).update(kwargs)
    db.commit()


# ============================================================================
# DATABASE OPERATIONS - Segments
# ============================================================================


def create_segment(
    db,
    session_id: int,
    segment_index: int,
    ipa: str,
    status: str,
    transliteration: Optional[str] = None,
    hebrew: Optional[str] = None,
    temp_gcp_path: Optional[str] = None,
) -> Segment:
    """Create a new segment"""
    segment = Segment(
        session_id=session_id,
        segment_index=segment_index,
        ipa=ipa,
        transliteration=transliteration,
        hebrew=hebrew,
        status=status,
        temp_gcp_path=temp_gcp_path,
    )
    db.add(segment)
    db.commit()
    db.refresh(segment)
    return segment


def get_segment(db, segment_id: int) -> Optional[Segment]:
    """Get segment by ID"""
    return db.query(Segment).filter(Segment.id == segment_id).first()


def get_session_segments(
    db, session_id: int, order_by_index: bool = True, confirmed_only: bool = False
):
    """Get all segments for a session"""
    query = db.query(Segment).filter(Segment.session_id == session_id)

    if confirmed_only:
        query = query.filter(Segment.status == "confirmed")

    if order_by_index:
        query = query.order_by(Segment.segment_index)

    return query.all()


def get_segments_by_ids(db, segment_ids):
    """Get multiple segments by their IDs"""
    return db.query(Segment).filter(Segment.id.in_(segment_ids)).all()


def update_segment(db, segment_id: int, **kwargs) -> None:
    """Update a segment"""
    db.query(Segment).filter(Segment.id == segment_id).update(kwargs)
    db.commit()


def delete_segment(db, segment_id: int) -> None:
    """Delete a segment"""
    segment = db.query(Segment).filter(Segment.id == segment_id).first()
    if segment:
        db.delete(segment)
        db.commit()


def get_segments_after_index(db, session_id: int, segment_index: int):
    """Get all segments after a given index"""
    return (
        db.query(Segment)
        .filter(Segment.session_id == session_id, Segment.segment_index > segment_index)
        .order_by(Segment.segment_index)
        .all()
    )


def delete_session_segments(db, session_id: int) -> None:
    """Delete all segments for a session (for cascading delete)"""
    db.query(Segment).filter(Segment.session_id == session_id).delete()
    db.commit()


# ============================================================================
# DATABASE OPERATIONS - TehillimIPA
# ============================================================================


def get_tehillim_word_by_chapter_pasuk(
    db, chapter: int, pasuk: int, word_index: int = None
):
    """Get Tehillim word(s) by chapter and pasuk

    Args:
        db: Database session
        chapter: Chapter number
        pasuk: Pasuk (verse) number
        word_index: Optional specific word index within the pasuk

    Returns:
        Single TehillimIPA object or list of TehillimIPA objects
    """
    query = db.query(TehillimIPA).filter(
        TehillimIPA.chapter == chapter, TehillimIPA.pasuk == pasuk
    )

    if word_index is not None:
        # Return specific word by offset
        return query.offset(word_index).first()

    # Return all words in pasuk
    return query.all()


def get_tehillim_chapter_words(db, chapter: int):
    """Get all words for a specific chapter

    Args:
        db: Database session
        chapter: Chapter number

    Returns:
        List of TehillimIPA objects ordered by pasuk
    """
    return (
        db.query(TehillimIPA)
        .filter(TehillimIPA.chapter == chapter)
        .order_by(TehillimIPA.chapter_idx)
        .all()
    )


def search_tehillim_by_hebrew(db, hebrew_text: str):
    """Search for words by Hebrew text

    Args:
        db: Database session
        hebrew_text: Hebrew text to search for

    Returns:
        List of TehillimIPA objects matching the search
    """
    return (
        db.query(TehillimIPA).filter(TehillimIPA.hebrew.ilike(f"%{hebrew_text}%")).all()
    )


def get_tehillim_word_by_id(db, word_id: int):
    """Get a specific Tehillim word by ID

    Args:
        db: Database session
        word_id: Word ID

    Returns:
        TehillimIPA object or None
    """
    return db.query(TehillimIPA).filter(TehillimIPA.id == word_id).first()


def update_tehillim_alternatives(
    db,
    word_id: int,
    ipa_alternative1: Optional[str] = None,
    ipa_alternative2: Optional[str] = None,
    ipa_alternative3: Optional[str] = None,
):
    """Update alternative IPA pronunciations for a word

    Args:
        db: Database session
        word_id: Word ID
        ipa_alternative1: First alternative IPA
        ipa_alternative2: Second alternative IPA
        ipa_alternative3: Third alternative IPA
    """
    word = db.query(TehillimIPA).filter(TehillimIPA.id == word_id).first()
    if word:
        if ipa_alternative1 is not None:
            word.ipa_alternative1 = ipa_alternative1
        if ipa_alternative2 is not None:
            word.ipa_alternative2 = ipa_alternative2
        if ipa_alternative3 is not None:
            word.ipa_alternative3 = ipa_alternative3
        word.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(word)
        return word
    return None


# ============================================================================
# INITIALIZATION & DEPENDENCIES
# ============================================================================


def init_db():
    """Initialize database - create all tables"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
