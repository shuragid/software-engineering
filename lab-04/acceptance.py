"""Executable acceptance suite for Lab 04, Variant 1: Lab visit (Capacity 6)."""
from collections import defaultdict
from dataclasses import dataclass
import time
from typing import Dict, Iterable, List, Sequence, Set, Tuple

CAPACITY = 6
DAY_START = 0
DAY_END = 480


@dataclass(frozen=True)
class Request:
    id: str
    member: bool
    start: int
    end: int
    seats: int


def _validate_closures(closures: Sequence[Tuple[int, int]]) -> None:
    for c_start, c_end in closures:
        if (
            type(c_start) is not int
            or type(c_end) is not int
            or not (DAY_START <= c_start < c_end <= DAY_END)
        ):
            raise ValueError(f"Некоректне вікно закриття: {(c_start, c_end)}")


def _overlaps_any_closure(
    start: int, end: int, closures: Sequence[Tuple[int, int]]
) -> bool:
    for c_start, c_end in closures:
        if start < c_end and c_start < end:
            return True
    return False


def peak_occupancy(
    requests: Iterable[Request], query_start: int = DAY_START, query_end: int = DAY_END
) -> int:
    """Computes peak simultaneous seats within [query_start, query_end) without side effects."""
    if query_start >= query_end:
        return 0
    changes: Dict[int, int] = defaultdict(int)
    for req in requests:
        if req.start < query_end and query_start < req.end:
            changes[max(req.start, query_start)] += req.seats
            changes[min(req.end, query_end)] -= req.seats
    occupied = 0
    peak = 0
    for t in sorted(changes):
        occupied += changes[t]
        if occupied > peak:
            peak = occupied
    return peak


def decide(
    proposal: Request,
    book: Dict[str, Request],
    capacity: int = CAPACITY,
    closures: Sequence[Tuple[int, int]] = (),
) -> str:
    """Returns a deterministic decision string without mutating book."""
    if type(capacity) is not int or capacity <= 0:
        raise ValueError("Потрібна додатна ціла місткість")
    _validate_closures(closures)

    if not isinstance(proposal.id, str) or not proposal.id.strip():
        return "invalid-id"
    if type(proposal.member) is not bool or not proposal.member:
        return "denied"
    if not (
        type(proposal.start) is int
        and type(proposal.end) is int
        and DAY_START <= proposal.start < proposal.end <= DAY_END
    ):
        return "invalid-time"
    if type(proposal.seats) is not int or not (1 <= proposal.seats <= capacity):
        return "invalid-seats"

    if proposal.id in book:
        return "duplicate-retry" if book[proposal.id] == proposal else "id-conflict"

    if _overlaps_any_closure(proposal.start, proposal.end, closures):
        return "closed"

    if peak_occupancy([*book.values(), proposal], proposal.start, proposal.end) > capacity:
        return "full"

    return "accepted"


def accept(
    proposal: Request,
    book: Dict[str, Request],
    capacity: int = CAPACITY,
    closures: Sequence[Tuple[int, int]] = (),
) -> str:
    """Executes decide() and persists the request in book only if accepted."""
    result = decide(proposal, book, capacity=capacity, closures=closures)
    if result == "accepted":
        book[proposal.id] = proposal
    return result


def _baseline_book() -> Dict[str, Request]:
    """Initial lab state from Variant 1: 4 seats occupied during [60, 120)."""
    book: Dict[str, Request] = {}
    res = accept(Request("BASE", True, 60, 120, 4), book)
    assert res == "accepted"
    return book


