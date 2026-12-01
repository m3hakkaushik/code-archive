"""Phase 2A: Shipment Prioritization via Sorting Algorithms.

Implements:
- Bottom-Up Iterative Merge Sort (stable, O(n log n) worst-case, no recursion limit)
- Median-of-Three Quick Sort (O(n log n) expected)
- Selection Sort (O(n^2) baseline for empirical comparison)
- Timsort wrapper (Python built-in)
"""

from __future__ import annotations

from typing import Callable, TypeVar

from .schema import Shipment

T = TypeVar("T")


def dispatch_urgency_key(item: Shipment) -> tuple[int, int, float, str]:
    """Order shipments by tightest deadline, urgency tier, and value density.

    1. Deadline ascending (earliest due first)
    2. Priority tier ascending (1=Express before 5=Economy)
    3. Negative value-to-weight ratio (higher density first)
    4. Shipment ID ascending (deterministic tie-break)
    """
    return (item.deadline, item.priority, -(item.value / item.weight), item.shipment_id)


def bottom_up_merge_sort(items: list[T], key: Callable[[T], object] | None = None) -> list[T]:
    """Stable iterative Bottom-Up Merge Sort.

    Merges adjacent subarrays of width 1, 2, 4, 8, ... until fully sorted.
    Time Complexity:  O(n log n) worst/avg/best.
    Space Complexity: O(n) auxiliary merge buffer.
    """
    n = len(items)
    if n <= 1:
        return list(items)

    key_fn = key if key is not None else (lambda x: x)
    arr = [(key_fn(x), x) for x in items]
    buf = [None] * n  # type: ignore[list-item]

    width = 1
    while width < n:
        for left in range(0, n, 2 * width):
            mid = min(left + width, n)
            right = min(left + 2 * width, n)
            _merge_ranges(arr, buf, left, mid, right)
        arr, buf = buf, arr  # type: ignore[assignment]
        width *= 2

    return [pair[1] for pair in arr]


def _merge_ranges(
    src: list[tuple[object, T]],
    dst: list[tuple[object, T]],
    left: int,
    mid: int,
    right: int,
) -> None:
    i, j, k = left, mid, left
    while i < mid and j < right:
        if src[i][0] <= src[j][0]:  # type: ignore[operator]
            dst[k] = src[i]
            i += 1
        else:
            dst[k] = src[j]
            j += 1
        k += 1
    while i < mid:
        dst[k] = src[i]
        i += 1
        k += 1
    while j < right:
        dst[k] = src[j]
        j += 1
        k += 1


def median3_quick_sort(items: list[T], key: Callable[[T], object] | None = None) -> list[T]:
    """Quick Sort using Median-of-Three pivot selection and 3-way partitioning.

    Time Complexity:  O(n log n) expected, O(n^2) worst-case.
    Space Complexity: O(log n) average stack depth.
    """
    if len(items) <= 1:
        return list(items)

    key_fn = key if key is not None else (lambda x: x)
    keyed = [(key_fn(x), x) for x in items]
    return [pair[1] for pair in _qsort_3way(keyed)]


def _median_of_three_key(arr: list[tuple[object, T]]) -> object:
    lo, mid, hi = 0, len(arr) // 2, len(arr) - 1
    a, b, c = arr[lo][0], arr[mid][0], arr[hi][0]
    if (a <= b <= c) or (c <= b <= a):  # type: ignore[operator]
        return b
    if (b <= a <= c) or (c <= a <= b):  # type: ignore[operator]
        return a
    return c


def _qsort_3way(arr: list[tuple[object, T]]) -> list[tuple[object, T]]:
    if len(arr) <= 1:
        return arr
    pivot = _median_of_three_key(arr)
    lt: list[tuple[object, T]] = []
    eq: list[tuple[object, T]] = []
    gt: list[tuple[object, T]] = []
    for item in arr:
        if item[0] < pivot:  # type: ignore[operator]
            lt.append(item)
        elif item[0] > pivot:  # type: ignore[operator]
            gt.append(item)
        else:
            eq.append(item)
    return _qsort_3way(lt) + eq + _qsort_3way(gt)


def selection_sort(items: list[T], key: Callable[[T], object] | None = None) -> list[T]:
    """O(n^2) Selection Sort baseline used for Phase 4 empirical comparison."""
    n = len(items)
    if n <= 1:
        return list(items)

    key_fn = key if key is not None else (lambda x: x)
    keyed = [(key_fn(x), x) for x in items]
    for i in range(n - 1):
        min_idx = i
        for j in range(i + 1, n):
            if keyed[j][0] < keyed[min_idx][0]:  # type: ignore[operator]
                min_idx = j
        if min_idx != i:
            keyed[i], keyed[min_idx] = keyed[min_idx], keyed[i]
    return [pair[1] for pair in keyed]


def prioritize_shipments(shipments: list[Shipment], method: str = "bottom_up_merge") -> list[Shipment]:
    """Sort shipments using the chosen algorithm."""
    m = method.lower().strip()
    if m in ("merge", "bottom_up_merge", "merge_sort"):
        return bottom_up_merge_sort(shipments, key=dispatch_urgency_key)
    if m in ("quick", "median3_quick", "quick_sort"):
        return median3_quick_sort(shipments, key=dispatch_urgency_key)
    if m in ("selection", "selection_sort"):
        return selection_sort(shipments, key=dispatch_urgency_key)
    if m in ("timsort", "builtin"):
        return sorted(shipments, key=dispatch_urgency_key)
    raise ValueError(f"Unknown sort method: {method}")
