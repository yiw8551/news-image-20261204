#!/usr/bin/env python3
"""Entry point for news-image-20261204 v1.

Copies the pre-rendered entry.png (built by render.py in this repository)
to the output path make.fun requires: argv[1], else $MAKEFUN_OUTPUT_DIR,
else /output. Standard library only; byte-for-byte deterministic.
"""
import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    if len(sys.argv) > 1:
        out = sys.argv[1]
    else:
        out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if os.path.isdir(out):
        out = os.path.join(out, "entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    shutil.copyfile(src, out)


if __name__ == "__main__":
    main()
