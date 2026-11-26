#!/usr/bin/env python3
"""Gather license texts from official Qt source archives into one file.

Qt contains many other projects, and Qt WebEngine contains Chromium. Archives are only read: nothing is unpacked
to disk or run. It deliberately collects more than the build uses, so nothing is left out by guessing.
Usage: python3 -I tools/qt_licenses.py OUTPUT.txt.gz ARCHIVE.tar.xz [ARCHIVE.tar.xz ...]
"""
import gzip
import hashlib
import re
import sys
import tarfile

NAME = re.compile(r"^(LICEN[CS]E|COPYING|COPYRIGHT|NOTICE)([._-].*)?$", re.I)
CODE = re.compile(r"\.(py|js|ts|cc|cpp|c|h|java|gni|gn|json|html|png|sh|pl|go|rs|xml|yaml|yml|ya?pf)$", re.I)
SKIP = re.compile(r"/(test|tests|testdata|test_data|web_tests|fuzz\w*)/", re.I)


def main(target, *sources):
    texts, paths = {}, 0
    for source in sources:
      with tarfile.open(source, "r|xz") as archive:
        for member in archive:
            name = member.name.rsplit("/", 1)[-1]
            if not (member.isfile() and NAME.match(name) and not CODE.search(name)
                    and not SKIP.search(member.name) and 0 < member.size < 1_000_000):
                continue
            text = archive.extractfile(member).read().decode("utf-8", "replace").strip()
            if text:
                key = hashlib.sha256(text.encode()).hexdigest()
                texts.setdefault(key, (text, []))[1].append(member.name)
                paths += 1
    with gzip.GzipFile(target, "wb", mtime=0) as out:
        out.write(b"License texts found in Qt source archives. The list may include parts that\n"
                  b"are not in this build. Identical texts appear once, under every folder that has them.\n")
        for text, where in sorted(texts.values(), key=lambda t: t[1][0]):
            out.write(("\n\n" + "=" * 90 + "\n" + "\n".join(sorted(where)) + "\n" + "=" * 90 + "\n\n" + text + "\n").encode())
    print(f"{paths} license files, {len(texts)} different texts")


if __name__ == "__main__":
    main(*sys.argv[1:])
