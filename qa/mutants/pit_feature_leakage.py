"""Partial fixes for pit-feature-leakage.

The oracle replaces six modules. Each mutant fixes five of them and leaves one
as shipped, so every defect must be caught on its own: a verifier that passes
any of these would accept a pipeline that still leaks.
"""

MODULES = {
    "io": "survivorship: membership filtered to symbols alive on the last date",
    "features": "centred rolling mean that averages ten future days",
    "normalize": "z-score on each symbol's full-sample mean and deviation",
    "fundamentals": "filings joined on period end; restatements applied from the start",
    "labels": "delisted names get a missing label instead of the final return",
    "split": "purge counted in calendar days, no embargo after the test window",
}


def _skip(module):
    def edit(solution):
        solve = solution / "solve.sh"
        text = solve.read_text()
        old = "for module in io features normalize fundamentals labels split; do"
        assert old in text, "solve.sh changed; update the mutant"
        keep = " ".join(m for m in MODULES if m != module)
        solve.write_text(text.replace(old, f"for module in {keep}; do"))
        (solution / "pitpipe" / f"{module}.py").unlink()
    return edit


MUTANTS = {f"leaves-{m}-unfixed": (why, _skip(m)) for m, why in MODULES.items()}