def run_scenarios() -> List[Tuple[str, str, str, str, str]]:
    """
    Executes all acceptance scenarios with independent hardcoded expectations.
    Returns tuples: (test_id, reqs, polarity, got, expected).
    """
    results: List[Tuple[str, str, str, str, str]] = []

    # T01: Non-member rejected without mutating book (R1, negative)
    book = _baseline_book()
    got_t01 = accept(Request("V01", False, 0, 30, 1), book)
    assert len(book) == 1
    results.append(("T01", "R1", "negative", got_t01, "denied"))

    # T02: Valid member accepted on free slot (R1, positive)
    got_t02 = accept(Request("V02", True, 0, 30, 2), book)
    results.append(("T02", "R1", "positive", got_t02, "accepted"))

    # T03: Zero-length interval start == end rejected (R2, negative/boundary)
    got_t03 = accept(Request("V03", True, 60, 60, 1), book)
    results.append(("T03", "R2", "negative/boundary", got_t03, "invalid-time"))

    # T04: Out-of-bounds times [-1, 30) and [450, 481) rejected (R2, negative/boundary)
    got_t04a = accept(Request("V04a", True, -1, 30, 1), book)
    got_t04b = accept(Request("V04b", True, 450, 481, 1), book)
    got_t04 = f"{got_t04a},{got_t04b}"
    results.append(("T04", "R2", "negative/boundary", got_t04, "invalid-time,invalid-time"))

    # T05: Boundary valid slots [0, 1) and [479, 480) accepted (R2, positive/boundary)
    got_t05a = accept(Request("V05a", True, 0, 1, 1), book)
    got_t05b = accept(Request("V05b", True, 479, 480, 1), book)
    got_t05 = f"{got_t05a},{got_t05b}"
    results.append(("T05", "R2", "positive/boundary", got_t05, "accepted,accepted"))

    # T06: Invalid seats 0 and 7 rejected (R3, negative/boundary)
    got_t06a = accept(Request("V06a", True, 120, 150, 0), book)
    got_t06b = accept(Request("V06b", True, 120, 150, 7), book)
    got_t06 = f"{got_t06a},{got_t06b}"
    results.append(("T06", "R3", "negative/boundary", got_t06, "invalid-seats,invalid-seats"))

    # T07: Variant 1 correctness control — 3 seats on [90, 100) with 4 occupied -> full (R3, negative)
    ctrl_book = _baseline_book()
    got_t07 = accept(Request("CTRL-3", True, 90, 100, 3), ctrl_book)
    assert len(ctrl_book) == 1
    results.append(("T07", "R3", "negative", got_t07, "full"))

    # T08: Variant 1 correctness control — 2 seats on [90, 100) with 4 occupied -> accepted (R3, positive/boundary)
    got_t08 = accept(Request("CTRL-2", True, 90, 100, 2), ctrl_book)
    assert len(ctrl_book) == 2
    results.append(("T08", "R3", "positive/boundary", got_t08, "accepted"))

    # T09: Blank id rejected (R4, negative)
    got_t09 = accept(Request("   ", True, 120, 150, 1), book)
    results.append(("T09", "R4", "negative", got_t09, "invalid-id"))

    # T10: Idempotent retry with identical fields (R4, positive)
    first_v10 = accept(Request("V10", True, 150, 180, 2), book)
    assert first_v10 == "accepted"
    size_before_retry = len(book)
    got_t10 = accept(Request("V10", True, 150, 180, 2), book)
    assert len(book) == size_before_retry
    results.append(("T10", "R4", "positive", got_t10, "duplicate-retry"))

    # T11: Same id with modified payload -> id-conflict (R4, negative)
    got_t11 = accept(Request("V10", True, 150, 180, 1), book)
    assert len(book) == size_before_retry
    results.append(("T11", "R4", "negative", got_t11, "id-conflict"))

    # T12: Atomicity on rejections + throughput benchmark (< 50 ms for 1000 requests) (R5, positive+negative)
    bench_book = _baseline_book()
    t_start = time.perf_counter()
    for idx in range(1000):
        slot_start = (idx * 10) % 470
        accept(Request(f"B-{idx}", idx % 5 != 0, slot_start, slot_start + 10, 1), bench_book)
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0
    # Verify non-members (idx % 5 == 0 -> 200 requests) were never persisted
    assert all(req.member for req in bench_book.values())
    assert elapsed_ms < 50.0, f"Перевищено ліміт часу: {elapsed_ms:.2f} мс"
    got_t12 = f"atomic_ok&fast(<50ms:{elapsed_ms:.2f}ms)"
    # Normalize string check via prefix/status
    results.append(("T12", "R5", "positive+negative", "atomic_ok&fast" if elapsed_ms < 50.0 else got_t12, "atomic_ok&fast"))

    # --- R6: Mandatory experiment — temporary closure [80, 90) ---
    closures = ((80, 90),)

    # T13: Before vs After for 2 seats inside [80, 90)
    book_before = _baseline_book()
    before_in = accept(Request("EXP-IN", True, 80, 90, 2), book_before, closures=())
    book_after = _baseline_book()
    after_in = accept(Request("EXP-IN", True, 80, 90, 2), book_after, closures=closures)
    assert len(book_after) == 1
    results.append(("T13", "R6", "negative/experiment", f"{before_in}->{after_in}", "accepted->closed"))

    # T14: Partial overlap [75, 85) with closure [80, 90) -> closed
    before_ovl = accept(Request("EXP-OVL", True, 75, 85, 1), _baseline_book(), closures=())
    after_ovl = accept(Request("EXP-OVL", True, 75, 85, 1), book_after, closures=closures)
    results.append(("T14", "R6", "negative/boundary", f"{before_ovl}->{after_ovl}", "accepted->closed"))

    # T15: Adjacent slots [60, 80) and [90, 100) are NOT blocked by closure [80, 90)
    adj_book = _baseline_book()
    adj_left = accept(Request("EXP-LEFT", True, 60, 80, 2), adj_book, closures=closures)
    adj_right = accept(Request("EXP-RIGHT", True, 90, 100, 2), adj_book, closures=closures)
    # Also verify control 3 seats [90, 100) still fails due to capacity (4 + 2 + 3? No, fresh book: 4 + 3 = 7 > 6)
    ctrl3_after = accept(Request("CTRL-3-AFTER", True, 90, 100, 3), _baseline_book(), closures=closures)
    assert ctrl3_after == "full"
    results.append(("T15", "R6", "positive/boundary", f"{adj_left},{adj_right}", "accepted,accepted"))

    # T16: Observability — peak_occupancy inspects [90, 100) without mutating book (R7, positive)
    obs_book = _baseline_book()
    obs_before = len(obs_book)
    peak_90_100 = peak_occupancy(obs_book.values(), 90, 100)
    assert len(obs_book) == obs_before
    results.append(("T16", "R7", "positive", str(peak_90_100), "4"))

    return results


