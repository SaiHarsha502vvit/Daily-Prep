export function lowerBound(values: readonly number[], key: number): number {
    let low = 0;
    let high = values.length;
    while (low < high) {
        const mid = low + Math.floor((high - low) / 2);
        if (values[mid] < key) {
            low = mid + 1;
        } else {
            high = mid;
        }
    }
    return low;
}
