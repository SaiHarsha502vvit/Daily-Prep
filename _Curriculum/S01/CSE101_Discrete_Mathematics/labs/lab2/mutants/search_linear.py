# Wrong on purpose: looks at every element
def binary_search(arr, target):
    for i in range(len(arr)):
        if arr[i] == target:
            return i
    return -1
