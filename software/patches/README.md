# OpenFlight: which version, and what we changed

`../openflight` is a copy of [OpenFlight](https://github.com/open-flight/openflight) at exactly this version:

- branch `feat/iwr-self-trigger`
- commit `a998b36fbe2964b67b6e771608ec138102c374f8`, December 29, 2026
- license AGPL-3.0, the same as our software. Its `LICENSE` is in the copy.

**No patches yet.** The copy is unchanged. When one is needed it goes here as a `.patch` file with the reason at the top.

**Only part of it is here:** `src/openflight`, `config`, `drivers`, `scripts/setup`, `pyproject.toml`, `README.md` and `LICENSE`, about 3 MB. The whole repository is 223 MB, mostly recordings, case designs, camera models and radar firmware files. Left out for now: its tests, recordings, screen, firmware and documentation.

`openflight.manifest` lists every file with its git hash at that version. `tests/test_openflight_copy.py` compares the copy with it, so a change that isn't in a patch fails.

**OpenFlight's own tests** need the parts left out here, so they run on the full version:

```sh
git clone https://github.com/open-flight/openflight && cd openflight
git checkout a998b36fbe2964b67b6e771608ec138102c374f8
uv sync --extra camera && uv run pytest -n auto
```

**To move to a newer version:** do it on its own branch, copy the same folders, write the new manifest with `git ls-tree -r <commit> <the folders above>`, apply the patches again, and run OpenFlight's tests, ours, and `tools/replay.py`.
