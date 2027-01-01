# Build steps (instructions page and PDF)

71 steps with pictures drawn from the 3D model of Foss Launch 1.6.

- steps.mjs: all texts, screws, pin chart, connector list. Numbers of steps are made by itself, `{a2}` in a text becomes a link to that step.
- scenes.mjs: the pictures, one line each. web/render.js draws them (three.js), shoot.mjs saves them to out/.
- count.mjs adds up the screws, cover.mjs lists model parts that never appear as new.

Do it again after a CAD change:

1. In the CAD kernel: model.export to a json file (all parts with matrices). Then `python3 pack.py that.json` (writes web/geo.bin and geo.json). Then `python3 testpiece.py` adds the thread test piece.
2. three.min.js (r128 or so) goes into web/.
3. `node shoot.mjs all 0 3`, `all 1 3`, `all 2 3` at the same time, then `node shoot.mjs th-`. It prints ERR for missing parts or labels that overlap.
4. `node cover.mjs`, `node count.mjs`: compare with the parts count.
5. Write used.txt (picture ids), `python3 pics.py`, `bash pdf.sh` (page/index.html and pdf/out.pdf), `node look.mjs` for screenshots.
6. Publish page/ again with publish_files, copy the PDF.

The paths in the scripts start with /home/user/ins.
