# Wrong on purpose: "in" looks at every element
def binary_search(arr, target):
    if target not in arr:
        return -1
    return next(i for i in range(len(arr)) if arr[i] == target)
