/** Provided. The hash function every OpenHashMap must start from. Half of its values are negative. */
public final class Lab2Hash {
    private Lab2Hash() {}
    /** Multiplication by an odd constant: a bijection on 32-bit ints. hash(Integer.MIN_VALUE) == Integer.MIN_VALUE. */
    public static int hash(int key) { return key * 0x9E3779B1; }
}
