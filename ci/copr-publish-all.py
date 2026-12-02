#!/usr/bin/env python3
"""Submit EVERY package SRPM to a COPR project in one shot (ungated).

Used to populate a fresh COPR project (e.g. @SonicDE/SonicDE) that has an
already-filled sibling project (e.g. @SonicDE/SonicDE-dev) configured as an
additional repo dependency. Because every in-project BuildRequires already
resolves from the dep repo, tier gating is unnecessary — all packages are
submitted immediately and COPR builds them in parallel.

Respects ci/exclude-arches.json exactly like copr-submit-levels.py:
per-package arch keys (e.g. "ppc64le" for the Qt WebEngine set) and
full-chroot keys (the fedora-* fc-skip lists) are honoured, so the same
invocation can be used for both the el10 chroots and the fedora chroots —
each with its own SRPM directory (SRPMs are flavor-specific).

A JSON --state file records submitted build ids per package, so the script
is resume-safe: re-run the same command to continue after an interruption.
Packages already submitted are never resubmitted.

Example — publish the el10 flavors to the production project:

    python3 ci/copr-publish-all.py \\
        --project @SonicDE/SonicDE \\
        --srpm-dir /path/to/rpmbuild/SRPMS \\
        --chroots epel-10-x86_64 epel-10-aarch64 epel-10-ppc64le \\
                  rhel+epel-10-x86_64 rhel+epel-10-aarch64 rhel+epel-10-ppc64le \\
                  alma+epel-10-x86_64_v2 \\
        --state copr-state-publish-el10.json

    python3 ci/copr-publish-all.py \\
        --project @SonicDE/SonicDE \\
        --srpm-dir /path/to/rpmbuild-fc/SRPMS \\
        --chroots fedora-44-x86_64 fedora-44-aarch64 fedora-44-ppc64le \\
                  fedora-45-x86_64 fedora-45-aarch64 fedora-45-ppc64le \\
        --state copr-state-publish-fc.json
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

# Reuse the orchestrator's machinery verbatim (srpm_index, pkg_chroots,
# spec_name, submit, exclude-arches handling) so selection logic can never
# drift between the gated pipeline and this flat publisher.
_spec = importlib.util.spec_from_file_location(
    "copr_submit_levels", HERE / "copr-submit-levels.py")
csl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(csl)

SKIP_DIRS = {"deleted", "ci", "docs"}


def spec_dirs():
    """active package dirs -> spec Name (dirs containing a .spec file)."""
    out = {}
    for d in sorted(REPO.iterdir()):
        if (not d.is_dir() or d.name.startswith(".")
                or d.name.startswith("_") or d.name in SKIP_DIRS):
            continue
        specs = list(d.glob("*.spec"))
        if not specs:
            continue
        name = None
        for line in specs[0].read_text(errors="replace").splitlines():
            m = re.match(r"^Name:\s*(\S+)", line)
            if m and "%{" not in m.group(1):
                name = m.group(1).strip()
                break
        out[d.name] = name or d.name
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default="@SonicDE/SonicDE",
                    help="COPR project (default: %(default)s)")
    ap.add_argument("--srpm-dir", required=True,
                    help="directory of flavor-specific SRPMs")
    ap.add_argument("--chroots", nargs="+", required=True,
                    help="chroots to submit every package to")
    ap.add_argument("--state", required=True,
                    help="resume-state JSON file")
    ap.add_argument("--packages", nargs="+",
                    help="limit to these package dir names")
    ap.add_argument("--dry-run", action="store_true",
                    help="show what would be submitted")
    a = ap.parse_args()

    csl.REPO = REPO
    csl.PROJECT = a.project
    csl.SRPMS = Path(a.srpm_dir)

    state = {}
    if Path(a.state).exists():
        state = json.loads(Path(a.state).read_text())
    state.setdefault("submitted", {})

    pkgs = spec_dirs()
    if a.packages:
        wanted = set(a.packages)
        missing = wanted - set(pkgs)
        if missing:
            print(f"ADVARSEL: ukendte package-dirs: {sorted(missing)}")
        pkgs = {d: n for d, n in pkgs.items() if d in wanted}

    submitted = state["submitted"]
    todo = [(d, n) for d, n in pkgs.items() if d not in submitted]
    print(f"{len(todo)} pakker at submitte "
          f"({len(submitted)} allerede i state)", flush=True)

    errors = {}
    for i, (d, name) in enumerate(todo, 1):
        chroots = csl.pkg_chroots(name, a.chroots)
        srpm = csl.newest_srpm(name)
        if not chroots:
            print(f"[{i}/{len(todo)}] {d}: ingen tilladte chroots — skipper",
                  flush=True)
            submitted[d] = {"skipped": "no-chroots"}
            continue
        if not srpm:
            print(f"[{i}/{len(todo)}] {d}: INGEN SRPM fundet for {name} — "
                  f"skipper", flush=True)
            submitted[d] = {"skipped": "no-srpm"}
            continue
        if a.dry_run:
            print(f"[{i}/{len(todo)}] {d}: {srpm.name} -> {chroots}",
                  flush=True)
            continue
        bid, err = csl.submit(srpm, chroots)
        if bid:
            print(f"[{i}/{len(todo)}] {d}: build {bid} "
                  f"({srpm.name})", flush=True)
            submitted[d] = {"id": bid, "srpm": srpm.name,
                            "chroots": chroots}
        else:
            print(f"[{i}/{len(todo)}] {d}: SUBMIT-FEJL: {err}", flush=True)
            errors[d] = err
            submitted[d] = {"error": err, "srpm": srpm.name,
                            "chroots": chroots}
        Path(a.state).write_text(json.dumps(state, indent=1))

    Path(a.state).write_text(json.dumps(state, indent=1))
    if a.dry_run:
        return
    if errors:
        print(f"\n{len(errors)} pakker med fejl:", flush=True)
        for d, e in errors.items():
            print(f"  {d}: {e}", flush=True)
        print("Ret og kør igen — submitted-pakker springes over.", flush=True)
        sys.exit(2)
    print(f"\nFÆRDIG — {len(submitted)} pakker submittet til {a.project}.",
          flush=True)


if __name__ == "__main__":
    main()
