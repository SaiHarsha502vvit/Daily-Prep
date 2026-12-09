import java.util.*;

/**
 * Provided. The checks behind check_lab2.py. Usage: java Lab2Check <check-name>
 * Prints exactly one line: "PASS|detail" or "FAIL|detail".
 */
public class Lab2Check {
    // Thresholds: average probes per operation. The reference measurements and the margin are in the lab page.
    static final double MAX_SUCCESSFUL = 3.0, MAX_UNSUCCESSFUL = 6.0, MAX_CHURN_PER_OP = 12.0;

    static class Fail extends RuntimeException { Fail(String m) { super(m); } }
    static void need(boolean ok, String msg) { if (!ok) throw new Fail(msg); }
    static void same(Object expected, Object actual, String what) {
        if (!Objects.equals(expected, actual)) throw new Fail(what + ": expected " + expected + ", got " + actual);
    }

    /** Keys whose Lab2Hash values agree in bits 0-9 and 16-25: they collide for a mask or a modulo, with or without h ^ (h >>> 16). */
    static int[] collidingKeys(int count) {
        int[] out = new int[count]; int c = 0;
        int want = Lab2Hash.hash(0);
        for (int k = 0; c < count; k++) {
            int h = Lab2Hash.hash(k);
            if (((h ^ want) & 0x03FF03FF) == 0) out[c++] = k;
        }
        return out;
    }

    // ---------------------------------------------------------------- checks
    static String basic() {
        Probes p = new Probes(); p.setLimit(1_000_000);
        OpenHashMap m = new OpenHashMap(p);
        same(0, m.size(), "size of a new map");
        same(null, m.get(5), "get on an empty map");
        same(null, m.put(5, 50), "put of a new key returns null");
        same(50, m.get(5), "get after put");
        same(50, m.put(5, 51), "put of an existing key returns the old value");
        same(1, m.size(), "size after overwrite");
        need(m.containsKey(5) && !m.containsKey(6), "containsKey");
        same(51, m.remove(5), "remove returns the removed value");
        same(null, m.remove(5), "second remove returns null");
        same(0, m.size(), "size after remove");
        same(null, m.get(5), "get after remove");
        return "put, get, overwrite, remove, size behave as specified";
    }

    static String randomOps() {
        int[] special = {Integer.MIN_VALUE, Integer.MAX_VALUE, -1, 0, 1};
        long ops = 0;
        for (int seed = 1; seed <= 5; seed++) {
            Random r = new Random(seed);
            Probes p = new Probes(); p.setLimit(200_000_000L);
            OpenHashMap m = new OpenHashMap(p); HashMap<Integer, Integer> ref = new HashMap<>();
            int range = seed <= 3 ? 400 : 5000;            // small ranges: many deletes of present keys and re-inserts
            for (int step = 0; step < 100_000; step++) {
                int k;
                int roll = r.nextInt(10);
                if (roll == 0) k = special[r.nextInt(special.length)];
                else if (roll < 4) k = (r.nextInt(range) - range / 2) * 1024;   // strides of 1024
                else k = r.nextInt(range) - range / 2;
                int op = r.nextInt(10);
                String ctx = " (seed " + seed + ", step " + step + ", key " + k + ")";
                if (op < 4) { int v = r.nextInt(); same(ref.put(k, v), m.put(k, v), "put" + ctx); }
                else if (op < 7) same(ref.get(k), m.get(k), "get" + ctx);
                else if (op < 9) same(ref.remove(k), m.remove(k), "remove" + ctx);
                else same(ref.containsKey(k), m.containsKey(k), "containsKey" + ctx);
                same(ref.size(), m.size(), "size" + ctx);
                ops++;
            }
            for (Map.Entry<Integer, Integer> e : ref.entrySet()) same(e.getValue(), m.get(e.getKey()), "final get of " + e.getKey());
        }
        return ops + " random operations agree with java.util.HashMap, including " + special.length + " extreme keys";
    }

