import java.util.Arrays;
import java.util.Random;

/**
 * Provided class, used by check_lab3.py (you can also run it by hand):
 *   java Lab3Harness merge|quick|select KIND N SEEDS LIMIT
 * KIND is one of: empty one equal sorted reverse dups random.
 * It runs SEEDS independent trials, checks every result, and prints one line:
 *   OK AVERAGE-COMPARISONS MAXIMUM-COMPARISONS      or      FAIL REASON
 */
public class Lab3Harness {

    static Item[] make(String kind, int n, long seed) {
        Random r = new Random(7919 + seed);
        int[] keys = new int[n];
        for (int i = 0; i < n; i++) {
            switch (kind) {
                case "equal":   keys[i] = 5; break;
                case "sorted":  keys[i] = i; break;
                case "reverse": keys[i] = n - i; break;
                case "dups":    keys[i] = r.nextInt(10); break;
                default:        keys[i] = i; break;      // random is shuffled below; empty/one have 0 or 1 items
            }
        }
        if (kind.equals("random")) {
            for (int i = n - 1; i > 0; i--) {
                int j = r.nextInt(i + 1);
                int t = keys[i];
                keys[i] = keys[j];
                keys[j] = t;
            }
        }
        Item[] a = new Item[n];
        for (int i = 0; i < n; i++) {
            a[i] = new Item(keys[i], i);
        }
        return a;
    }

    /** Returns null if out is a sorted permutation of in (and stable if asked), else a reason. */
    static String verify(Item[] out, Item[] in, boolean stable, boolean sorted) {
        int n = in.length;
        if (out.length != n) return "length changed";
        boolean[] seen = new boolean[n];
        for (Item x : out) {
            if (x == null || x.id < 0 || x.id >= n || seen[x.id] || in[x.id] != x) {
                return "output is not a permutation of the input";
            }
            seen[x.id] = true;
        }
        if (!sorted) return null;
        for (int i = 1; i < n; i++) {
            if (out[i - 1].key > out[i].key) return "not sorted at position " + i;
            if (stable && out[i - 1].key == out[i].key && out[i - 1].id > out[i].id) {
                return "not stable: equal keys " + out[i - 1] + " and " + out[i] + " changed order";
            }
        }
        return null;
    }

    public static void main(String[] args) {
        String algo = args[0];
        String kind = args[1];
        int n = Integer.parseInt(args[2]);
        int seeds = Integer.parseInt(args[3]);
        long limit = Long.parseLong(args[4]);
        long total = 0;
        long max = 0;
        try {
            for (int s = 0; s < seeds; s++) {
                Item[] in = make(kind, n, s);
                Item[] a = in.clone();
                CountingComparator c = new CountingComparator(limit);
                Random rnd = new Random(s);
                String bad;
                if (algo.equals("merge")) {
                    Lab3Student.mergeSort(a, c);
                    bad = verify(a, in, true, true);
                } else if (algo.equals("quick")) {
                    Lab3Student.quickSort(a, c, rnd);
                    bad = verify(a, in, false, true);
                } else {
                    if (n == 0) {
                        System.out.println("OK 0 0");
                        return;
                    }
                    int[] sortedKeys = new int[n];
                    for (int i = 0; i < n; i++) sortedKeys[i] = in[i].key;
                    Arrays.sort(sortedKeys);
                    int[] ks = {n / 2, 0, n - 1, rnd.nextInt(n)};
                    int k = ks[s % 4];
                    Item got = Lab3Student.quickSelect(a, k, c, rnd);
                    if (got == null || got.key != sortedKeys[k]) {
                        System.out.println("FAIL k=" + k + ": returned " + got + ", expected key " + sortedKeys[k]);
                        return;
                    }
                    bad = verify(a, in, false, false);   // a may be reordered but must still hold the same items
                }
                if (bad != null) {
                    System.out.println("FAIL " + bad);
                    return;
                }
                total += c.count();
                max = Math.max(max, c.count());
            }
            System.out.println("OK " + (total / seeds) + " " + max);
        } catch (CountingComparator.LimitExceeded e) {
            System.out.println("FAIL " + e.getMessage());
        } catch (StackOverflowError e) {
            System.out.println("FAIL stack overflow (recursion far too deep)");
        } catch (Throwable e) {
            System.out.println("FAIL " + e);
        }
    }
}
