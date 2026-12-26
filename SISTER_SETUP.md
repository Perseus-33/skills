# Second-Laptop Setup Runbook (`SISTER_SETUP.md`)

> **For the user (one-line prompt to paste into Gemini / Antigravity):**
>
> ```text
> Read SISTER_SETUP.md in https://github.com/Perseus-33/skills and set up my laptop step by step.
> ```

This document is an **agent-executable onboarding runbook** for Gemini / Antigravity (and optionally Codex) on a second laptop (Windows, macOS, or Linux). Execute each step in order, verify every check, and report **PASS/FAIL** at the end.

---

## Step 1 — Detect OS & Resolve Paths

Identify the host OS and shell, then resolve the target config directories:

| Platform / Shell | Antigravity Skills (`26`) | Antigravity Global Rules | Optional Codex Skills (`25`) | Optional Codex Global Rules |
| --- | --- | --- | --- | --- |
| **macOS / Linux / Git Bash** | `$HOME/.gemini/config/skills/` | `$HOME/.gemini/config/GEMINI.md` | `$HOME/.codex/skills/` | `$HOME/.codex/AGENTS.md` |
| **Windows (PowerShell)** | `$HOME\.gemini\config\skills\` | `$HOME\.gemini\config\GEMINI.md` | `$HOME\.codex\skills\` | `$HOME\.codex\AGENTS.md` |

- Note: `prompt-enhancer` is **Antigravity-only**. Never copy `prompt-enhancer` into Codex (`codex/skills/` already excludes it, leaving 26 skills).
- Preserve any existing `$HOME/.codex/skills/.system` directory if Codex is installed.

---

## Step 2 — Clone or Pull Repo & Install Skills

Choose a local clone path (for example `$HOME/src/skills` on Unix/Git Bash or `$HOME\src\skills` on PowerShell).

### Option A: macOS / Linux / Git Bash

```bash
REPO_DIR="$HOME/src/skills"
mkdir -p "$(dirname "$REPO_DIR")"
if [ -d "$REPO_DIR/.git" ]; then
  git -C "$REPO_DIR" pull --ff-only
else
  git clone --depth 1 https://github.com/Perseus-33/skills.git "$REPO_DIR"
fi

# Install Antigravity skills (26) and optional Codex skills (25)
mkdir -p "$HOME/.gemini/config/skills" "$HOME/.codex/skills"
cp -a "$REPO_DIR/antigravity/skills/." "$HOME/.gemini/config/skills/"
cp -a "$REPO_DIR/codex/skills/." "$HOME/.codex/skills/"
```

*(Or run `bash "$REPO_DIR/install.sh"` — note that `install.sh` overwrites `GEMINI.md` and `AGENTS.md`, so if the laptop already has custom rules in those files, prefer the manual copy above and apply Step 3 idempotently.)*

### Option B: Windows (Native PowerShell)

```powershell
$RepoDir = Join-Path $HOME "src\skills"
New-Item -ItemType Directory -Force -Path (Split-Path $RepoDir) | Out-Null

if (Test-Path (Join-Path $RepoDir ".git")) {
    git -C $RepoDir pull --ff-only
} else {
    git clone --depth 1 https://github.com/Perseus-33/skills.git $RepoDir
}

# 1. Install all 27 Antigravity skills
$GeminiSkills = Join-Path $HOME ".gemini\config\skills"
New-Item -ItemType Directory -Force -Path $GeminiSkills | Out-Null
Get-ChildItem (Join-Path $RepoDir "antigravity\skills") -Directory | ForEach-Object {
    $Dest = Join-Path $GeminiSkills $_.Name
    if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
    Copy-Item -Recurse -Force $_.FullName $Dest
}

# 2. Optional: Install all 26 Codex skills (excludes prompt-enhancer; preserves .system)
$CodexSkills = Join-Path $HOME ".codex\skills"
New-Item -ItemType Directory -Force -Path $CodexSkills | Out-Null
Get-ChildItem (Join-Path $RepoDir "codex\skills") -Directory | Where-Object { $_.Name -ne "prompt-enhancer" } | ForEach-Object {
    $Dest = Join-Path $CodexSkills $_.Name
    if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
    Copy-Item -Recurse -Force $_.FullName $Dest
}
```

---

## Step 3 — Idempotent Global Rules Setup

**CRITICAL RULE:** Never blindly overwrite existing user rules in `GEMINI.md` or `AGENTS.md`. Read the file first (create it with `# Global User Rules` if missing), check whether each heading below is already present, and **append only missing sections**.

