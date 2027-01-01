# How changes are made

1. Put each change on its own branch and open a pull request. Nothing goes straight into `main`.
2. Someone other than the author checks it.
3. The project owner approves it before it is merged.

**Leave a note.** Every change adds an entry at the top of the `CHANGES.md` in the folder it belongs to, saying what changed and why:

- [hardware/CHANGES.md](hardware/CHANGES.md) for the model, prints, parts, wiring, assembly and radar boards
- [software/CHANGES.md](software/CHANGES.md) for the software and screen

**When a printed part changes**, update all of these together: the source and STEP files in `hardware/cad`, the single STL, the plate it is on, and any assembly step that names it.

**Say what was checked.** Keep measured, simulated and guessed apart.

**Do not add** private information, purchase records, or files that belong to someone else, such as other companies' manuals, photos or logos.
