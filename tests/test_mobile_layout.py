from pathlib import Path
from killbill_navigation import MOBILE_LOGIN_CSS, NAV_CSS


def test_mobile_workspace_frame_is_constrained_without_disabling_scrolling():
    wrapper = (Path(__file__).resolve().parents[1] / "install_frontend" / "index.html").read_text()
    assert 'content="width=device-width, initial-scale=1"' in wrapper
    assert "@media (max-width: 850px)" in wrapper
    assert "width: 1px; min-width: 100%; max-width: 100%;" in wrapper
    assert "scrolling=\"no\"" not in wrapper
    assert 'src="../../?embed=true"' in wrapper


def test_mobile_styles_preserve_workspace_and_login_boundaries():
    assert "@media(max-width:850px)" in NAV_CSS
    mobile = NAV_CSS.split("/* Apple mobile WebKit", 1)[1]
    assert "min-width:0!important" in mobile
    assert "overflow-x:hidden!important" in mobile
    assert "grid-template-columns:minmax(0,1fr) auto" in mobile
    assert ".st-key-kb_logout_area" in mobile
    assert ".st-key-kb_start_scan" in mobile
    assert ".st-key-kb_upload_previews" in mobile
    assert "[role=\"tab\"]" in mobile
    assert ".react-aria-SelectionIndicator" in NAV_CSS
    assert ":has(.login-heading)" in MOBILE_LOGIN_CSS