### Required Rules

1. **Both Antigravity (`~/.gemini/config/GEMINI.md`) and optional Codex (`~/.codex/AGENTS.md`):**

```markdown
## Google Colab GPU Policy
- Whenever running tasks on Google Colab, **always use A100 GPU units** (the strongest available Colab tier).
- Never select or fall back to T4 or weaker GPU tiers without explicit user approval.
```

2. **Antigravity ONLY (`~/.gemini/config/GEMINI.md`):**

```markdown
## Built-In Neon Prompt Enhancer
- On any new substantial task (building features, refactoring, designing systems, creating assets/VFX/animations, or multi-step work), **first ask the user** via `ask_question` if they want their prompt enhanced with **Gemini Neon** using the `prompt-enhancer` skill (`~/.gemini/config/skills/prompt-enhancer/SKILL.md`).
- Skip asking on short follow-ups or confirmations (`yes`, `no`, `update`, `push to github`, simple factual questions) or when the user says `skip enhance`.
- If the user says yes (or explicitly asks to enhance a prompt), follow the `prompt-enhancer` skill to rewrite and define the prompt with `Gemini Neon (High)` before executing.
```

### Idempotent Updater (Bash — macOS / Linux / Git Bash)

```bash
ensure_rule() {
  local file="$1" heading="$2" block="$3"
  mkdir -p "$(dirname "$file")"
  [ -f "$file" ] || printf "# Global User Rules\n" > "$file"
  if ! grep -Fq "$heading" "$file"; then
    printf "\n%s\n" "$block" >> "$file"
  fi
}

COLAB_BLOCK='## Google Colab GPU Policy
- Whenever running tasks on Google Colab, **always use A100 GPU units** (the strongest available Colab tier).
- Never select or fall back to T4 or weaker GPU tiers without explicit user approval.'

NEON_BLOCK='## Built-In Neon Prompt Enhancer
- On any new substantial task (building features, refactoring, designing systems, creating assets/VFX/animations, or multi-step work), **first ask the user** via `ask_question` if they want their prompt enhanced with **Gemini Neon** using the `prompt-enhancer` skill (`~/.gemini/config/skills/prompt-enhancer/SKILL.md`).
- Skip asking on short follow-ups or confirmations (`yes`, `no`, `update`, `push to github`, simple factual questions) or when the user says `skip enhance`.
- If the user says yes (or explicitly asks to enhance a prompt), follow the `prompt-enhancer` skill to rewrite and define the prompt with `Gemini Neon (High)` before executing.'

ensure_rule "$HOME/.gemini/config/GEMINI.md" "## Google Colab GPU Policy" "$COLAB_BLOCK"
ensure_rule "$HOME/.gemini/config/GEMINI.md" "## Built-In Neon Prompt Enhancer" "$NEON_BLOCK"
ensure_rule "$HOME/.codex/AGENTS.md" "## Google Colab GPU Policy" "$COLAB_BLOCK"
```

### Idempotent Updater (Windows PowerShell)

```powershell
function Ensure-RuleBlock {
    param([string]$FilePath, [string]$Heading, [string]$Block)
    $Dir = Split-Path $FilePath
    if (-not (Test-Path $Dir)) { New-Item -ItemType Directory -Force -Path $Dir | Out-Null }
    if (-not (Test-Path $FilePath)) { Set-Content -Path $FilePath -Value "# Global User Rules`r`n" -Encoding UTF8 }
    $Content = Get-Content -Path $FilePath -Raw -Encoding UTF8
    if ($Content -notmatch [regex]::Escape($Heading)) {
        Add-Content -Path $FilePath -Value "`r`n$Block" -Encoding UTF8
    }
}

$ColabBlock = @"
## Google Colab GPU Policy
- Whenever running tasks on Google Colab, **always use A100 GPU units** (the strongest available Colab tier).
- Never select or fall back to T4 or weaker GPU tiers without explicit user approval.
"@

$NeonBlock = @"
## Built-In Neon Prompt Enhancer
- On any new substantial task (building features, refactoring, designing systems, creating assets/VFX/animations, or multi-step work), **first ask the user** via `ask_question` if they want their prompt enhanced with **Gemini Neon** using the `prompt-enhancer` skill (`~/.gemini/config/skills/prompt-enhancer/SKILL.md`).
- Skip asking on short follow-ups or confirmations (`yes`, `no`, `update`, `push to github`, simple factual questions) or when the user says `skip enhance`.
- If the user says yes (or explicitly asks to enhance a prompt), follow the `prompt-enhancer` skill to rewrite and define the prompt with `Gemini Neon (High)` before executing.
"@

$GeminiMd = Join-Path $HOME ".gemini\config\GEMINI.md"
$AgentsMd = Join-Path $HOME ".codex\AGENTS.md"
Ensure-RuleBlock -FilePath $GeminiMd -Heading "## Google Colab GPU Policy" -Block $ColabBlock
Ensure-RuleBlock -FilePath $GeminiMd -Heading "## Built-In Neon Prompt Enhancer" -Block $NeonBlock
Ensure-RuleBlock -FilePath $AgentsMd -Heading "## Google Colab GPU Policy" -Block $ColabBlock
```

