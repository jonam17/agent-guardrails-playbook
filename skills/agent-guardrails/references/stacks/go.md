# Go

## Layer map
| Layer | Tools |
|---|---|
| L1 types/architecture | small interfaces, `internal/` packages (compiler-enforced visibility), typed IDs, sealed-style interfaces |
| L2 static | golangci-lint (`depguard`, `forbidigo`, `gocritic`, `errcheck`, `revive`), custom analyzers via `go/analysis`, `arch-go` |
| L3 verification | `go test -race`, table tests, native fuzzing (`go test -fuzz`), `testing/quick`, `rapid` (property) |
| Enforcement | pre-commit/lefthook + CI `golangci-lint run && go test -race ./...` |

## Banning APIs
`forbidigo` patterns (e.g. `^fmt\.Print`, `^time\.Sleep$`) with custom messages; `depguard` for package imports
(see `assets/examples/go.golangci.yml`). `internal/` already enforces boundaries: use it deliberately.

## Gotchas
Prefer `go/analysis` custom analyzers over regex when the rule needs type information.
