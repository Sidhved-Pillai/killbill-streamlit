"""Render the public maintenance screen before the billing workspace opens."""
from base64 import b64encode
from pathlib import Path

import streamlit as st


def render_maintenance():
    artwork = Path(__file__).with_name("assets") / "killbill-maintenance.png"
    encoded_artwork = b64encode(artwork.read_bytes()).decode("ascii")
    st.html(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;700;800&display=swap');

        [data-testid="stAppViewContainer"], [data-testid="stApp"] {{ background: #fafafb; }}
        [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {{
            display: none;
        }}
        [data-testid="stMainBlockContainer"] {{ padding: 0; max-width: none; }}
        .killbill-maintenance {{
            width: min(100%, 656px);
            margin: -16px auto 0;
            container-type: inline-size;
            text-align: center;
            font-family: Inter, "Helvetica Neue", Arial, sans-serif;
            color: #0d111c;
            padding-bottom: 12%;
        }}
        .killbill-maintenance .suite {{
            padding-top: 4.1cqw;
            color: #303745;
            font-size: 2.77cqw;
            line-height: 1.25;
            font-weight: 700;
            letter-spacing: .55cqw;
        }}
        .killbill-maintenance h1, .killbill-maintenance h2 {{
            padding: 0;
            color: inherit;
            font-family: inherit;
            font-weight: 800;
            line-height: 1.13;
            letter-spacing: -.28cqw;
        }}
        .killbill-maintenance h1 {{ margin: 1.2cqw 0 0; font-size: 9.3cqw; }}
        .killbill-maintenance h1 span {{ color: #dd0010; }}
        .killbill-maintenance img {{
            display: block;
            width: 77.75%;
            height: auto;
            margin: 10.65cqw auto 0;
        }}
        .killbill-maintenance h2 {{ margin: 4.2cqw 0 0; font-size: 8.58cqw; }}
        .killbill-maintenance p {{
            margin: 3.55cqw 0 0;
            color: #515867;
            font-size: 4.42cqw;
            font-weight: 500;
            line-height: 1.3;
            letter-spacing: 0;
        }}
    </style>
    <main class="killbill-maintenance">
        <div class="suite">BILLING OPERATIONS SUITE</div>
        <h1>Project <span>KillBill</span></h1>
        <img src="data:image/png;base64,{encoded_artwork}" width="510" height="302" alt="">
        <h2>Temporarily Disabled</h2>
        <p>Project KillBill is currently unavailable.</p>
    </main>
    """)
