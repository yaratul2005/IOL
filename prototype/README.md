# Phase 1 Python prototype

This is a throwaway interpreter for exercising the Phase 0 language draft. It parses and type-checks the supported grammar before executing a program.

Run the tests from the repository root:

```powershell
python -m unittest discover -s tests -v
```

Run a program:

```powershell
python prototype/iol.py path/to/program.iol
```

`distance.is_near()` defaults to `false` in the command-line runner. Pass `--sensor-near` to simulate a near or invalid reading. Device calls print simulated motor events; the prototype does not access hardware. Each `loop every N ms` body runs once to keep prototype runs finite. Runtime traps stop the simulated motor when the program has motor permission.

The interpreter is a Phase 1 experiment, not a production compiler, board runtime, or proof of robot safety.
