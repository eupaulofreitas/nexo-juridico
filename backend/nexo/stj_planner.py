"""Pure, bounded planning of official STJ monthly resources."""

from dataclasses import dataclass
from datetime import date

from .domain import ResourceSkip, STJSearchFilters


@dataclass(frozen=True)
class STJResource:
    organ: str
    url: str
    name: str
    size: int

    @property
    def month(self) -> str:
        return self.name[:6]


@dataclass(frozen=True)
class STJLimits:
    max_resources: int = 6
    max_resource_bytes: int = 8_000_000
    max_total_bytes: int = 20_000_000
    max_results: int = 30
    global_timeout: float = 45.0
    max_months: int = 3


@dataclass(frozen=True)
class STJPlan:
    selected: tuple[STJResource, ...]
    skipped: tuple[ResourceSkip, ...]
    available_organs: tuple[str, ...]
    requested_months: tuple[str, ...]
    limits: STJLimits


class STJResourcePlanner:
    """Select metadata only; never fetch or parse jurisprudence."""

    def __init__(self, known_organs: tuple[str, ...]):
        self.known_organs = known_organs

    @staticmethod
    def _parse_date(value: str | None) -> date | None:
        if value is None:
            return None
        if len(value) != 10 or value[4] != "-" or value[7] != "-":
            raise ValueError("invalid ISO date")
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("invalid ISO date") from exc

    @staticmethod
    def _next_month(month: str) -> str:
        year, number = int(month[:4]), int(month[4:])
        return f"{year + (number == 12):04d}{number % 12 + 1:02d}"

    def plan(
        self, resources: tuple[STJResource, ...], filters: STJSearchFilters,
        ceilings: STJLimits,
    ) -> STJPlan:
        start = self._parse_date(filters.date_from)
        end = self._parse_date(filters.date_to)
        if start and end and start > end:
            raise ValueError("date_from after date_to")
        requested_organs = tuple(dict.fromkeys(filters.court_bodies))
        if any(organ not in self.known_organs for organ in requested_organs):
            raise ValueError("unknown STJ court body")
        limits = STJLimits(
            max_resources=min(filters.max_resources or ceilings.max_resources, ceilings.max_resources),
            max_resource_bytes=ceilings.max_resource_bytes,
            max_total_bytes=min(filters.max_total_bytes or ceilings.max_total_bytes,
                                ceilings.max_total_bytes),
            max_results=ceilings.max_results,
            global_timeout=min(filters.global_timeout or ceilings.global_timeout,
                               ceilings.global_timeout),
            max_months=ceilings.max_months,
        )
        if min(limits.max_resources, limits.max_resource_bytes, limits.max_total_bytes,
               limits.max_results, limits.max_months) <= 0 or limits.global_timeout <= 0:
            raise ValueError("invalid STJ budget")
        available = tuple(organ for organ in self.known_organs
                          if any(resource.organ == organ for resource in resources))
        months = sorted({resource.month for resource in resources}, reverse=True)
        if not months:
            return STJPlan((), (), available, (), limits)
        latest = months[0]
        if start is None and end is None:
            requested = (latest,)
            candidate_months = requested
        else:
            lower = start.strftime("%Y%m") if start else None
            upper = end.strftime("%Y%m") if end else latest
            requested = tuple(month for month in months
                              if (lower is None or month >= lower) and month <= upper)
            # Monthly publications can contain decisions judged in the previous month.
            # One following publication month is a bounded candidate, not a completeness claim.
            candidate_upper = self._next_month(upper) if end else upper
            candidate_months = tuple(month for month in months
                                     if (lower is None or month >= lower)
                                     and month <= candidate_upper)
        eligible_months = candidate_months[:limits.max_months]
        organs = requested_organs or available
        skips: list[ResourceSkip] = []
        candidates: list[STJResource] = []
        seen_urls: set[str] = set()
        for resource in resources:
            reason = None
            if resource.organ not in organs:
                reason = "COURT_BODY_NOT_SELECTED"
            elif resource.month not in candidate_months:
                reason = "OUTSIDE_DATE_RANGE"
            elif resource.month not in eligible_months:
                reason = "MONTH_LIMIT"
            elif resource.size > limits.max_resource_bytes:
                reason = "TOO_LARGE"
            elif resource.url in seen_urls:
                reason = "DUPLICATE_RESOURCE"
            if reason:
                skips.append(ResourceSkip(resource.organ, resource.month, reason))
            else:
                seen_urls.add(resource.url)
                candidates.append(resource)
        for organ in organs:
            if not any(resource.organ == organ for resource in candidates):
                skips.append(ResourceSkip(organ, "", "NO_ELIGIBLE_RESOURCE"))

        order = {organ: index for index, organ in enumerate(organs)}
        candidates.sort(key=lambda resource: (
            -int(resource.month), order[resource.organ], resource.name
        ))
        selected: list[STJResource] = []
        selected_urls: set[str] = set()
        total = 0

        def consider(resource: STJResource) -> None:
            nonlocal total
            if resource.url in selected_urls:
                return
            if len(selected) >= limits.max_resources:
                reason = "RESOURCE_LIMIT"
            elif total + resource.size > limits.max_total_bytes:
                reason = "TOTAL_BYTE_BUDGET"
            else:
                selected.append(resource)
                selected_urls.add(resource.url)
                total += resource.size
                return
            skips.append(ResourceSkip(resource.organ, resource.month, reason))
            selected_urls.add(resource.url)

        # Reserve slots for each requested publication month before filling recent gaps.
        if len(eligible_months) > 1:
            quota = max(1, limits.max_resources // len(eligible_months))
            for month in eligible_months:
                for resource in [r for r in candidates if r.month == month][:quota]:
                    consider(resource)
        for resource in candidates:
            consider(resource)
        return STJPlan(tuple(selected), tuple(skips), available, requested, limits)
