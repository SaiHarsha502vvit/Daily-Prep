import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

final class OrderPricing {
    interface LegacyPriceFeed {
        String decimalPrice(String sku);
    }

    interface QuoteSource {
        long unitPriceCents(String sku);
    }

    record DecimalQuoteAdapter(LegacyPriceFeed feed) implements QuoteSource {
        @Override
        public long unitPriceCents(String sku) {
            var amount = new BigDecimal(feed.decimalPrice(sku));
            if (amount.signum() < 0) {
                throw new IllegalArgumentException("Price must be nonnegative");
            }
            return amount.movePointRight(2).longValueExact();
        }
    }

    static final class CountingQuoteSource implements QuoteSource {
        private final QuoteSource delegate;
        private int attempts;

        CountingQuoteSource(QuoteSource delegate) {
            this.delegate = delegate;
        }

        int attempts() {
            return attempts;
        }

        @Override
        public long unitPriceCents(String sku) {
            attempts++;
            return delegate.unitPriceCents(sku);
        }
    }

    record Line(String sku, int quantity, long unitPriceCents) {
        Line {
            if (sku.isBlank() || quantity <= 0 || unitPriceCents < 0) {
                throw new IllegalArgumentException("Invalid order line");
            }
        }

        long subtotalCents() {
            return Math.multiplyExact(unitPriceCents, quantity);
        }
    }

    static final class Order {
        private final long limitCents;
        private final List<Line> lines = new ArrayList<>();
        private boolean placed;

        Order(long limitCents) {
            if (limitCents < 0) {
                throw new IllegalArgumentException("Limit must be nonnegative");
            }
            this.limitCents = limitCents;
        }

        void addLine(String sku, int quantity, long unitPriceCents) {
            if (placed) {
                throw new IllegalStateException("Order already placed");
            }
            var line = new Line(sku, quantity, unitPriceCents);
            long candidate = Math.addExact(totalCents(), line.subtotalCents());
            if (candidate > limitCents) {
                throw new IllegalStateException("Order limit exceeded");
            }
            lines.add(line);
        }

        List<Line> lines() {
            return List.copyOf(lines);
        }

        long totalCents() {
            long sum = 0;
            for (Line line : lines) {
                sum = Math.addExact(sum, line.subtotalCents());
            }
            return sum;
        }

        boolean isPlaced() {
            return placed;
        }

        void place() {
            if (placed || lines.isEmpty()) {
                throw new IllegalStateException("Order cannot be placed");
            }
            placed = true;
        }
    }
}