    static String cluster() {
        int[] k = collidingKeys(6);
        Probes p = new Probes(); p.setLimit(1_000_000);
        OpenHashMap m = new OpenHashMap(p);
        for (int i = 0; i < 5; i++) m.put(k[i], 100 + i);       // k0..k4 share one probe sequence
        same(101, m.remove(k[1]), "remove k1 from the middle of the cluster");
        for (int i : new int[]{0, 2, 3, 4}) same(100 + i, m.get(k[i]), "get k" + i + " after k1 was removed");
        same(null, m.get(k[1]), "get of the removed k1");
        same(100, m.remove(k[0]), "remove k0, the head of the cluster");
        for (int i : new int[]{2, 3, 4}) same(100 + i, m.get(k[i]), "get k" + i + " after k0 and k1 were removed");
        // k3 still lives further along the sequence than two tombstones; put must update it in place
        same(103, m.put(k[3], 999), "put of the existing k3 behind tombstones returns its old value");
        same(3, m.size(), "size after updating k3 behind tombstones");
        same(999, m.get(k[3]), "get k3 after update");
        same(999, m.remove(k[3]), "remove k3");
        need(!m.containsKey(k[3]), "k3 is still present after remove: a second copy was stored in a tombstone before it");
        same(null, m.put(k[1], 7), "reinsert of the removed k1 returns null");
        same(7, m.get(k[1]), "get of the reinserted k1");
        same(3, m.size(), "size after reinsert");
        return "deleting inside a cluster, then looking up, updating and reinserting keys behind tombstones, all correct";
    }

    static String negativeKeys() {
        Probes p = new Probes(); p.setLimit(10_000_000);
        OpenHashMap m = new OpenHashMap(p);
        int[] ks = {Integer.MIN_VALUE, Integer.MIN_VALUE + 1, -1, -2, -1024, Integer.MAX_VALUE, 0};
        int neg = 0; for (int k : ks) if (Lab2Hash.hash(k) < 0) neg++;
        for (int i = 0; i < ks.length; i++) m.put(ks[i], i);
        for (int i = 0; i < ks.length; i++) same(i, m.get(ks[i]), "get of key " + ks[i] + " (hash " + Lab2Hash.hash(ks[i]) + ")");
        for (int i = 0; i < 5000; i++) m.put(-i - 10, i);
        for (int i = 0; i < 5000; i++) same(i, m.get(-i - 10), "get of key " + (-i - 10));
        return "keys with negative hash values work (" + neg + " of " + ks.length + " special keys, and 5000 negative keys)";
    }

    static String resize() {
        Probes p = new Probes(); p.setLimit(500_000_000L);
        OpenHashMap m = new OpenHashMap(p);
        need(m.capacity() <= 64, "initial capacity should be 16, got " + m.capacity());
        Random r = new Random(9); HashMap<Integer, Integer> ref = new HashMap<>();
        while (ref.size() < 20_000) {
            int k = r.nextInt(), v = r.nextInt();
            same(ref.put(k, v), m.put(k, v), "put during growth");
            need(2L * m.size() <= m.capacity(), "size " + m.size() + " is more than half of capacity " + m.capacity());
        }
        same(20_000, m.size(), "size after 20000 distinct puts");
        for (Map.Entry<Integer, Integer> e : ref.entrySet()) same(e.getValue(), m.get(e.getKey()), "get after growth, key " + e.getKey());
        need(m.capacity() <= 16 * 20_000, "capacity " + m.capacity() + " is far larger than needed");
        return "20000 keys survive repeated growth; capacity " + m.capacity() + " keeps the live load at most 1/2";
    }

    interface Keys { int at(int i); }

