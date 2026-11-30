# JVM (Java / Kotlin / Scala)

## Layer map
| Layer | Tools |
|---|---|
| L1 types/architecture | sealed types, records, nullability annotations / Kotlin null-safety, module system, package-private by default |
| L2 static | ArchUnit (layer and dependency rules as tests), Checkstyle, SpotBugs, Error Prone + NullAway, PMD, detekt/ktlint (Kotlin), Scalafix/Wartremover (Scala), Gradle/Maven Enforcer |
| L3 verification | JUnit 5, jqwik (property), Testcontainers, Pitest (mutation), Selenium/Playwright |
| Enforcement | CI `./gradlew check` or `mvn verify` with failing severity |

## Boundaries
ArchUnit example: `noClasses().that().resideInAPackage("..domain..").should().dependOnClassesThat().resideInAPackage("..infra..")`.
Write architecture rules as ordinary unit tests so they run everywhere tests run.
