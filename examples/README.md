# DETCHEM example corpus

Curated simulation folders used to design and test Python drivers
(`Channel`, `Equil`, `Batch`).

## Layout

```text
examples/
  <binary>/
    <case>/
      <binary>.inp     # application input (required)
      README.md        # what this case exercises
      ...              # chemistry files, outputs, logs
```

## Truth order

1. Working example `.inp` / real outputs — what the binary accepts
2. Specs under `docs/specs/` — optionality, types, defaults
3. Reference driver code under `src/detchem/drivers/Channel/`

## Index

See [INDEX.md](INDEX.md) for tags, outputs, and schema-coverage notes per case.
