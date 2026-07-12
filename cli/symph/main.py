from __future__ import annotations

import typer

from symph.commands.config_cmd import config_app
from symph.commands.doctor_cmd import doctor
from symph.commands.init_cmd import init
from symph.commands.plugin_cmd import app as plugin_app
from symph.commands.start_cmd import start
from symph.commands.storage_cmd import app as storage_app

app = typer.Typer(
    name="symph",
    help="Symph — self-hosted AI-powered media platform",
    add_completion=False,
    no_args_is_help=True,
)

app.command("init")(init)
app.command("doctor")(doctor)
app.command("start")(start)
app.add_typer(config_app, name="config")
app.add_typer(plugin_app, name="plugin")
app.add_typer(storage_app, name="storage")

if __name__ == "__main__":
    app()
