# Devvy

An interactive development companion that provides language-specific commands and environment management from your terminal.

> The name "Devvy" combines "Development" and "savvy", reflecting its role as a knowledgeable assistant that helps developers navigate and manage their projects efficiently across different languages and frameworks.

> **日本語の概要**: プロジェクトの種類（Python / Rust / Astro / Nix）を設定ファイルから自動判定し、
> 依存関係の追加やビルド、開発サーバーの起動といったよく使うコマンドを対話メニューから実行できる
> ターミナル用の補助ツールです。
> 画面の文章は、システムの言語に合わせて日本語か英語になります（`--lang ja` / `--lang en` で指定できます）。

# Installation

First, clone this repository and get into the directory.

```shell
git clone https://github.com/UTshion/devvy.git
cd devvy
```

## Using rye (Recommended)

```shell
rye sync
```

## Using pip

```shell
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Unix/macOS

# or
.venv\Scripts\activate  # On Windows

# Install Devvy and its dependencies
pip install -e .
```

# Usage

In devvy directory, just run Devvy as python module with specifying the target project's root directory.

```shell
python -m devvy path/to/project_root
```

Devvy automatically detects the project type based on configuration files and provides relevant commands through an interactive interface.

Devvy only runs the tools of each ecosystem, so they need to be installed separately:
`rye` (Python), `cargo` (Rust), `bun` (Astro), and `nix` with flakes enabled (Nix).
The Nix "shell" command opens the new shell in `alacritty`.

## Language

The menu, questions and errors are in Japanese or English. The first of these that names a language decides,
and anything other than Japanese gets English:

1. `--lang ja` or `--lang en` (`auto` moves on to the next)
2. the environment variable `DEVVY_LANG`
3. `LC_ALL`, `LC_MESSAGES`, `LANG` (`LANGUAGE` takes precedence over them)
4. the display language of Windows, the preferred languages of macOS, or `/etc/locale.conf`

```shell
python -m devvy path/to/project_root --lang ja
```

Answers are the same in both: a number from the menu, or `y` / `N`.
The tools devvy runs (`rye`, `cargo`, ...) print whatever they print.

## Progress display

Commands that take a while and never ask for input (`rye add` / `remove` / `sync`,
`cargo add` / `remove` / `check` / `build`, `astro build`) run below a progress line,
and their output scrolls above it. For `cargo check` and `cargo build` the bar shows
Cargo's own count:

```
▐  ▌  cargo build  ██████████▍···············  40%  18/45  0:07  syn, serde_derive
```

`cargo run`, `astro dev`, `astro add` and the Nix commands keep the terminal to
themselves. In CI or without a terminal, every command runs exactly as before.
`NO_COLOR` removes the colours.

# Supported languages and frameworks

##  **Astro** (detected by `astro.config.mjs`)
  - Integration management
  - Development server
  - Build and check commands

## **Nix** (detected by `*.nix` files such as `flake.nix`)
  - Shell environment management
  - Flake operations
  - System rebuild support

## **Python** (detected by `pyproject.toml`)
  - Package management via Rye
  - Environment synchronization
  - Project initialization

## **Rust** (detected by `Cargo.toml`)
  - Dependency management
  - Build operations
  - Development workflow commands

# License

[MIT](LICENSE)
