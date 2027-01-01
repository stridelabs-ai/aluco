---
name: window-pictures
description: Run Aluco's window off screen, press things in it, and take pictures of it. Use when changing anything in window/, when a window test fails, or when someone asks to see what it looks like.
metadata:
  internal: "true"
---

# See and drive the window

No desktop is needed: the window draws off screen with any Vulkan driver. On Ubuntu, `scripts/setup/linux-packages.sh window`
and `scripts/setup/wgpu.sh` install what it takes. In a cloud sandbox that is usually all there is.

- `make pictures` puts a picture of every page in `build/pictures`. Look at them before you say a
  change is done.
- `make window` runs the tests. One test: `make window ARGS="-k find"`.
- To try something by hand, in Python from `tests/`:

```python
from window import Window
with Window(home, width=960) as w:      # a Home from home.py
    w.click("Updates 6")                 # by the words on it
    w.see("Newer on GitHub")
    w.shot(Path("/tmp/updates.png"))
```

`headless=False` opens it on the desktop, or under `xvfb-run`.

Things to hold on to:

- Nodes come from the accessibility tree, so anything a test can't find, a screen reader can't
  either. Give it words.
- Every page has to fit a window 960 points wide.
- A picture for a person on a phone needs a crop where the detail is: `convert in.png -crop WxH+X+Y out.png`.
