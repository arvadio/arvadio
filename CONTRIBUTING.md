# Contributing

Use a Python virtual environment and install the dev extra from the checkout. Run the checks in the README. Keep offline tests deterministic and put credentials and local databases outside source control. For a new stream mode, test interrupted runs, multiple owners and duplicate submissions. For UI changes, check narrow screens and keyboard access. Document behavior changes in the guides and changelog. Follow semantic versioning. Coordinate licensing with the author before redistribution.

Build the versioned guides with `python scripts/build_docs.py`. Retain build/guides between releases. Its index links each built semantic version. The plain strict build uses site/ independently.

For an optional browser check install Playwright and Chromium in the development environment. With the minimal example running on port 3000, run `python scripts/browser_smoke.py`. It opens isolated headless browser contexts, submits offline prompts and reloads during streaming.
