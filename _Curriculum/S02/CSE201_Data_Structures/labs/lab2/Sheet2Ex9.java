import java.util.*;
public class Sheet2Ex9 {
    static long eq = 0, cmp = 0;
    static class KeyNC { final int id; KeyNC(int id) { this.id = id; } public int hashCode() { return id & 15; } public boolean equals(Object o) { eq++; return o instanceof KeyNC && ((KeyNC) o).id == id; } }
    static class KeyC implements Comparable<KeyC> { final int id; KeyC(int id) { this.id = id; } public int hashCode() { return id & 15; } public boolean equals(Object o) { eq++; return o instanceof KeyC && ((KeyC) o).id == id; } public int compareTo(KeyC o) { cmp++; return Integer.compare(id, o.id); } }
    public static void main(String[] a) {
        int n = 64000;
        HashMap<KeyNC, Integer> m1 = new HashMap<>(); HashMap<KeyC, Integer> m2 = new HashMap<>();
        KeyNC[] k1 = new KeyNC[n]; KeyC[] k2 = new KeyC[n];
        for (int i = 0; i < n; i++) { k1[i] = new KeyNC(i); k2[i] = new KeyC(i); m1.put(k1[i], i); m2.put(k2[i], i); }
        eq = 0; cmp = 0; for (int i = 0; i < n; i += 64) m1.get(k1[i]);
        System.out.printf("not Comparable: %.1f equals calls per get (1000 gets)%n", eq / 1000.0);
        eq = 0; cmp = 0; for (int i = 0; i < n; i += 64) m2.get(k2[i]);
        System.out.printf("Comparable:     %.1f equals + %.1f compareTo calls per get%n", eq / 1000.0, cmp / 1000.0);
        try {
            java.lang.reflect.Field f = HashMap.class.getDeclaredField("table"); f.setAccessible(true);
            System.out.println("table length: " + ((Object[]) f.get(m1)).length + ", bins in use: 16, keys per bin: " + n / 16);
        } catch (Exception e) { System.out.println("could not read the table: " + e); }
    }
}
