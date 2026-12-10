import java.util.NoSuchElementException;

class GrowableArray {
    private static final int MIN_CAP = 4;
    private int[] data = Mem.alloc(MIN_CAP);
    private int size = 0;

    public int size()     { return size; }
    public int capacity() { return data.length; }

    public int get(int i) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i + ", size " + size);
        return data[i];
    }
    public void set(int i, int x) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i + ", size " + size);
        data[i] = x;
    }
    public void append(int x) {
        if (size == data.length) resize(2 * data.length);
        data[size++] = x;
    }
    public int removeLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        int x = data[--size];
        if (data.length > MIN_CAP && size <= data.length / 4) {
            resize(Math.max(MIN_CAP, data.length / 2));
        }
        return x;
    }
    private void resize(int newCap) {
        int[] bigger = Mem.alloc(newCap);
        Mem.copy(data, 0, bigger, 0, size);
        data = bigger;
    }
}

class CircularDeque {
    private static final int MIN_CAP = 4;
    private int[] data = Mem.alloc(MIN_CAP);
    private int head = 0;   // index of the first element
    private int size = 0;

    public int size()     { return size; }
    public int capacity() { return data.length; }

    public int get(int i) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i + ", size " + size);
        return data[(head + i) % data.length];
    }
    public void addLast(int x) {
        if (size == data.length) resize(2 * data.length);
        data[(head + size) % data.length] = x;
        size++;
        if (size == data.length) { /* keep one slot free: grow early */ resize(2 * data.length); }
    }
    public void addFirst(int x) {
        if (size == data.length) resize(2 * data.length);
        head = (head - 1 + data.length) % data.length;   // +length: Java's % can be negative
        data[head] = x;
        size++;
    }
    public int removeFirst() {
        if (size == 0) throw new NoSuchElementException("empty");
        int x = data[head];
        head = (head + 1) % data.length;
        size--;
        shrinkIfSparse();
        return x;
    }
    public int removeLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        int x = data[(head + size - 1) % data.length];
        size--;
        shrinkIfSparse();
        return x;
    }
    public int peekFirst() {
        if (size == 0) throw new NoSuchElementException("empty");
        return data[head];
    }
    public int peekLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        return data[(head + size - 1) % data.length];
    }
    private void shrinkIfSparse() {
        if (data.length > MIN_CAP && size <= data.length / 4) {
            resize(Math.max(MIN_CAP, data.length / 2));
        }
    }
    /** Copies the elements in LOGICAL order (front first) to the start of a new array. */
    private void resize(int newCap) {
        int[] fresh = Mem.alloc(newCap);
        int firstRun = Math.min(size, data.length - head);   // elements from head to the end of the array
        Mem.copy(data, head, fresh, 0, firstRun);
        Mem.copy(data, 0, fresh, firstRun, size - firstRun); // the wrapped part, if any
        data = fresh;
        head = 0;
    }
}
