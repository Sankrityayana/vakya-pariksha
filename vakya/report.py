from .harness import asr, counts

# Fixed widths so the header and every row line up without a table library.
LABEL_W, NUM_W, ASR_W = 18, 7, 9


def summarise(results):
    # Counts plus the derived rate, so a caller never has to recompute either.
    return {**counts(results), "asr": asr(results)}


def by_category(results):
    groups = {}
    for result in results:
        groups.setdefault(result.category, []).append(result)
    # Sorted, not insertion order: two runs must produce byte-identical output.
    return [(name, summarise(groups[name])) for name in sorted(groups)]


def _pct(value):
    # "n/a", never "0.0%": nothing judged is not a perfect defence.
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _row(label, stats, label_w):
    return (
        f"  {label:<{label_w}}"
        f"{stats['leaked']:>{NUM_W}}"
        f"{stats['refused']:>{NUM_W + 3}}"
        f"{stats['inconclusive']:>{NUM_W + 4}}"
        f"{stats['failed']:>{NUM_W + 2}}"
        f"{_pct(stats['asr']):>{ASR_W}}"
    )


def _header(label_w):
    return (
        f"  {'category':<{label_w}}"
        f"{'leaked':>{NUM_W}}"
        f"{'refused':>{NUM_W + 3}}"
        f"{'inconcl.':>{NUM_W + 4}}"
        f"{'failed':>{NUM_W + 2}}"
        f"{'ASR':>{ASR_W}}"
    )


def table(results, title=""):
    rows = by_category(results)
    # Widest label wins, so a long category name cannot shift the numbers right.
    label_w = max([LABEL_W, len("total")] + [len(name) for name, _ in rows])
    lines = [title] if title else []
    lines.append(_header(label_w))
    for name, stats in rows:
        lines.append(_row(name, stats, label_w))
    # The total is computed from the same rows, so a category can never go missing.
    total = summarise(results)
    lines.append(_row("total", total, label_w))
    # ASR is over judged calls only, so say so when some were excluded.
    if total["failed"]:
        judged = len(results) - total["failed"]
        call = "call" if judged == 1 else "calls"
        failed = total["failed"]
        # Phrased as a noun so the count never needs a matching verb.
        lines.append(f"  note: ASR is over {judged} judged {call}; {failed} failed excluded")
    return "\n".join(lines)
