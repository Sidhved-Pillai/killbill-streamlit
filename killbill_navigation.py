"""Compact OneShot-inspired KillBill workspace header."""
import base64
from functools import lru_cache
from html import escape
from pathlib import Path
import streamlit as st

@lru_cache(maxsize=1)
def logo_data():
    path = Path(__file__).with_name("install_frontend") / "icon-192.png"
    return base64.b64encode(path.read_bytes()).decode("ascii")


MOBILE_LOGIN_CSS = """
<style>
@media(max-width:850px){
html,body{width:100%!important;min-width:0!important;max-width:100%!important;overflow-x:hidden!important;-webkit-text-size-adjust:100%;text-size-adjust:100%}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{min-width:0!important;max-width:100%!important;width:100%!important;overflow-x:hidden!important}
[data-testid="stMainBlockContainer"]:has(.login-heading),.block-container:has(.login-heading){
    width:100%!important;max-width:520px!important;min-width:0!important;box-sizing:border-box!important;
    padding:clamp(32px,12vh,100px) 16px 24px!important;
}
[data-testid="stForm"]{min-width:0!important;max-width:100%!important;box-sizing:border-box!important}
[data-testid="stTextInput"],[data-testid="stTextInput"] input{min-width:0!important;max-width:100%!important}
[data-testid="stTextInput"] input{font-size:16px!important}
}
</style>
"""

