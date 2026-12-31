<p align="center">
  <img src="assets/iol-repository-banner.png" alt="IOL — Build from the first byte. A human-checked robot language." width="100%">
</p>

# IOL

An experimental, statically typed language for readable, human-reviewed robot programs.

IOL is designed around a staged bootstrap on RV32I. Its long-term goal is to make robot programs easier to inspect, permission-check, and stop safely.

## Project status

**Early development.** The Phase 0 language draft and Phase 1 Python prototype are in place. The production bootstrap has not started.

- The prototype runs the ten current examples and rejects ten invalid programs with located errors. Its robot calls are simulated, and timed loops run one iteration.
- The current Python loader, assembler, compiler, and interpreter are temporary scaffolding. They may check results; they must not be required to build IOL.
- The production build must follow `hex0` → `hex1` → `asm` → `iolc0` → `iolc`, with a hand-encoded `hex0` seed.
- `hex0` is the verified first seed. `hex1` has an RV32I implementation built through `hex0`; its QEMU valid/invalid matrix and GNU byte comparison pass. The `asm` production contract and a temporary reference checker are in place; its RV32I implementation has not started.
- Full production example coverage and reproducible stage fingerprints remain open work.

## Bootstrap principles

Every byte must be explainable, and every production tool must be rebuildable from the preceding stage. Keep an annotated source listing with each binary; each instruction comment records its address, meaning, and purpose. Record SHA-256 fingerprints and the tools and environment trusted to create the seed.

The repository rules are in [RULES.md](RULES.md). The language and hardware notes are in [knowledge.md](knowledge.md), and the detailed work history is in [LOG.md](LOG.md).

## Try the temporary scaffolding

From the repository root, run its tests:

```powershell
python -m unittest discover -s tests -v
```

To run the simulated IOL prototype on a source file:

```powershell
python prototype/iol.py path/to/program.iol
```

These Python commands help check the current draft. They are not the production bootstrap process.

## Repository map

| Path | Purpose |
|---|---|
| `assets/` | IOL monogram and README banner |
| `spec/` | Language and temporary tool specifications |
| `prototype/` | Temporary interpreter scaffolding |
| `bootstrap/` | `hex0`/`hex1` production sources and binaries, plus temporary Python checkers |
| `tests/` | Current scaffolding tests |
| `RULES.md` | Required bootstrap, safety, and verification rules |
| `SKILL.md` | Project workflow and phase gates |
| `knowledge.md` | Technical notes and references |
| `LOG.md` | Recorded work, commands, and results |

## Safety status

IOL is not ready to control physical hardware. No robot trials have been completed. Type checks and simulated fail-safe behavior do not prove that a program is safe. The eventual robot must keep a physical motor power cut-off and must stop motors on sensor failure or program failure.

## Creator

Created by **Yaser Ahmmed Ratul** in Bangladesh.
