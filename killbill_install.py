from functools import lru_cache
import logging
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

import streamlit
import streamlit.components.v1 as components


@lru_cache(maxsize=1)
def prepare_install_metadata():
    """Serve branding before Safari opens the native installation dialog."""
    index = Path(streamlit.__file__).parent / "static" / "index.html"
    assets = "./component/killbill_install.install/"
    metadata = f'''
<!-- killbill-install -->
<meta name="application-name" content="KillBill">
<meta name="apple-mobile-web-app-title" content="KillBill">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="apple-touch-icon" sizes="180x180" href="{assets}apple-touch-icon.png">
<link rel="manifest" crossorigin="use-credentials" href="{assets}manifest.json?v=2">
'''
    try:
        original = index.read_text()
        if "<!-- killbill-install -->" in original:
            return
        branded = re.sub(r"<title>.*?</title>", "<title>KillBill</title>", original)
        branded = re.sub(r'href="[^"]*favicon\.png"', f'href="{assets}icon-192.png"', branded)
        branded = branded.replace("</head>", metadata + "</head>", 1)
        with NamedTemporaryFile(dir=index.parent, delete=False) as file:
            temporary = Path(file.name)
            try:
                file.write(branded.encode())
                file.flush()
                temporary.replace(index)
            finally:
                temporary.unlink(missing_ok=True)
    except OSError:
        logging.getLogger(__name__).warning("Initial KillBill branding could not be written")


def register_installer():
    frontend = Path(__file__).with_name("install_frontend")
    components.declare_component(
        "install", path=frontend
    )
    if streamlit.runtime.exists():
        prepare_install_metadata()
    components.html((frontend / "branding.html").read_text(), height=0)