---

## Step 4 — Safe Per-Machine Prerequisites & Auth

Check which tools are installed and guide the user through any missing local installs:

1. **`git`** (`git --version`) — required for cloning/updating this repo.
2. **`python3`** (`python3 --version` on Unix/macOS, `py -3 --version` or `python --version` on Windows) — required for local helpers and `colab-cli`.
3. **`colab-cli` (`colab`)** — needed only if running Colab A100 GPU jobs (`colab-gpu-art`, `game-3d-modeling`, `game-texture-flipbook`, `roblox-animation`, `roblox-vfx-headless`).
   - Install if desired: `pip install --user colab-cli`
   - Have the user sign into **her own Google account** interactively on her own laptop (for example `colab auth login` / following `colab` CLI prompts).
4. **Optional: Blender 4.3** (`blender --version`) — needed only for local 3D/animation inspection.

> **Security Rule (Non-Negotiable):**
> **NEVER** copy, export, share, print, or commit credentials, OAuth tokens, browser cookies, SSH keys, keyrings, or `.env` files between machines. Each laptop must authenticate independently under its own user's accounts.

---

## Step 5 — Automated Self-Test Checklist

Run the matching verification script for the laptop's OS, then report **PASS/FAIL** per check and restart Antigravity (and Codex if used) to reload skills.

### Bash Verification (macOS / Linux / Git Bash)

```bash
bash - <<'EOF'
set -u
fail=0
check_dir() {
  local dir="$1" expected="$2" label="$3"
  local count=0 bad_fm=0 over_len=0
  for d in "$dir"/*/; do
    [ -d "$d" ] || continue
    local b="$(basename "$d")"
    [ "$b" = ".system" ] && continue
    count=$((count + 1))
    local md="${d}SKILL.md"
    if [ ! -f "$md" ]; then
      echo "FAIL [$label]: missing SKILL.md in $b"; fail=1; continue
    fi
    if ! grep -qE "^name:[[:space:]]*['\"]?${b}['\"]?[[:space:]]*$" "$md"; then
      echo "FAIL [$label]: frontmatter name mismatch in $b"; fail=1; bad_fm=$((bad_fm + 1))
    fi
    local lines; lines=$(wc -l < "$md")
    if [ "$lines" -gt 180 ]; then
      echo "FAIL [$label]: $b SKILL.md has $lines lines (>180)"; fail=1; over_len=$((over_len + 1))
    fi
  done
  if [ "$count" -eq "$expected" ]; then
    echo "PASS [$label]: count=$count (expected $expected), frontmatter_errors=$bad_fm, over_180=$over_len"
  else
    echo "FAIL [$label]: count=$count (expected $expected)"; fail=1
  fi
}

check_dir "$HOME/.gemini/config/skills" 26 "Antigravity"
if [ -d "$HOME/.codex/skills" ]; then
  check_dir "$HOME/.codex/skills" 25 "Codex"
fi

broken_syms=$(find "$HOME/.gemini/config/skills" "$HOME/.codex/skills" -xtype l 2>/dev/null | wc -l || echo 0)
[ "$broken_syms" -eq 0 ] && echo "PASS [Symlinks]: 0 broken symlinks" || { echo "FAIL [Symlinks]: $broken_syms broken"; fail=1; }

grep -Fq "## Google Colab GPU Policy" "$HOME/.gemini/config/GEMINI.md" && \
grep -Fq "## Built-In Neon Prompt Enhancer" "$HOME/.gemini/config/GEMINI.md" && \
  echo "PASS [GEMINI.md]: Colab A100 + Neon Prompt Enhancer rules present" || \
  { echo "FAIL [GEMINI.md]: missing required rules"; fail=1; }

if [ -f "$HOME/.codex/AGENTS.md" ]; then
  grep -Fq "## Google Colab GPU Policy" "$HOME/.codex/AGENTS.md" && \
    echo "PASS [AGENTS.md]: Colab A100 rule present" || \
    { echo "FAIL [AGENTS.md]: missing Colab A100 rule"; fail=1; }
fi

for cmd in git python3 colab blender; do
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "INFO [Tool]: $cmd -> $(command -v "$cmd")"
  else
    echo "INFO [Tool]: $cmd -> not installed"
  fi
done
exit "$fail"
EOF
```

