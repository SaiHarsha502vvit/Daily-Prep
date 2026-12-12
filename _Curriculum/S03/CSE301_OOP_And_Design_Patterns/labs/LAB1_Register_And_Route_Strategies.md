# Lab 1. Register and route payment strategies

Allow 75 minutes. Use JDK 21. Start with Part B1 in [OOP-PS1](../../../../06_OOP_Design/06b_PROBLEM_SETS.md#problem-set-oop-ps1--solid-principles). That problem already defines the request, result, strategy, and processor roles. This lab uses fictional gateways and checks the registry contract without contacting a service.

## Trace the contract

Two strategies are registered under `manual-review` and `training-credit`. Predict which object sees the request when the caller supplies `manual-review`. Predict what happens if the chosen strategy declines. Then predict the outcome if another strategy tries to register under the same name. The selected strategy owns the payment result. The processor owns name lookup and registration.

## Implement and check

Create `PaymentProcessor.java` in your own folder. Define these types inside the class to keep the exercise in one file.

| Type or method | Contract |
| --- | --- |
| `PaymentRequest` record | Holds a `String customerId` and `BigDecimal amount`. |
| `PaymentResult` record | Holds a `boolean success` and `String message`. |
| `PaymentStrategy` interface | Declares `String name()` and `PaymentResult process(PaymentRequest request)`. |
| `void register(PaymentStrategy strategy)` | Register a strategy under its nonempty name. Reject a duplicate with `IllegalArgumentException` and preserve the previous registration. |
| `PaymentResult process(String gateway, PaymentRequest request)` | Look up the exact name. For a registered name, pass the original request once and return the selected strategy's result. For an unknown name, throw `IllegalArgumentException`. |

The checker uses initialized requests, strategy instances, and names. Each processor has its own registrations.

Run the following commands from CSE301. Replace the path with your source file.

```powershell
javac -d out labs/PaymentProcessorCheck.java PATH_TO_YOUR_COPY/PaymentProcessor.java
java -cp out PaymentProcessorCheck
```

A successful run prints `Payment strategy checks passed.` Read the [reference](reference/PaymentProcessor.java) after your attempt.

Add a third fake strategy to the check program and give it a result distinct from the existing two. Run the checks with your addition. Explain which edits a third strategy needed and why replacing a registered strategy silently would make the caller's result depend on registration order.

| Points | Evidence |
| ---: | --- |
| 4 | Delegation forwards the input and preserves a strategy's result. |
| 3 | Unknown names and duplicate registrations follow the contract. Registries are independent. |
| 3 | The third strategy is registered successfully without editing the processor. The explanation connects duplicate registration to unpredictable behaviour. |
