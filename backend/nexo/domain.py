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
class ProcessMovement:
    date: str | None
    description: str
    event: str | None = None
    additional_info: str | None = None


@dataclass(frozen=True)
class ProcessSubject:
    description: str
    principal: bool | None = None


@dataclass(frozen=True)
class PublicProcess:
    process_number: str
    official_identifier: str
    official_url: str
    source: str
    system: str
    instance: str | None
    case_class: str | None
    subjects: tuple[ProcessSubject, ...]
    district: str | None
    judicial_body: str | None
    judge: str | None
    distribution_date: str | None
    phase: str | None
    active_parties: tuple[str, ...]
    passive_parties: tuple[str, ...]
    movements: tuple[ProcessMovement, ...]
    last_movement_date: str | None
    retrieved_at: str


@dataclass(frozen=True)
class ProcessCoverage:
    reported_total: int | None = None
    returned_count: int = 0
    systems: tuple[str, ...] = ()
    movement_limit_per_process: int = 20
    partial: bool = False
    note: str | None = None


@dataclass(frozen=True)
class ProcessQueryResult:
    process_number: str
    source: str
    status: str
    processes: tuple[PublicProcess, ...] = ()
    coverage: ProcessCoverage = field(default_factory=ProcessCoverage)
    message: str | None = None


@dataclass(frozen=True)
class CourtSearchQuery:
    text: str
    sources: tuple[str, ...]
    stj: "STJSearchFilters | None" = None


@dataclass(frozen=True)
class STJSearchFilters:
    date_from: str | None = None
    date_to: str | None = None
    court_bodies: tuple[str, ...] = ()
    max_resources: int | None = None
    max_total_bytes: int | None = None
    global_timeout: float | None = None


@dataclass(frozen=True)
class ResourceSkip:
    court_body: str
    month: str
    reason: str


@dataclass(frozen=True)
class SearchCoverage:
    requested_court_bodies: tuple[str, ...] = ()
    available_court_bodies: tuple[str, ...] = ()
    consulted_court_bodies: tuple[str, ...] = ()
    requested_date_from: str | None = None
    requested_date_to: str | None = None
    requested_months: tuple[str, ...] = ()
    consulted_months: tuple[str, ...] = ()
    processed_resources: int = 0
    planned_resources: int = 0
    skipped_resources: tuple[ResourceSkip, ...] = ()
    skipped_counts: dict[str, int] = field(default_factory=dict)
    undated_matches: int = 0
    transferred_bytes: int = 0
    elapsed_seconds: float = 0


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
    export_id: str | None = None


class SearchStatus(StrEnum):
    SUCCESS_WITH_RESULTS = "SUCCESS_WITH_RESULTS"
    SUCCESS_EMPTY = "SUCCESS_EMPTY"
    NO_COVERAGE = "NO_COVERAGE"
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
    coverage: SearchCoverage | None = None


@dataclass(frozen=True)
class SearchResult:
    query: CourtSearchQuery
    decisions: tuple[CourtDecision, ...] = field(default_factory=tuple)
    sources: tuple[SearchSourceStatus, ...] = field(default_factory=tuple)
