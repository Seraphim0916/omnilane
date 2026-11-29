# Omnilane for Antigravity

From the **Omnilane source checkout**, build a separate Antigravity plugin directory:

```sh
build_dir="$(mktemp -d)"
python3 scripts/build-antigravity-plugin.py "$build_dir/omnilane"
agy plugin validate "$build_dir/omnilane" --strict --json
```

Use `agy plugin install "$build_dir/omnilane"` only after validation.
The build requires Git and Python 3.9+. It copies tracked source bytes from the
checkout, not local settings, credentials or its Git database. Build from a
clean checkout for a reproducible artifact. The output directory must be new.

Validate the generated directory, not the multi-tool repository root.
Antigravity does not load Claude Code's `commands/` or `hooks/hooks.json`;
those remain unchanged in the source checkout for Claude Code. The generated
plugin does not register new lifecycle hooks, inject project-wide rules or
change model routing. It includes the `omnilane` skill, its references, the CLI
and the routing assets. The CLI's normal prerequisites and caller/transport
checks still apply. Claude's completion-inbox integration and the repository
release audit are not part of the Antigravity plugin.

See [Google's Antigravity plugin documentation](https://antigravity.google/docs/build-plugins/#warnings-in-multi-tool-repositories)
for the difference between validation of a shared source checkout and a native
plugin directory.
