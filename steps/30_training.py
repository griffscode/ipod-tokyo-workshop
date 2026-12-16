"""Saves a copy of your training log to data/training.csv.

The Training app on the iPod writes /Training/log.csv. Open the copy in any spreadsheet.
"""


def run(ctx):
    log = ctx.ipod / "Training" / "log.csv"
    if not log.exists():
        return ctx.say("nothing logged yet")
    data = log.read_bytes()
    out = ctx.data / "training.csv"
    if out.exists() and len(data) < out.stat().st_size:
        return ctx.say("the iPod's log is shorter than the saved copy, so the copy stays as it is. Worth a look.")
    if not ctx.dry:
        out.write_bytes(data)
    ctx.say(f"{max(0, len(data.splitlines()) - 1)} entries")
