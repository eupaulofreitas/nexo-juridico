from dataclasses import dataclass, field
from enum import StrEnum


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    practice_area: str
    created_at: str
    updated_at: str
    client_name: str | None = None
    process_number: str | None = None


@dataclass(frozen=True)
class LegalAdvisor:
    id: str
    name: str
    practice_area: str
    instruction_files: tuple[str, ...]


@dataclass(frozen=True)
class Conversation:
    id: str
    case_id: str
    advisor_id: str


@dataclass(frozen=True)
class ConversationMessage:
    id: str
    conversation_id: str
    role: str
    content: str
    created_at: str
    tools_used: tuple[str, ...] = ()


@dataclass(frozen=True)
class CourtSearchQuery:
    text: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class CourtDecision:
    source: str
    official: bool
    retrieved_at: str
    original_query: str
    executed_query: str
    official_identifier: str | None = None
    official_url: str | None = None
    process_number: str | None = None
    case_class: str | None = None
    court: str | None = None
    chamber: str | None = None
    rapporteur: str | None = None
    judgment_date: str | None = None
    publication_date: str | None = None
    decision_type: str | None = None
    summary: str | None = None
    full_text_url: str | None = None
    process_url: str | None = None


class SearchStatus(StrEnum):
    SUCCESS_WITH_RESULTS = "SUCCESS_WITH_RESULTS"
    SUCCESS_EMPTY = "SUCCESS_EMPTY"
    UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"
    UPSTREAM_CHANGED = "UPSTREAM_CHANGED"
    RATE_LIMITED = "RATE_LIMITED"
    ANTI_AUTOMATION_CHALLENGE = "ANTI_AUTOMATION_CHALLENGE"
    INVALID_QUERY = "INVALID_QUERY"


@dataclass(frozen=True)
class SearchSourceStatus:
    source: str
    status: SearchStatus
    message: str | None = None


@dataclass(frozen=True)
class SearchResult:
    query: CourtSearchQuery
    decisions: tuple[CourtDecision, ...] = field(default_factory=tuple)
    sources: tuple[SearchSourceStatus, ...] = field(default_factory=tuple)
