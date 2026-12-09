from pathlib import Path

import streamlit.components.v1 as components


def register_installer():
    components.declare_component(
        "install", path=Path(__file__).with_name("install_frontend")
    )
