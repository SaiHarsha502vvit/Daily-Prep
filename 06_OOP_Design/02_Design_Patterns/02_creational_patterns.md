# 🎨 Part 1: Creational Patterns

> **Navigation**: [← The 5W+H Framework](01_the_5w_h_framework.md) | [Chapter overview](../02_Design_Patterns.md) | [Structural Patterns →](03_structural_patterns.md)
> Page 2 of 4 in **Design Patterns: Complete Guide from Scratch**


## 1.1 Singleton Pattern

## What Is It?

A Singleton controls how callers obtain an instance and exposes one shared instance within a stated scope. For example, a Java static holder shares an instance among users of the same loaded class. A separate process or class loader can have its own copy.

Choose a scope from the requirement. An application may use a shared connection pool for one database configuration and a different pool for another. Passing a shared object through a constructor also lets the application control its lifetime and lets tests provide a separate instance.

In Spring, singleton scope means one instance per bean definition per container. Two bean definitions of the same Java class can have distinct instances. [Spring Framework bean scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html)

## 1.2 Factory Pattern

### 5W1H: Deep Understanding

```
WHAT: Creates objects WITHOUT exposing the creation logic to the client.
      The client asks for a TYPE, the factory returns the right object.

WHY:  Without Factory, object creation logic is SCATTERED everywhere:
      if-else chains in controllers, services, and utilities.
      When you add a new type, you modify EVERY location.
      Factory centralizes creation in ONE place.

ANALOGY — PIZZA RESTAURANT:
  You say: "I want Margherita"  (specify type)
  Kitchen: creates the pizza    (factory does creation)
  You get: a pizza             (you receive the object)
  You don't see the kitchen, you don't know the recipe,
  and if the recipe changes, your order doesn't change.

HOW IT WORKS INTERNALLY:
  1. All products implement a common INTERFACE (Animal, Shape, etc.)
  2. Factory method takes a TYPE parameter (string, enum)
  3. Factory returns the correct CONCRETE class based on type
  4. Client works with the INTERFACE — doesn't know concrete type

REAL-WORLD IN SPRING:
  Spring's BeanFactory IS a Factory pattern!
  You ask: context.getBean("userService")
  Spring returns: the UserServiceImpl (you don't create it)
  Spring's entire IoC container is a sophisticated Factory.

FACTORY vs ABSTRACT FACTORY:
  Factory: creates ONE type of product family
  Abstract Factory: creates FAMILIES of related products
  Example: UIFactory creates Button + TextField + Menu
           WindowsUIFactory → WindowsButton + WindowsTextField
           MacUIFactory     → MacButton + MacTextField
```

💡 **ANALOGY: Pizza Restaurant**

- You order "Margherita" → Kitchen creates it (you don't know how)
- You order "Pepperoni" → Kitchen creates it (different recipe)
- You just ask for a type, factory handles the creation

🔬 **Section Challenge — 1.2 Factory Pattern**

**Challenge 1 (Trace — Who/When/What):** Spring's `BeanFactory` IS a Factory. When you write `@Autowired UserService userService`, **who** calls the factory? **When** does bean creation happen? **What** determines if you get a new instance or the same one?

<details><summary>Answer</summary>

Spring resolves the dependency when it creates and wires the consuming bean. By default, an `ApplicationContext` initializes non-lazy singleton beans during startup. A prototype bean is created for each request to the container. If you inject a prototype directly into a singleton, that injection happens once when the singleton is created. The same injected instance can then be used for every call. Inject an object provider if the consumer needs to request a fresh instance on demand. [Bean scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html) · [Lazy initialization](https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-lazy-init.html)

</details>

## 1.3 Builder Pattern

### 5W1H: Deep Understanding

```
WHAT: Separates the construction of a complex object from its representation.
      Allows step-by-step construction with a fluent interface.

WHY:  The TELESCOPING CONSTRUCTOR anti-pattern:
      new User(name, email, phone, address, age, null, null, null, true);
      What are all these nulls? Which parameter is which? Error-prone.

      Builder solves this:
      User.builder().name("John").email("john@email.com").age(25).build();
      Clear, readable, self-documenting. Adding a defaulted optional field can preserve existing builder calls.

ANALOGY — SUBWAY SANDWICH:
  "I'll have a 6-inch Italian on wheat" (mandatory choices)
  "Add lettuce" (optional)
  "Add tomato" (optional)
  "No onions" (optional)
  "Toast it" (optional)
  "That's my order" (build!)

  A builder can expose optional steps. Its API defines any order
  requirements and how it constructs the result.

HOW IT WORKS INTERNALLY:
  1. Outer class (User) has a PRIVATE constructor
  2. Static inner class (User.Builder) has the same fields
  3. Each builder method sets a field and returns `this` (fluent chaining)
  4. build() method calls the private constructor with all collected values
  5. Allows VALIDATION in build() before creating the object

REAL-WORLD IN JAVA:
  StringBuilder, Stream API, HttpClient.newBuilder(),
  Spring's MockMvc, Lombok's @Builder annotation.
  ALL use the Builder pattern.

BUILDER + IMMUTABILITY:
  A builder can construct an immutable object. The result must
  also protect mutable inputs, for example by copying a list.
```

💡 **ANALOGY: Building a Custom Burger**

- Start with bun
- Add patty (or multiple)
- Add cheese (optional)
- Add vegetables (optional)
- Add sauces (optional)
- Build final burger

---

🔬 **Section Challenge — 1.3 Builder Pattern**

**Challenge 1 (Debug — Who/When/What):** The Builder has a `build()` method that calls `new User(this)`. **When** should validation happen — in each setter method or in `build()`? **What** goes wrong if you validate in setters?

<details><summary>Answer</summary>

Validate a completed combination in `build()`. For example, require an email when the final premium flag is set. A setter can validate a rule about its own argument immediately, such as a nonnegative age. Checking the premium rule in a setter would make its result depend on which of two fields was assigned first.

</details>

---

[← The 5W+H Framework](01_the_5w_h_framework.md) | [Chapter overview](../02_Design_Patterns.md) | [Structural Patterns →](03_structural_patterns.md)
