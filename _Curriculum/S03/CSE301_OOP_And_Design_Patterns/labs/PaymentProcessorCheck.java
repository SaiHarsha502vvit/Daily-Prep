import java.math.BigDecimal;

final class PaymentProcessorCheck {
    private static final class Probe implements PaymentProcessor.PaymentStrategy {
        private final String name;
        private final PaymentProcessor.PaymentResult result;
        private int calls;
        private PaymentProcessor.PaymentRequest received;

        Probe(String name, boolean success) {
            this.name = name;
            this.result = new PaymentProcessor.PaymentResult(success, name);
        }

        public String name() {
            return name;
        }

        public PaymentProcessor.PaymentResult process(PaymentProcessor.PaymentRequest request) {
            calls++;
            received = request;
            return result;
        }
    }

    private static void check(boolean condition, String explanation) {
        if (!condition) {
            throw new AssertionError(explanation);
        }
    }

    private static void expectIllegalArgument(Runnable action) {
        try {
            action.run();
        } catch (IllegalArgumentException expected) {
            return;
        }
        throw new AssertionError("Expected IllegalArgumentException");
    }

    public static void main(String[] args) {
        var processor = new PaymentProcessor();
        var first = new Probe("manual-review", false);
        var second = new Probe("training-credit", true);
        var replacement = new Probe(first.name(), true);
        var request = new PaymentProcessor.PaymentRequest("test-42", new BigDecimal("12.50"));
        processor.register(first);
        processor.register(second);

        check(processor.process(first.name(), request).equals(first.result), "Preserve a declined result");
        check(first.received == request && first.calls == 1, "Delegate the original request once");
        check(second.calls == 0, "Use only the selected strategy");
        check(processor.process(second.name(), request).equals(second.result), "Delegate to a second strategy");
        check(second.received == request && second.calls == 1, "Pass the original request to the second strategy");

        expectIllegalArgument(() -> processor.process("missing", request));
        expectIllegalArgument(() -> processor.process("MANUAL-REVIEW", request));
        check(first.calls == 1 && second.calls == 1, "Unknown gateways must not delegate");
        expectIllegalArgument(() -> processor.register(replacement));
        check(processor.process(first.name(), request).equals(first.result), "Failed registration must preserve the original");
        check(first.calls == 2 && replacement.calls == 0, "Duplicate names must not replace the original");

        var isolated = new PaymentProcessor();
        expectIllegalArgument(() -> isolated.process(first.name(), request));
        System.out.println("Payment strategy checks passed.");
    }
}
