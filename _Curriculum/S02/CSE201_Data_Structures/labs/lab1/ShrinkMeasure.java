import java.util.Random;

/**
 * Lecture L02: shrinking. Compares "halve when size <= cap/2" with "halve when size <= cap/4",
 * counts copies, and checks the potential-function proof by computing the amortised cost of
 * every single operation. Usage: java ShrinkMeasure
 */
public class ShrinkMeasure {
    static final int MIN = 4;

    /** A counting model of the array: capacity, size, copies. The shrink threshold is cap / divisor. */
    static class Model {
        long cap = MIN, size = 0, copies = 0;
        final int divisor;
        Model(int divisor) { this.divisor = divisor; }

        /** returns the actual cost of the operation: 1 for the element write + any copies */
        long append() {
            long before = copies;
            if (size == cap) { copies += size; cap *= 2; }
            size++;
            return 1 + (copies - before);
        }
        long removeLast() {
            long before = copies;
            size--;
            if (cap > MIN && size <= cap / divisor) { copies += size; cap = Math.max(MIN, cap / 2); }
            return 1 + (copies - before);
        }
        /** the potential from the lecture */
        double phi() {
            return (2 * size >= cap) ? 2.0 * size - cap : cap / 2.0 - size;
        }
    }

    public static void main(String[] args) {
        // 1. the adversary: grow to 4096, remove down to 2048, then alternate append / remove for 10000 rounds
        for (int divisor : new int[] {2, 4}) {
            Model m = new Model(divisor);
            for (int i = 0; i < 4096; i++) m.append();
            while (m.size > 2048) m.removeLast();
            long before = m.copies;
            for (int i = 0; i < 10000; i++) { m.append(); m.removeLast(); }
            System.out.printf("shrink at size <= cap/%d: 20000 alternating operations cost %d copies (%.2f per op), cap=%d%n",
                    divisor, m.copies - before, (m.copies - before) / 20000.0, m.cap);
        }

        // 2. a random walk that starts at the half-full boundary: 1,000,000 operations, append or remove with probability 1/2
        for (int divisor : new int[] {2, 4}) {
            Random rnd = new Random(1);
            Model m = new Model(divisor);
            for (int i = 0; i < 4096; i++) m.append();
            while (m.size > 2048) m.removeLast();      // start exactly at the half-full boundary
            long before = m.copies;
            for (int i = 0; i < 1000000; i++) {
                if (m.size > 0 && rnd.nextBoolean()) m.removeLast(); else m.append();
            }
            System.out.printf("random walk, cap/%d: 1,000,000 operations cost %d copies (%.3f per op)%n",
                    divisor, m.copies - before, (m.copies - before) / 1000000.0);
        }

        // 3. the potential method, checked: amortised cost = actual cost + (phi after - phi before), for EVERY operation
        Random rnd = new Random(2);
        Model m = new Model(4);
        double worst = -1e18, lowest = 1e18, minPhi = 1e18;
        long total = 0, steps = 3000000;
        double phi0 = m.phi();
        for (long i = 0; i < steps; i++) {
            // waves of growth and shrinking so that every resize and shrink happens many times
            boolean growing = (i / 20000) % 2 == 0;
            double before = m.phi();
            long actual;
            boolean grow = growing ? rnd.nextInt(100) < 90 : rnd.nextInt(100) < 10;
            if (m.size == 0 || grow) actual = m.append(); else actual = m.removeLast();
            double amortised = actual + m.phi() - before;
            total += actual;
            worst = Math.max(worst, amortised);
            lowest = Math.min(lowest, amortised);
            minPhi = Math.min(minPhi, m.phi());
        }
        System.out.printf("potential check over %d operations: largest amortised cost %.1f, smallest %.1f, smallest phi %.1f%n",
                steps, worst, lowest, minPhi);
        System.out.printf("  actual total %d <= 3*ops + phi(start) = %d, phi(start) = %.0f%n", total, 3 * steps + (long) phi0, phi0);
    }
}
