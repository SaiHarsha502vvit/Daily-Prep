import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Prints the tables of page 3 of the hash table chapter. Fixed seeds, no time measurement.
 *
 *   javac -d out HashFacts.java
 *   java -cp out HashFacts first | chains | grow | keys
 */
public class HashFacts {

    /** Probability that n keys fall into n different buckets out of m (every bucket equally likely, independent). */
    static double allDifferent(int n, int m) {
        double p = 1;
        for (int i = 0; i < n; i++) p *= (double) (m - i) / m;
        return p;
    }

    /** Number of the key that causes the first collision when random keys are thrown into m buckets. */
    static int firstCollision(int m, Random r) {
        boolean[] used = new boolean[m];
        for (int n = 1; ; n++) {
            int b = r.nextInt(m);
            if (used[b]) return n;
            used[b] = true;
        }
    }

    static void first() {
        int m = 1024, trials = 200000;
        int[] when = new int[m + 2];
        Random r = new Random(1);
        double sum = 0;
        for (int t = 0; t < trials; t++) { int n = firstCollision(m, r); when[n]++; sum += n; }
        System.out.println("| keys n | load factor n/1024 | chance of at least one collision | the same, 200,000 trials | average number of colliding pairs |");
        System.out.println("| --- | --- | --- | --- | --- |");
        for (int n : new int[]{8, 16, 32, 37, 38, 46, 64, 128}) {
            int c = 0;
            for (int i = 0; i <= n; i++) c += when[i];
            System.out.printf(Locale.US, "| %d | %.3f | %.2f%% | %.2f%% | %.2f |%n", n, (double) n / m, 100 * (1 - allDifferent(n, m)), 100.0 * c / trials, n * (n - 1) / 2.0 / m);
        }
        double expected = 0;
        for (int n = 0; n <= m; n++) expected += allDifferent(n, m);
        System.out.printf(Locale.US, "%nthe first collision comes on average with key number %.1f (exact), %.1f (trials)%n", expected, sum / trials);
        System.out.printf(Locale.US, "16 buckets: chance of a collision among the first 12 keys %.1f%%%n", 100 * (1 - allDifferent(12, 16)));
    }

    static int bucket(Object key, int m) { int h = key.hashCode(); return (h ^ (h >>> 16)) & (m - 1); }   // as in HashMap

    static String randomKey(Random r) {
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < 10; i++) s.append((char) ('a' + r.nextInt(26)));
        return s.toString();
    }

    static void chains() {
        int m = 1 << 20;
        Random r = new Random(7);
        System.out.println("| load factor | empty buckets | length 1 | length 2 | length 3 | length 4 or more | longest chain | comparisons, stored key | comparisons, absent key |");
        System.out.println("| --- | --- | --- | --- | --- | --- | --- | --- | --- |");
        for (double load : new double[]{0.5, 0.75, 2, 8}) {
            int n = (int) (load * m), longest = 0;
            int[] len = new int[m];
            for (int i = 0; i < n; i++) len[bucket(randomKey(r), m)]++;
            long[] share = new long[5];
            double stored = 0;
            for (int x : len) { share[Math.min(x, 4)]++; longest = Math.max(longest, x); stored += x * (x + 1) / 2.0; }
            System.out.printf(Locale.US, "| %s | %.1f%% | %.1f%% | %.1f%% | %.1f%% | %.1f%% | %d | %.2f | %.2f |%n", load, 100.0 * share[0] / m, 100.0 * share[1] / m,
                    100.0 * share[2] / m, 100.0 * share[3] / m, 100.0 * share[4] / m, longest, stored / n, (double) n / m);
        }
    }

    static void grow() {
        System.out.println("| entries | doublings | final capacity | entries moved in all doublings | moved per entry |");
        System.out.println("| --- | --- | --- | --- | --- |");
        for (int n : new int[]{13, 100, 1000, 1000000}) {
            int cap = 16, doublings = 0;
            long moved = 0;
            while (n > cap * 3L / 4) { moved += cap * 3L / 4 + 1; cap *= 2; doublings++; }
            System.out.printf(Locale.US, "| %,d | %d | %,d | %,d | %.2f |%n", n, doublings, cap, moved, (double) moved / n);
        }
    }

    static String attempt(Runnable action) {
        try { action.run(); return "accepted"; } catch (RuntimeException e) { return e.getClass().getSimpleName(); }
    }

    static void keys() {
        System.out.println("\"Aa\".hashCode() = " + "Aa".hashCode() + ", \"BB\".hashCode() = " + "BB".hashCode());
        final Map<List<Integer>, String> map = new HashMap<>();
        List<Integer> key = Arrays.asList(1, 2, 3);
        map.put(key, "value");
        System.out.println("hash when stored: " + key.hashCode());
        key.set(0, 99);
        System.out.println("hash after key.set(0, 99): " + key.hashCode());
        System.out.println("get([99, 2, 3]) = " + map.get(Arrays.asList(99, 2, 3)));
        System.out.println("get([1, 2, 3])  = " + map.get(Arrays.asList(1, 2, 3)));
        System.out.println("size = " + map.size() + ", printed: " + map);
        System.out.println();
        System.out.println("| map | null key | null value |");
        System.out.println("| --- | --- | --- |");
        List<Map<String, String>> maps = Arrays.asList(new HashMap<String, String>(), new LinkedHashMap<String, String>(), new TreeMap<String, String>(),
                new Hashtable<String, String>(), new ConcurrentHashMap<String, String>());
        for (final Map<String, String> m : maps)
            System.out.println("| " + m.getClass().getSimpleName() + " | " + attempt(() -> m.put(null, "v")) + " | " + attempt(() -> m.put("k", null)) + " |");
    }

    public static void main(String[] args) {
        String c = args.length > 0 ? args[0] : "";
        if (c.equals("first")) first();
        else if (c.equals("chains")) chains();
        else if (c.equals("grow")) grow();
        else if (c.equals("keys")) keys();
        else System.out.println("commands: first chains grow keys");
    }
}
