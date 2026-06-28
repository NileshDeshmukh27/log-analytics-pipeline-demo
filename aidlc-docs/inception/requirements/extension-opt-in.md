# Extension Opt-In Questions

The following optional extensions are available for this project. Please answer each to configure your workflow.

---

## Question 6: Security Extensions

Should security extension rules be enforced for this project?

A) Yes — enforce all SECURITY rules as blocking constraints (recommended for production-grade applications)
B) No — skip all SECURITY rules (suitable for PoCs, prototypes, and experimental projects)
X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 7: Property-Based Testing Extensions

Should property-based testing rules be enforced for this project?

A) Yes — enforce property-based testing rules alongside standard unit tests (recommended for data processing, algorithms, serialization, and business logic with complex invariants)
B) No — skip property-based testing rules (standard unit tests with pytest/jest/JUnit are sufficient)
X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 8: Resiliency Extensions

Should the resiliency baseline be applied to this project?

This extension applies directional, design-time best practices for building resilient systems, derived from the AWS Well-Architected Framework (Reliability Pillar). It is a starting point that scaffolds good resiliency decisions early — not a substitute for a formal review.

A) Yes — apply the resiliency baseline as directional best practices (recommended for business-critical workloads)
B) No — skip the resiliency baseline (suitable for PoCs, prototypes, and experimental projects)
X) Other (please describe after [Answer]: tag below)

[Answer]: A
