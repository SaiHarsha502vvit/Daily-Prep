# Wrong on purpose: stops when one element is left
def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        v = arr[mid]
        if v == target:
            return mid
        lo, hi = (mid + 1, hi) if v < target else (lo, mid - 1)
    return -1
