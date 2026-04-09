# Prompt Kimi Code CLI from Python

This repo contains a minimal Python example that shells out to `kimi` and
parses its non-interactive JSON output.

## Run it

```bash
uv run python /home/burny/projects/run-kimi-code-from-python/prompt_kimi.py "Say hello in one short sentence."
```

You can also pipe the prompt via stdin:

```bash
echo "Summarize the current directory in one line." | uv run python /home/burny/projects/run-kimi-code-from-python/prompt_kimi.py
```

To target another project directory:

```bash
uv run python /home/burny/projects/run-kimi-code-from-python/prompt_kimi.py \
  --work-dir /path/to/project \
  "List the most important files in this repo."
```

## Notes

- The script uses `kimi --print --output-format stream-json` because Kimi's
  docs describe that mode as the programmatic integration path.
- Kimi still appends a human-readable resume hint after the output, so the
  script ignores any non-JSON footer lines while parsing.
- If `kimi` is not logged in yet, run `kimi login` first.
