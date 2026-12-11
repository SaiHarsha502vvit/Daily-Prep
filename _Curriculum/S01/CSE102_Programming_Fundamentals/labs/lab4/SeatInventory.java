public class SeatInventory {
    public SeatInventory(int capacity) {
    }

    public int available() {
        return 0;
    }

    public boolean reserve(int quantity) {
        return false;
    }

    public boolean release(int quantity) {
        return false;
    }

    public long quote(int quantity, PricePolicy policy) {
        return 0;
    }
}
