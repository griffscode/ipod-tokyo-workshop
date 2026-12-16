# Add your own step

A step is one file in `steps/`. The number says when it runs, the rest is its name.

Here's one that puts a note on the iPod. Save it as `steps/80_note.py`:

```python
"""Puts a note on the iPod."""


def run(ctx):
    text = ctx.get("text", "Hello")
    ctx.write("Notes/today.txt", text + "\n")
    ctx.say("note written")
```

Switch it on in `config.ini`:

```ini
[note]
on = yes
text = Buy milk
```

Try it with `python sync.py preview`, then `run`.

## What you get

| | |
|---|---|
| `ctx.ipod`, `ctx.library` | Where the iPod and your music are |
| `ctx.data` | A folder on your computer for things to remember |
| `ctx.get("text", "Hello")` | A setting from your section in `config.ini`, and what to use if it isn't there |
| `ctx.write(path, text)` | Writes a file on the iPod. Does nothing in a preview |
| `ctx.put(file, path)` | Copies a file to the iPod. Does nothing in a preview |
| `ctx.dry` | True in a preview |
| `ctx.say(text)` | A line in the log. Keep private things out of it |

If your step breaks, the others still run, and the details are in `data/errors.log`.

Some ideas: the weather for the week, a podcast folder, lyrics, a chart of your runs, your own rules for tidying tags.

Or tell your AI what you want. `AGENTS.md` explains all of this to it.