### Windows PowerShell Verification

```powershell
$Fail = $false

function Test-SkillDir {
    param([string]$Dir, [int]$Expected, [string]$Label)
    if (-not (Test-Path $Dir)) { Write-Host "FAIL [$Label]: missing $Dir"; return $true }
    $Dirs = Get-ChildItem $Dir -Directory | Where-Object { $_.Name -ne ".system" }
    $BadFm = 0; $OverLen = 0
    foreach ($d in $Dirs) {
        $Md = Join-Path $d.FullName "SKILL.md"
        if (-not (Test-Path $Md)) { Write-Host "FAIL [$Label]: missing SKILL.md in $($d.Name)"; $script:Fail = $true; continue }
        $Lines = Get-Content $Md -Encoding UTF8
        if ($Lines.Count -gt 180) { Write-Host "FAIL [$Label]: $($d.Name) has $($Lines.Count) lines (>180)"; $OverLen++; $script:Fail = $true }
        $HasName = $Lines | Where-Object { $_ -match "^name:\s*['""]?$([regex]::Escape($d.Name))['""]?\s*$" }
        if (-not $HasName) { Write-Host "FAIL [$Label]: frontmatter name mismatch in $($d.Name)"; $BadFm++; $script:Fail = $true }
    }
    if ($Dirs.Count -eq $Expected -and $BadFm -eq 0 -and $OverLen -eq 0) {
        Write-Host "PASS [$Label]: count=$($Dirs.Count) (expected $Expected), valid frontmatter, <=180 lines"
    } else {
        Write-Host "FAIL [$Label]: count=$($Dirs.Count) (expected $Expected), badFm=$BadFm, over180=$OverLen"
        $script:Fail = $true
    }
}

Test-SkillDir (Join-Path $HOME ".gemini\config\skills") 26 "Antigravity"
if (Test-Path (Join-Path $HOME ".codex\skills")) {
    Test-SkillDir (Join-Path $HOME ".codex\skills") 25 "Codex"
}

$GeminiMd = Get-Content (Join-Path $HOME ".gemini\config\GEMINI.md") -Raw -ErrorAction SilentlyContinue
if ($GeminiMd -match "## Google Colab GPU Policy" -and $GeminiMd -match "## Built-In Neon Prompt Enhancer") {
    Write-Host "PASS [GEMINI.md]: Colab A100 + Neon Prompt Enhancer rules present"
} else {
    Write-Host "FAIL [GEMINI.md]: missing required rules"; $Fail = $true
}

$AgentsPath = Join-Path $HOME ".codex\AGENTS.md"
if (Test-Path $AgentsPath) {
    $AgentsMd = Get-Content $AgentsPath -Raw
    if ($AgentsMd -match "## Google Colab GPU Policy") {
        Write-Host "PASS [AGENTS.md]: Colab A100 rule present"
    } else {
        Write-Host "FAIL [AGENTS.md]: missing Colab A100 rule"; $Fail = $true
    }
}

foreach ($Tool in @("git", "python", "py", "colab", "blender")) {
    $Cmd = Get-Command $Tool -ErrorAction SilentlyContinue
    if ($Cmd) { Write-Host "INFO [Tool]: $Tool -> $($Cmd.Source)" }
    else { Write-Host "INFO [Tool]: $Tool -> not installed" }
}

if ($Fail) { exit 1 }
```
