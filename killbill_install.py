from pathlib import Path

import streamlit.components.v1 as components


def register_installer():
    frontend = Path(__file__).with_name("install_frontend")
    components.declare_component(
        "install", path=frontend
    )
    components.html((frontend / "branding.html").read_text(), height=0)