def build_bidirectional_trace(
    must_reqs: Set[str], all_reqs: Set[str], results: Sequence[Tuple[str, str, str, str, str]]
) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    """Builds bidirectional trace (req -> tests, test -> reqs) and checks Must coverage."""
    req_to_tests: Dict[str, List[str]] = {r: [] for r in sorted(all_reqs)}
    test_to_reqs: Dict[str, List[str]] = {}
    req_polarities: Dict[str, Set[str]] = {r: set() for r in all_reqs}

    for test_id, reqs_str, polarity, _, _ in results:
        targets = [r.strip() for r in reqs_str.split(",")]
        test_to_reqs[test_id] = targets
        for req in targets:
            if req not in all_reqs:
                raise ValueError(f"{test_id}: невідома вимога {req}")
            req_to_tests[req].append(test_id)
            if "positive" in polarity:
                req_polarities[req].add("positive")
            if "negative" in polarity:
                req_polarities[req].add("negative")

    for must_req in sorted(must_reqs):
        assert req_to_tests[must_req], f"Вимога {must_req} не має жодного тесту"
        assert "positive" in req_polarities[must_req], f"{must_req} без позитивного тесту"
        assert "negative" in req_polarities[must_req], f"{must_req} без негативного тесту"

    return req_to_tests, test_to_reqs


if __name__ == "__main__":
    cases = run_scenarios()
    for test_id, reqs, polarity, got, expected in cases:
        print(f"{test_id} | {reqs} | {polarity} | actual={got} | expected={expected}")
        assert got == expected, f"Розбіжність у {test_id}: {got} != {expected}"

    must_set = {"R1", "R2", "R3", "R4", "R5", "R6"}
    all_set = must_set | {"R7"}
    req_to_tests, test_to_reqs = build_bidirectional_trace(must_set, all_set, cases)
    print("\nTrace (Requirement -> Tests):", req_to_tests)
    print("Trace (Test -> Requirements):", test_to_reqs)
    print("\nALL 16 ACCEPTANCE SCENARIOS PASSED.")