    static String probesFor(Keys keys, int n, long seed) {
        Probes p = new Probes(); p.setLimit(2_000_000_000L);
        OpenHashMap m = new OpenHashMap(p);
        for (int i = 0; i < n; i++) m.put(keys.at(i), i);
        p.reset();
        for (int i = 0; i < n; i++) same(i, m.get(keys.at(i)), "get of key " + keys.at(i));
        need(p.count() > 0, "no probes were counted: read slots only through table.state(i)");
        double succ = p.count() / (double) n;
        p.reset();
        Random r = new Random(seed);
        for (int i = 0; i < n; i++) same(null, m.get(-1 - r.nextInt(1 << 30)), "get of an absent key");   // stored keys are all non-negative
        double uns = p.count() / (double) n;
        String d = String.format("average probes: successful %.2f (limit %.1f), unsuccessful %.2f (limit %.1f), load %.2f", succ, MAX_SUCCESSFUL, uns, MAX_UNSUCCESSFUL, n / (double) m.capacity());
        need(succ <= MAX_SUCCESSFUL && uns <= MAX_UNSUCCESSFUL, d);
        return d;
    }

    static String probesRandom() {
        final int n = 32_000; final int[] ks = new int[n];
        Random r = new Random(21); Set<Integer> seen = new HashSet<>();
        for (int i = 0; i < n; i++) { int k; do { k = r.nextInt() & 0x3FFFFFFF; } while (!seen.add(k)); ks[i] = k; }   // non-negative keys below 2^30
        return probesFor(i -> ks[i], n, 5);
    }

    static String probesStride() {
        return probesFor(i -> i * 1024, 32_000, 6);    // every key is a multiple of 1024: equal low ten bits
    }

    static String churn() {
        final int live = 2000, steps = 200_000;
        Probes p = new Probes(); p.setLimit(2_000_000_000L);
        OpenHashMap m = new OpenHashMap(p); HashMap<Integer, Integer> ref = new HashMap<>();
        Random r = new Random(33);
        int[] keys = new int[live]; int next = 0;
        for (int i = 0; i < live; i++) { keys[i] = next++; m.put(keys[i], i); ref.put(keys[i], i); }
        p.reset();
        for (int s = 0; s < steps; s++) {
            int j = r.nextInt(live);
            same(ref.remove(keys[j]), m.remove(keys[j]), "remove in churn step " + s);
            keys[j] = next++ * 7;                       // a fresh key, never used before
            same(null, m.put(keys[j], s), "put of a fresh key in churn step " + s);
            ref.put(keys[j], s);
            same(s, m.get(keys[j]), "get of the fresh key in churn step " + s);
        }
        same(live, m.size(), "size after churn");
        double per = p.count() / (3.0 * steps);         // three operations per step
        String d = String.format("%.2f probes per operation over %,d operations (limit %.1f), capacity %d for %d live keys", per, 3L * steps, MAX_CHURN_PER_OP, m.capacity(), live);
        need(per <= MAX_CHURN_PER_OP, d);
        need(m.capacity() <= 16 * live, "capacity " + m.capacity() + " keeps growing: tombstones are not cleaned up. " + d);
        return d;
    }

    public static void main(String[] args) {
        String name = args.length > 0 ? args[0] : "";
        try {
            String detail;
            switch (name) {
                case "basic": detail = basic(); break;
                case "random_ops": detail = randomOps(); break;
                case "cluster": detail = cluster(); break;
                case "negative_keys": detail = negativeKeys(); break;
                case "resize": detail = resize(); break;
                case "probes_random": detail = probesRandom(); break;
                case "probes_stride": detail = probesStride(); break;
                case "churn": detail = churn(); break;
                default: System.out.println("FAIL|unknown check " + name); return;
            }
            System.out.println("PASS|" + detail);
        } catch (Fail f) {
            System.out.println("FAIL|" + f.getMessage());
        } catch (UnsupportedOperationException e) {
            System.out.println("FAIL|not implemented yet: " + e.getMessage());
        } catch (Probes.BudgetExceeded e) {
            System.out.println("FAIL|" + e.getMessage());
        } catch (Throwable t) {
            StackTraceElement[] st = t.getStackTrace();
            System.out.println("FAIL|" + t.getClass().getSimpleName() + (t.getMessage() != null ? ": " + t.getMessage() : "") + (st.length > 0 ? " at " + st[0] : ""));
        }
    }
}
