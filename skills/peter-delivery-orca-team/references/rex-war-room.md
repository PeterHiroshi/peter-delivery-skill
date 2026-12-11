# Rex Multi-Host War Room & Token-Austerity Playbook

Standardizes persistent terminal orchestration, token-austerity log capture, and Program Status Protocol signaling across the 5-host Tailscale mesh.

## 1. 5-Host Tailscale Mesh & Access Matrix

| Host | OS | Tailscale IP / DNS | Rex Host Label | Remote Endpoint(s) |
| --- | --- | --- | --- | --- |
| `mac-mini-orca` | macOS | `100.83.103.45` / `rex-mac-mini.tail488cb0.ts.net` | `mac-mini-orca` | `https://rex-mac-mini.tail488cb0.ts.net` (built-in Tailscale) |
| `macbook-pro-m4` | macOS | `100.88.78.88` / `rex-m4.tail488cb0.ts.net` | `macbook-pro-m4` | `https://rex-m4.tail488cb0.ts.net` (built-in Tailscale) |
| `macbook-pro-m1` | macOS | `100.85.249.23` / `rex-m1.tail488cb0.ts.net` | `macbook-pro-m1` | `ssh://mahao@100.85.249.23`, `https://rex-m1.tail488cb0.ts.net` |
| `peterubuntu` | Ubuntu 20.04 | `100.115.146.107` / `peterubuntu.tail488cb0.ts.net` | `peterubuntu` | `http://100.115.146.107:7297`, `ssh://peter@100.115.146.107` |
| `icestone-ubuntu` | Ubuntu 24.04 | `100.69.235.76` / `icestone-ubuntu.tail488cb0.ts.net` | `icestone-ubuntu` | `http://100.69.235.76:7297`, `ssh://icestone@100.69.235.76` |

- Always register remote hosts via `rex hosts add <label> <endpoint...>` and invoke with `rex -S <label> ...`.
- If MagicDNS (`*.tail488cb0.ts.net`) is disabled on a macOS client, Tailscale IP endpoints (`http://100.x.y.z:7297`, `ssh://user@100.x.y.z`) resolve without DNS.

## 2. Teams War Room Naming Convention

Organize concurrent work into predictable Rex targets so any Bot, Leader, or mobile client can inspect state without guessing IDs:

- **Session (`rex new <session>`)**: One session per project + Orca Item or PR slug:
  - `<project>-item-<n>` (e.g., `novmuser-item-958`, `limfx-item-412`, `moodio-pr-88`)
- **Window (`rex window new -s <session> <window>`)**: Host or workflow phase:
  - `local`, `peterubuntu`, `icestone-ubuntu`, `m1`, or `impl`, `qa`
- **Block (`--label <block>`)**: Standard functional pane labels:
  - `dev-server` — long-running app/API dev server
  - `build-test` — compile, lint, unit/integration test runner
  - `qa` — browser/Playwright/E2E verification runner
  - `logs` — tailing service or container logs
  - `agent` — interactive coding agent session (`claude`, `codex`, `opencode`, `agy`)

## 3. Token-Austerity Execution Chain (`run` -> `wait` -> fail-only `capture`)

Never pipe verbose build, install, or test stdout directly into an LLM turn. Execute through Rex blocks:

```sh
# 1. Ensure war-room session exists on target host
rex -S peterubuntu new novmuser-item-958 --json || true

# 2. Launch build/test in a labeled block without stealing focus
rex -S peterubuntu run -s novmuser-item-958 -c "$REPO_DIR" --label build-test --focus=false --keep-open -- pnpm test

# 3. Wait deterministically (exit code mirrors child process; zero log bloat on pass)
if rex -S peterubuntu wait -s novmuser-item-958 build-test --json; then
  echo "PASS: build-test succeeded"
else
  # 4. Pull bounded failure tail ONLY when exit != 0
  rex -S peterubuntu capture -s novmuser-item-958 -b build-test --trim | tail -n 120
fi
```

Rules:
1. Passing runs (`exit == 0`) MUST NOT call `rex capture` to dump full logs into context.
2. Failing runs (`exit != 0`) capture bounded context (`--trim | tail -n 120`, or `--unwrap` for wrapped compiler errors).
3. Use `exec <cmd>` as the final command inside `sh -c '...'` so Rex displays the actual program name instead of `dash`/`sh`.

## 4. Program Status Protocol (OSC 7501)

Long-running scripts, CI/test wrappers, and dev servers inside Rex panes SHOULD emit **OSC 7501** status sequences so Rex tabs, session pickers, and mobile notifications reflect live state:

| Team Semantic | OSC 7501 `state` | Extra Keys | Meaning |
| --- | --- | --- | --- |
| `working` | `working` | `progress=0..100` (optional) | Active build, test, or server startup |
| `waiting on you` | `blocked` | `kind=permission\|question\|auth` | Requires human/owner approval, answer, or login |
| `finished` | `done` | — | Completed cleanly; survives shell prompt until viewed |
| `failed` | `error` | — | Stopped with non-zero failure; survives shell prompt |
| `clear` | `clear` | — | Clears status record for `id` (or root if omitted) |

Minimal POSIX shell helper (`msg` must be single-line UTF-8 encoded as base64 without newlines):

```sh
rex_status() {
  # Usage: rex_status <working|blocked|done|error|idle|clear> <app> <message> [kind]
  b64=$(printf '%s' "$3" | base64 | tr -d '\n')
  if [ "$1" = "blocked" ] && [ -n "$4" ]; then
    printf '\033]7501;state=%s:kind=%s:app=%s:msg=%s\033\\' "$1" "$4" "$2" "$b64"
  else
    printf '\033]7501;state=%s:app=%s:msg=%s\033\\' "$1" "$2" "$b64"
  fi
}
```

Note: Each OSC 7501 report replaces that record completely, so repeat `app=<name>` on every call.

## 5. Agent Skills & Session Restore

- Run `rex skill setup` on every host so `claude` (`~/.claude/skills/rex` + `~/.claude/settings.json` hook), `codex` (`~/.agents/skills/rex` + `~/.codex/hooks.json` hook), and `opencode` (`~/.agents/skills/rex`) auto-detect `$REX_BLOCK` and `$REX_SERVER`.
- Linux personal servers run under `systemd --user` (`rex.socket` + `rex.service` + `loginctl enable-linger`) and persist sessions across SSH/client disconnects.
- macOS hosts run Rex Server persistently (`Rex.app` or LaunchAgent `rex server start --tailscale`); clients reconnect and restore full scrollback and pane layouts automatically (**Session Restore**).
