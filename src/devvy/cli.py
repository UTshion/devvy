import sys
from pathlib import Path

import click

from . import lang
from .environment_manager import EnvironmentManager
from .lang import L
from .project_detector import ProjectDetector


def build_command() -> click.Command:
    """The command, with its help in the language chosen so far"""

    @click.command(
        help=L(
            "Devvy(Development + savvy) CLI",
            "Devvy（Development + savvy）: よく使うコマンドを対話メニューから実行する",
        )
    )
    @click.argument("project_path", type=click.Path(exists=True), default=".")
    @click.option(
        "--lang",
        type=click.Choice(lang.CHOICES),
        default="auto",
        expose_value=False,  # lang.choose() has read it already
        help=L("Language of the messages (default: auto).", "表示する言語（既定: auto）"),
    )
    def devvy(project_path: str):
        root = Path(project_path).resolve()
        env_type = ProjectDetector(root).detect()

        if env_type:
            EnvironmentManager(root, env_type).start_interactive()
        else:
            click.echo(
                L(
                    "No supported project type detected.",
                    "対応している種類のプロジェクトが見つかりません。",
                )
            )

    return devvy


def main():
    lang.choose(sys.argv[1:], "DEVVY_LANG")
    lang.translate_click()
    build_command()()
