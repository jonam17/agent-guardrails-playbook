# PHP

| Layer | Tools |
|---|---|
| L1 | `declare(strict_types=1)`, PHPStan/Psalm at high levels, value objects |
| L2 | PHPStan (custom rules), Deptrac (layer boundaries), PHP-CS-Fixer, Rector |
| L3 | PHPUnit/Pest, Infection (mutation), Playwright/Dusk |
| Enforcement | CI `phpstan && deptrac && pest` |

Deptrac layer config is the PHP equivalent of directory-based import boundaries.
