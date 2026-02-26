from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# Auth schemas
class UserRegister(BaseModel):
    username: str = Field(..., description="Unique username", example="john_doe")
    password: str = Field(..., description="User password", example="SecurePass123!")
    email: Optional[str] = Field(
        None, description="Email address", example="john@example.com"
    )
    first_name: Optional[str] = Field(None, description="First name", example="John")
    last_name: Optional[str] = Field(None, description="Last name", example="Doe")
    address_line_1: Optional[str] = Field(None, description="Address Line 1")
    address_line_2: Optional[str] = Field(None, description="Address Line 2")
    city: Optional[str] = Field(None, description="City")
    state: Optional[str] = Field(None, description="State")
    zip_code: Optional[str] = Field(None, description="Zip Code")


class UserLogin(BaseModel):
    username: str = Field(..., description="Username", example="john_doe")
    password: str = Field(..., description="Password", example="SecurePass123!")


class LoginResponse(BaseModel):
    message: str = Field(
        ..., description="Login status message", example="Login successful"
    )
    user: "UserResponse" = Field(..., description="User information")
    access_token: str = Field(
        ...,
        description="JWT access token for API authentication",
        example="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    )
    token_type: str = Field(
        default="bearer", description="Token type", example="bearer"
    )


class UserResponse(BaseModel):
    id: int = Field(..., description="User ID", example=1)
    username: str = Field(..., description="Username", example="john_doe")
    created_at: datetime = Field(..., description="Account creation timestamp")
    role: str = Field(..., description="User role (user or admin)", example="user")
    email: Optional[str] = Field(
        None, description="Email address", example="john@example.com"
    )
    first_name: Optional[str] = Field(None, description="First name", example="John")
    last_name: Optional[str] = Field(None, description="Last name", example="Doe")
    address_line_1: Optional[str] = Field(None, description="Address Line 1")
    address_line_2: Optional[str] = Field(None, description="Address Line 2")
    city: Optional[str] = Field(None, description="City")
    state: Optional[str] = Field(None, description="State")
    zip_code: Optional[str] = Field(None, description="Zip Code")
    gender: Optional[str] = Field(None, description="User gender", example="male")
    age: Optional[int] = Field(None, description="User age", example=25)
    recording_profiles_count: Optional[int] = Field(
        None, description="Number of recording profiles"
    )

    class Config:
        from_attributes = True


# Recording Profile schemas
class RecordingProfileCreate(BaseModel):
    name: str = Field(..., description="Profile name", example="Sarah", max_length=100)
    age: Optional[int] = Field(None, description="Age", example=9, ge=1, le=120)
    gender: Optional[str] = Field(None, description="Gender", example="female")


class RecordingProfileUpdate(BaseModel):
    name: Optional[str] = Field(
        None, description="Profile name", example="Sarah", max_length=100
    )
    age: Optional[int] = Field(None, description="Age", example=10, ge=1, le=120)
    gender: Optional[str] = Field(None, description="Gender", example="female")


class RecordingProfileResponse(BaseModel):
    id: int = Field(..., description="Profile ID", example=1)
    user_id: int = Field(..., description="User ID", example=1)
    name: str = Field(..., description="Profile name", example="Sarah")
    age: Optional[int] = Field(None, description="Age", example=9)
    gender: Optional[str] = Field(None, description="Gender", example="female")
    created_at: datetime = Field(..., description="Profile creation timestamp")

    class Config:
        from_attributes = True


# Upload session schemas
class UploadRequest(BaseModel):
    chapter: int
    silence_threshold: float = 0.01
    min_silence_duration: float = 0.3
    min_speech_duration: float = 0.2


class SegmentResponse(BaseModel):
    id: int = Field(..., description="Segment ID", example=456)
    segment_index: int = Field(
        ..., description="Zero-based word index in chapter", example=0
    )
    ipa: str = Field(..., description="Expected IPA pronunciation", example="ʃaˈlom")
    transliteration: Optional[str] = Field(
        None, description="Word transliteration", example="shalom"
    )
    hebrew: Optional[str] = Field(None, description="Hebrew text", example="שָׁלוֹם")
    status: str = Field(
        ...,
        description="Segment status (not_reviewed, use_for_training, skip, maybe)",
        example="not_reviewed",
    )
    marked_by: Optional[int] = Field(None, description="User ID who changed the status")
    marked_at: Optional[datetime] = Field(
        None, description="When the status was changed"
    )
    temp_audio_url: Optional[str] = Field(
        None, description="Temporary audio URL for playback"
    )
    predicted_ipa: Optional[str] = Field(
        None, description="AI-predicted IPA from audio", example="ʃaˈlom"
    )
    score: Optional[float] = Field(
        None, description="Pronunciation accuracy score (0-1)", example=0.95
    )

    class Config:
        from_attributes = True


class UploadSessionResponse(BaseModel):
    id: int
    chapter: int
    filename: str
    status: str
    created_at: datetime
    expected_words: int
    detected_segments: int
    segments: List[SegmentResponse]
    recording_profile_id: Optional[int] = Field(
        None,
        description="Recording profile ID associated with this session",
        example=1,
    )
    recording_profile: Optional[RecordingProfileResponse] = Field(
        None,
        description="Recording profile information",
    )
    chapter_score: Optional[float] = Field(
        None,
        description="Average score for confirmed segments in chapter",
        example=0.85,
    )
    meets_reward_criteria: Optional[bool] = Field(
        None,
        description="True if chapter meets reward criteria (avg>80%, no word<60%, all words)",
        example=True,
    )

    class Config:
        from_attributes = True


class ReprocessRequest(BaseModel):
    silence_threshold: float
    min_silence_duration: float
    min_speech_duration: float


class ConfirmSegmentsRequest(BaseModel):
    segment_ids: List[int] = Field(
        ...,
        description="List of segment IDs to confirm and keep",
        example=[456, 457, 458],
    )
    recording_profile_id: Optional[int] = Field(
        None,
        description="ID of the recording profile for this session",
    )


class UserRoleUpdate(BaseModel):
    role: str


class UserProfileUpdate(BaseModel):
    email: Optional[str] = Field(
        None, description="Email address", example="john@example.com"
    )
    first_name: Optional[str] = Field(None, description="First name", example="John")
    last_name: Optional[str] = Field(None, description="Last name", example="Doe")
    address_line_1: Optional[str] = Field(None, description="Address Line 1")
    address_line_2: Optional[str] = Field(None, description="Address Line 2")
    city: Optional[str] = Field(None, description="City")
    state: Optional[str] = Field(None, description="State")
    zip_code: Optional[str] = Field(None, description="Zip Code")
    gender: Optional[str] = Field(
        None,
        description="User gender (male, female, other, prefer_not_to_say)",
        example="male",
    )
    age: Optional[int] = Field(None, description="User age (0-120)", example=25)


class HistoryItemResponse(BaseModel):
    id: int
    chapter: int
    filename: str
    status: str
    created_at: datetime
    approved_count: int
    total_count: int
    user_gender: Optional[str] = None
    user_age: Optional[int] = None
    recording_profile_id: Optional[int] = None
    recording_profile: Optional[RecordingProfileResponse] = None
    chapter_score: Optional[float] = None
    meets_reward_criteria: Optional[bool] = None

    class Config:
        from_attributes = True


class ChapterInfo(BaseModel):
    chapter: int = Field(..., description="Chapter number", example=1)
    word_count: int = Field(..., description="Number of words in chapter", example=150)


class WordInfo(BaseModel):
    index: int = Field(..., description="Zero-based word index", example=0)
    hebrew: str = Field(..., description="Hebrew text", example="שָׁלוֹם")
    ipa: str = Field(..., description="IPA pronunciation", example="ʃaˈlom")
    transliteration: Optional[str] = Field(
        None, description="Transliteration", example="shalom"
    )
    pasuk: int = Field(..., description="Verse (pasuk) number", example=1)


class ChapterWordsResponse(BaseModel):
    chapter: int
    words: List[WordInfo]


class ConfigResponse(BaseModel):
    google_maps_api_key: str = Field(
        ..., description="Google Maps API Key for frontend use"
    )


# Admin segments schemas
class AdminSegmentResponse(BaseModel):
    id: int = Field(..., description="Segment ID")
    session_id: int = Field(..., description="Session ID")
    segment_index: int = Field(..., description="Word index in chapter")
    ipa: str = Field(..., description="Expected IPA pronunciation")
    transliteration: Optional[str] = Field(None, description="Word transliteration")
    hebrew: Optional[str] = Field(None, description="Hebrew text")
    status: str = Field(..., description="Segment status")
    marked_by: Optional[int] = Field(None, description="User ID who changed the status")
    marked_at: Optional[datetime] = Field(
        None, description="When the status was changed"
    )
    predicted_ipa: Optional[str] = Field(None, description="AI-predicted IPA")
    score: Optional[float] = Field(None, description="Pronunciation accuracy score")
    temp_audio_url: Optional[str] = Field(None, description="Temporary audio URL")
    created_at: Optional[datetime] = Field(None, description="Segment creation time")
    # Session info
    chapter: int = Field(..., description="Chapter number")
    session_status: str = Field(..., description="Session status")
    session_created_at: datetime = Field(..., description="Session creation time")
    # User info
    user_id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    # Profile info
    profile_name: Optional[str] = Field(None, description="Recording profile name")

    class Config:
        from_attributes = True


class PaginatedSegmentsResponse(BaseModel):
    items: List[AdminSegmentResponse] = Field(..., description="List of segments")
    total: int = Field(..., description="Total number of matching segments")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")


# Word group schemas for admin review
class WordGroupSegment(BaseModel):
    id: int = Field(..., description="Segment ID")
    session_id: int = Field(..., description="Session ID")
    status: str = Field(..., description="Segment status")
    marked_by: Optional[int] = Field(None, description="User ID who changed the status")
    marked_by_username: Optional[str] = Field(
        None, description="Username who changed the status"
    )
    marked_at: Optional[datetime] = Field(
        None, description="When the status was changed"
    )
    predicted_ipa: Optional[str] = Field(None, description="AI-predicted IPA")
    score: Optional[float] = Field(None, description="Pronunciation accuracy score")
    temp_audio_url: Optional[str] = Field(None, description="Temporary audio URL")
    gcp_path: Optional[str] = Field(None, description="Permanent GCP path")
    username: str = Field(..., description="Username")
    profile_name: Optional[str] = Field(None, description="Recording profile name")
    session_created_at: datetime = Field(..., description="Session creation time")
    chapter: int = Field(..., description="Chapter number")

    class Config:
        from_attributes = True


class WordGroupResponse(BaseModel):
    hebrew: str = Field(..., description="Hebrew word")
    ipa: str = Field(..., description="Expected IPA pronunciation")
    transliteration: Optional[str] = Field(None, description="Word transliteration")
    total_recordings: int = Field(..., description="Total number of recordings")
    use_for_training_count: int = Field(..., description="Count marked for training")
    skip_count: int = Field(..., description="Count marked as skip")
    maybe_count: int = Field(..., description="Count marked as maybe")
    not_reviewed_count: int = Field(..., description="Count not reviewed")
    avg_score: Optional[float] = Field(None, description="Average score")
    segments: List[WordGroupSegment] = Field(
        default_factory=list, description="Individual recordings"
    )


class PaginatedWordGroupsResponse(BaseModel):
    items: List[WordGroupResponse] = Field(..., description="List of word groups")
    total: int = Field(..., description="Total number of unique words")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")


class SegmentStatusUpdate(BaseModel):
    status: str = Field(
        ...,
        description="New status (not_reviewed, use_for_training, skip, maybe)",
        example="use_for_training",
    )


class SegmentStatsResponse(BaseModel):
    """Response for segment status statistics"""

    total: int = Field(..., description="Total number of segments")
    not_reviewed: int = Field(..., description="Count of not reviewed segments")
    use_for_training: int = Field(
        ..., description="Count of segments marked for training"
    )
    skip: int = Field(..., description="Count of skipped segments")
    maybe: int = Field(..., description="Count of maybe segments")
