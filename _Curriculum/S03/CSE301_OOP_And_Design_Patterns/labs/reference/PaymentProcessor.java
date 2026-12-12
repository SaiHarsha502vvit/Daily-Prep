import java.math.BigDecimal;
import java.util.HashMap;
import java.util.Map;

final class PaymentProcessor {
    record PaymentRequest(String customerId, BigDecimal amount) {}
    record PaymentResult(boolean success, String message) {}

    interface PaymentStrategy {
        String name();
        PaymentResult process(PaymentRequest request);
    }

    private final Map<String, PaymentStrategy> strategies = new HashMap<>();

    void register(PaymentStrategy strategy) {
        if (strategies.putIfAbsent(strategy.name(), strategy) != null) {
            throw new IllegalArgumentException("Duplicate gateway: " + strategy.name());
        }
    }

    PaymentResult process(String gateway, PaymentRequest request) {
        var strategy = strategies.get(gateway);
        if (strategy == null) {
            throw new IllegalArgumentException("Unknown gateway: " + gateway);
        }
        return strategy.process(request);
    }
}