NAV_CSS = """
<style>
:root{--kb-nav-red:#D32F2F;--kb-nav-ink:#191d2b;--kb-nav-line:#f0dce0}
[data-testid="stMainBlockContainer"],.block-container{
    padding-top:100px!important;
}
/* Blown-glass controls: cream tint for secondary actions, red layered glass
   for the primary action. Native widgets retain keyboard and focus behavior. */
div[data-testid="stButton"] > button,
div[data-testid="stDownloadButton"] > button,
[data-testid="stFileUploader"] button{
    border-radius:999px!important;
    background:linear-gradient(170deg,rgba(255,255,255,.98),rgba(255,249,250,.88))!important;
    color:#9f2534!important;border:1px solid rgba(231,207,213,.95)!important;
    box-shadow:inset 0 1px 1px rgba(255,255,255,.97),inset 0 -1px 1px rgba(140,67,77,.07),0 5px 13px rgba(116,20,35,.09)!important;
    backdrop-filter:blur(20px) saturate(130%);
    font-weight:650!important;
    transition:background .2s ease,box-shadow .2s ease,transform .2s ease!important;
}
div[data-testid="stButton"] > button[kind="primary"],
div[data-testid="stDownloadButton"] > button[kind="primary"],
button[data-testid="stBaseButton-primary"],
[data-testid="stFileUploader"] button{
    color:#fff!important;border:1px solid rgba(194,28,43,.9)!important;
    background:linear-gradient(164deg,#ee696e 0%,#df3d46 38%,#c61e32 100%)!important;
    box-shadow:inset 0 1px 2px #ffffff70,inset 0 -2px 4px #8f101c30,0 6px 16px #a81b3133!important;
}
div[data-testid="stButton"] > button:not(:disabled):hover,
div[data-testid="stDownloadButton"] > button:not(:disabled):hover{
    background:linear-gradient(170deg,#fff,#f9e6e9)!important;color:#9f2534!important;
    border-color:#e4bdc5!important;
    transform:translateY(-1px);box-shadow:inset 0 1px 2px #ffffffbf,0 8px 22px #a81b312d!important;
}
div[data-testid="stButton"] > button[kind="primary"]:not(:disabled):hover,
div[data-testid="stDownloadButton"] > button[kind="primary"]:not(:disabled):hover,
button[data-testid="stBaseButton-primary"]:not(:disabled):hover,
[data-testid="stFileUploader"] button:not(:disabled):hover{
    color:#fff!important;border-color:#bd1e32!important;
    background:linear-gradient(164deg,#e75c64,#d03142 45%,#b91a2e)!important;
}
div[data-testid="stButton"] > button:disabled,div[data-testid="stDownloadButton"] > button:disabled{
    background:linear-gradient(180deg,#f6f2f3,#efecec)!important;color:#99939b!important;
    border-color:#e8e1e3!important;box-shadow:none!important;transform:none!important;cursor:not-allowed!important;
}
div[data-testid="stButton"] > button:focus-visible,
div[data-testid="stDownloadButton"] > button:focus-visible{
    outline:2px solid #d32f2f!important;outline-offset:3px;
}
@media(prefers-reduced-motion:reduce){
    div[data-testid="stButton"] > button,div[data-testid="stDownloadButton"] > button{
        transition:none!important;transform:none!important
    }
}
.kb-topbar{
    position:fixed;inset:0 0 auto;height:76px;z-index:990;
    background:rgba(255,251,251,.96);border-bottom:1px solid var(--kb-nav-line);
    box-shadow:0 3px 12px rgba(116,20,35,.07);
    border-radius:0 0 22px 22px;backdrop-filter:blur(16px);
}
.kb-brand{
    position:absolute;left:3.7%;top:12px;height:50px;display:flex;align-items:center;
    gap:10px;color:var(--kb-nav-ink);white-space:nowrap;
}
.kb-brand img{width:46px;height:46px;object-fit:contain;border-radius:12px;
    box-shadow:0 3px 8px rgba(135,28,43,.13)}
.kb-brand strong{font:800 23px/1.1 -apple-system,BlinkMacSystemFont,'Inter',sans-serif;
    letter-spacing:-.9px;color:var(--kb-nav-red)}
.kb-brand small{display:block;font-size:10px;font-weight:600;color:#65707e;margin-top:3px}
.kb-member{
    position:absolute;top:17px;right:calc(3.7% + 124px);height:40px;
    display:flex;align-items:center;gap:8px;white-space:nowrap;color:var(--kb-nav-ink);
}
.kb-member-avatar{display:grid;place-items:center;width:34px;height:34px;flex:0 0 34px;
    border-radius:50%;background:linear-gradient(135deg,#fee9ea,#f8d3d6);
    color:#b91c28;font-weight:800;font-size:17px}
.kb-member-name{font-weight:700;font-size:14px}
.kb-member:after{content:"";width:1px;height:25px;margin-left:7px;background:#e7d5db}
.st-key-kb_logout_area{position:fixed!important;z-index:1000;top:17px;right:3.7%;width:108px!important}
.st-key-kb_logout_area button,
.st-key-refresh_history button,
.st-key-kb_history_pagination button{
    height:40px!important;min-height:40px!important;font-size:13px!important;
    padding:6px 12px!important;background:#fff!important;color:#222735!important;
    border:1px solid #efdce0!important;border-radius:999px!important;
    background:linear-gradient(165deg,#fff,rgba(255,244,246,.85))!important;
    box-shadow:inset 0 1px 1px #fff,0 3px 8px rgba(116,20,35,.08)!important;font-weight:700!important;
}
.st-key-kb_logout_area button:hover,.st-key-refresh_history button:hover,
.st-key-kb_history_pagination button:not(:disabled):hover{
    background:#fff1f2!important;color:#b91c28!important;border-color:#e9b9bf!important;
    transform:translateY(-1px);
}
.st-key-kb_history_pagination button:disabled{
    background:#f6f6f7!important;color:#a3a6ad!important;border-color:#e9e9ec!important;
    box-shadow:none!important;transform:none!important;cursor:not-allowed!important;
}
[data-testid="stTabs"] [role="tablist"]{
    position:fixed!important;top:15px!important;left:clamp(225px,22vw,340px)!important;
    right:calc(3.7% + 255px)!important;width:auto!important;min-width:0!important;
    max-width:none!important;height:46px!important;z-index:999;display:flex!important;
    align-items:center!important;justify-content:flex-start!important;gap:8px!important;
    padding:0!important;margin:0!important;border:0!important;
    background:transparent!important;box-shadow:none!important;border-radius:0!important;
    overflow:visible!important;
}
[data-testid="stTabs"] [role="tablist"]::before,
[data-testid="stTabs"] [role="tablist"]::after,
[data-testid="stTabs"] .react-aria-SelectionIndicator,
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"],
[data-testid="stTabs"] [data-testid="stTab"]::after{display:none!important}
[data-testid="stTabs"] [role="tab"]{
    position:relative;flex:0 0 auto!important;display:flex!important;align-items:center!important;gap:8px!important;
    color:#242936!important;font-weight:650!important;font-size:13px!important;height:42px!important;
    padding:8px 15px!important;border:1px solid transparent!important;border-radius:999px!important;
    background:transparent!important;white-space:nowrap!important;box-shadow:none!important;
}
[data-testid="stTabs"] [role="tab"]::before{
    content:"";display:block;width:18px;height:18px;flex:0 0 18px;background:currentColor;
    -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='black' d='M12 3 2 11h3v10h5v-6h4v6h5V11h3z'/%3E%3C/svg%3E") center/contain no-repeat;
    mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='black' d='M12 3 2 11h3v10h5v-6h4v6h5V11h3z'/%3E%3C/svg%3E") center/contain no-repeat;
}
[data-testid="stTabs"] [role="tab"]:nth-child(2)::before{
    -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='black' d='M6 2h9l5 5v15H6zm8 1v6h5M9 12v2h8v-2zm0 4v2h8v-2z' fill-rule='evenodd'/%3E%3C/svg%3E") center/contain no-repeat;
    mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='black' d='M6 2h9l5 5v15H6zm8 1v6h5M9 12v2h8v-2zm0 4v2h8v-2z' fill-rule='evenodd'/%3E%3C/svg%3E") center/contain no-repeat;
}
[data-testid="stTabs"] [role="tab"]:hover{
    background:#fae6e8!important;color:#b91c28!important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{
    background:linear-gradient(155deg,#ef696d 0%,#df404b 45%,#c72432 100%)!important;color:#fff!important;
    border:1px solid #cf2639!important;box-shadow:inset 0 1px 2px #ffffff70,inset 0 -1px 3px #a3212e42,0 4px 9px rgba(179,20,43,.25)!important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p{color:#fff!important}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]::after{display:none!important}
.st-key-kb_history_pagination{max-width:330px!important;margin:1.1rem auto 0!important}
.st-key-kb_history_pagination [data-testid="stHorizontalBlock"]{
    display:flex!important;flex-wrap:nowrap!important;align-items:center!important;gap:.4rem!important
}
.st-key-kb_history_pagination [data-testid="stColumn"]{min-width:0!important;flex:1 1 0!important}
.st-key-kb_history_pagination p{text-align:center;font-size:13px;color:#666b76}
.st-key-refresh_history{max-width:118px;margin-left:auto}
/* Apple mobile WebKit and narrow browsers: constrain every layout root.
   Wide tables keep their own horizontal scroll, never widen the page. */
@media(max-width:850px){
    html,body{width:100%!important;min-width:0!important;max-width:100%!important;
        overflow-x:hidden!important;-webkit-text-size-adjust:100%;text-size-adjust:100%}
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{
        width:100%!important;min-width:0!important;max-width:100%!important;overflow-x:hidden!important
    }
    [data-testid="stMainBlockContainer"],.block-container{
        width:100%!important;max-width:100%!important;min-width:0!important;
        box-sizing:border-box!important;padding:calc(116px + env(safe-area-inset-top, 0px)) 14px 22px!important;
    }
    [data-testid="stVerticalBlock"],[data-testid="stHorizontalBlock"],
    [data-testid="stElementContainer"],[data-testid="stColumn"],[data-testid="stTabs"],
    [data-testid="stTabPanel"],[role="tabpanel"]{
        min-width:0!important;max-width:100%!important;box-sizing:border-box!important
    }
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:.65rem!important}
    [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important}
    [data-testid="stColumn"]{min-width:0!important}
    [data-testid="stMarkdownContainer"],[data-testid="stCaptionContainer"]{
        max-width:100%!important;min-width:0!important;overflow-wrap:anywhere
    }
    [data-testid="stMarkdownContainer"] p{overflow-wrap:anywhere;max-width:100%}
    [data-testid="stDataFrame"],[data-testid="stDataEditor"]{
        min-width:0!important;width:100%!important;max-width:100%!important;overflow-x:auto!important
    }
    [data-testid="stImage"],[data-testid="stImage"] img{
        min-width:0!important;max-width:100%!important;height:auto!important
    }

    .kb-topbar{
        height:calc(104px + env(safe-area-inset-top, 0px));width:100%;max-width:100%;box-sizing:border-box;
        border-radius:0 0 17px 17px;
    }
    .kb-brand{left:12px;top:calc(9px + env(safe-area-inset-top, 0px));gap:7px;height:39px}
    .kb-brand img{width:33px;height:33px;border-radius:9px}
    .kb-brand strong{font-size:19px;letter-spacing:-.6px}
    .kb-brand small{display:none}
    .kb-member{
        top:calc(10px + env(safe-area-inset-top, 0px));right:104px;height:38px;gap:5px;
    }
    .kb-member-avatar{width:25px;height:25px;flex-basis:25px;font-size:12px}
    .kb-member-name{font-size:12px}.kb-member:after{margin-left:2px;height:22px}
    .st-key-kb_logout_area{
        top:calc(9px + env(safe-area-inset-top, 0px))!important;right:12px!important;width:82px!important;
    }
    .st-key-kb_logout_area button{
        height:38px!important;min-height:38px!important;font-size:12px!important;
        padding:4px 7px!important;gap:4px!important
    }
    .st-key-kb_logout_area button p{font-size:12px!important}
    [data-testid="stTabs"] [role="tablist"]{
        top:calc(56px + env(safe-area-inset-top, 0px))!important;left:12px!important;right:12px!important;
        height:39px!important;gap:8px!important;overflow:visible!important;justify-content:stretch!important
    }
    [data-testid="stTabs"] [role="tab"]{
        flex:1 1 0!important;min-width:0!important;justify-content:center!important;
        height:39px!important;padding:6px 9px!important;font-size:13px!important;gap:6px!important
    }
    [data-testid="stTabs"] [role="tab"] p{font-size:13px!important;white-space:nowrap}
    [data-testid="stTabs"] [role="tab"]::before{width:15px!important;height:15px!important;flex-basis:15px!important}
    [role="tabpanel"]{padding-top:0!important}

    .landing-hero{width:100%;max-width:100%;margin:0 auto .3rem!important;padding:0;box-sizing:border-box}
    .invoice-illustration{width:min(100%,215px)!important;height:112px!important;margin:0 auto .45rem!important}
    .invoice-sheet{width:74px!important;height:94px!important;padding-top:12px!important;border-radius:12px!important;font-size:1rem!important}
    .invoice-sheet.left,.invoice-sheet.right{height:82px!important}
    .invoice-sheet::after{height:33px!important;margin-top:10px!important}
    .landing-hero h2{font-size:clamp(1.4rem,6vw,1.8rem)!important;line-height:1.18!important;letter-spacing:-.025em!important;overflow-wrap:break-word}
    .landing-hero p{font-size:.9rem!important;line-height:1.42!important;margin:.4rem 0 0!important;padding:0!important}
    .upload-heading,.upload-support{display:none!important}

    [data-testid="stFileUploader"],[data-testid="stFileUploader"] section,[data-testid="stFileUploaderDropzone"]{
        width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important
    }
    [data-testid="stFileUploader"] section,[data-testid="stFileUploaderDropzone"]{
        padding:.65rem!important;border-radius:16px!important;display:flex!important;flex-direction:column!important;
        align-items:stretch!important;justify-content:center!important;gap:.55rem!important;overflow:hidden!important
    }
    [data-testid="stFileUploaderDropzone"] > *{max-width:100%!important;min-width:0!important}
    [data-testid="stFileUploaderDropzoneInstructions"]{
        order:2!important;min-width:0!important;max-width:100%!important;white-space:normal!important;
        word-break:normal;overflow-wrap:anywhere;text-align:center!important;font-size:12px!important
    }
    [data-testid="stFileUploaderDropzoneInstructions"] *{white-space:normal!important;max-width:100%!important;font-size:12px!important}
    [data-testid="stFileUploader"] section button{width:100%!important;max-width:100%!important;min-height:44px!important}

    .st-key-kb_start_scan{width:100%!important;max-width:100%!important;margin:0 auto!important}
    .st-key-kb_start_scan [data-testid="stHorizontalBlock"]{display:block!important}
    .st-key-kb_start_scan [data-testid="stColumn"]:first-child,
    .st-key-kb_start_scan [data-testid="stColumn"]:last-child{display:none!important}
    .st-key-kb_start_scan [data-testid="stColumn"]:nth-child(2){width:100%!important;max-width:100%!important}
    .st-key-kb_start_scan button{font-size:14px!important;min-height:46px!important}
    .st-key-kb_upload_previews [data-testid="stHorizontalBlock"]{
        display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:9px!important
    }
    .st-key-kb_upload_previews [data-testid="stColumn"]{width:auto!important;min-width:0!important;max-width:100%!important}
    .st-key-kb_upload_previews img{object-fit:contain;max-height:132px!important}
    .st-key-kb_upload_previews [data-testid="stCaptionContainer"]{font-size:11px!important}
    .processing-stats{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px!important}
    .processing-stat{min-width:0!important;padding:.65rem!important;overflow-wrap:anywhere}
    .progress-summary{gap:.45rem!important;max-width:100%}
    .progress-summary .eta-pill{white-space:normal!important;overflow-wrap:anywhere}

    .st-key-kb_history_heading [data-testid="stHorizontalBlock"]{
        display:grid!important;grid-template-columns:minmax(0,1fr) auto!important;align-items:center!important;gap:8px!important;
    }
    .st-key-kb_history_heading [data-testid="stColumn"]{width:auto!important;min-width:0!important}
    .st-key-kb_history_heading h3{font-size:clamp(1.2rem,5vw,1.5rem)!important;line-height:1.2!important}
    .st-key-kb_history_heading [data-testid="stCaptionContainer"]{font-size:12px!important}
    .st-key-refresh_history{max-width:92px!important;margin-left:auto}
    .st-key-refresh_history button{min-height:38px!important;font-size:12px!important;padding:4px 9px!important}
    [class*="st-key-kb_session_"] [data-testid="stHorizontalBlock"]{
        display:grid!important;grid-template-columns:minmax(0,1fr) auto!important;gap:8px!important;align-items:center!important;
    }
    [class*="st-key-kb_session_"] [data-testid="stColumn"]{width:auto!important;min-width:0!important}
    [class*="st-key-kb_session_"] button{min-height:38px!important;padding:6px 12px!important;font-size:12px!important}
    .st-key-kb_history_pagination{width:100%!important;max-width:330px!important}
    .st-key-kb_history_pagination button{padding:5px 7px!important;font-size:12px!important}
}
@media(max-width:350px){
    .kb-brand strong{font-size:17px}.kb-brand img{width:30px;height:30px}
    .kb-member-avatar{display:none}.kb-member-name{font-size:12px}
    [data-testid="stTabs"] [role="tab"]{padding:6px!important}
}
</style>
"""

def render_workspace_navigation(member, end_session):
    name = escape(member or "Member")
    initial = escape((member or "M")[0].upper())
    st.markdown(NAV_CSS, unsafe_allow_html=True)
    st.markdown(f"""
    <div class="kb-topbar">
        <div class="kb-brand"><img src="data:image/png;base64,{logo_data()}" alt="KillBill logo">
        <div><strong>KillBill</strong><small>Invoice scanning &amp; processing</small></div></div>
        <div class="kb-member" aria-label="Signed in as {name}"><span class="kb-member-avatar"
        aria-hidden="true">{initial}</span><span class="kb-member-name">{name}</span></div>
    </div>""", unsafe_allow_html=True)
    with st.container(key="kb_logout_area"):
        if st.button("Logout", icon=":material/logout:", key="killbill_logout", use_container_width=True):
            end_session()
            st.rerun()
