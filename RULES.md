# IOL Rules

**Language:** IOL · **Creator:** Yaser Ahmmed Ratul · **Country:** Bangladesh

## Primary rule
Every byte must be explained, and every tool must be rebuildable from the tool before it.

## Bootstrap rules
1. **One hand-made seed.** Only `hex0` is encoded entirely by hand. Keep it very small.
2. **No outside builder.** Python, C and GNU tools may check results, but must never be required to build IOL. The existing Python tools are temporary scaffolding.
3. **Source with every binary.** Each instruction has a comment giving its address, meaning and purpose.
4. **One step at a time.** `hex0` → `hex1` → `asm` → `iolc0` → `iolc`.
5. **Prove before climbing.** A stage must run, pass valid and invalid tests, and match its expected bytes.
6. **Rebuild from scratch.** One documented process recreates every stage from the seed with identical results.
7. **Record fingerprints.** Save the SHA-256 checksum of each binary.
8. **Declare what you trust.** List the chip, firmware, emulator and the tools used to create the seed.

## Safety rules
9. **Fail safely.** Bad input stops with an error. A failed robot program leaves motors off.
10. **People stay in control.** Robots have a physical power cut-off and programs use only granted permissions. No feature may evade monitoring, shutdown or permissions.

## Honesty rules
11. **Spec first.** If code and spec disagree, fix one in the same commit.
12. **Claim only what was tested.** Record the command, output and date in `LOG.md`.

## Before every commit
- [ ] Can I explain the new bytes or code?
- [ ] Can I rebuild it from the earlier stage?
- [ ] Do valid and invalid tests pass?
- [ ] Are the spec and `LOG.md` up to date?

If any answer is no, fix it before moving on. A check that does not yet apply should be marked "not applicable" with a reason.
