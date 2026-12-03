import sys
import time
from pathlib import Path

# Ensure project root is importable when running `streamlit run ui/app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from ui.api_client import APIClient
from ui.views import (
    alert_details,
    analyze,
    dashboard,
    live_monitor,
    performance,
    settings,
    threat_intel,
)

_ROUTE_LOADER = """
<style>
body:has(.route-transition) main[data-testid="stMain"]
> div[data-testid="stMainBlockContainer"]
> div[data-testid="stVerticalBlock"]
> *:not(:has(.route-transition)) {
    filter: blur(5px);
    opacity: 0.68;
transition: filter 300ms cubic-bezier(0.22, 1, 0.36, 1),
            opacity 300ms cubic-bezier(0.22, 1, 0.36, 1);
}
body:has(.route-transition--leaving) main[data-testid="stMain"]
> div[data-testid="stMainBlockContainer"]
> div[data-testid="stVerticalBlock"]
> *:not(:has(.route-transition)) {
    filter: blur(0);
    opacity: 1;
}
.route-transition {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
}
body:has(.route-transition) [data-testid="stToolbar"] {
    filter: blur(5px);
    opacity: 0.68;
    transition: filter 300ms cubic-bezier(0.22, 1, 0.36, 1),
                opacity 300ms cubic-bezier(0.22, 1, 0.36, 1);
}
body:has(.route-transition--leaving) [data-testid="stToolbar"] {
    filter: blur(0);
    opacity: 1;
}
@keyframes dataframe-reveal {
    from { opacity: 0; }
    to { opacity: 1; }
}
body:has(.route-transition) [data-testid="stDataFrame"] {
    animation: dataframe-reveal 360ms cubic-bezier(0.2, 0.75, 0.25, 1) both;
}
@media (prefers-reduced-motion: reduce) {
    body:has(.route-transition) main[data-testid="stMain"]
    > div[data-testid="stMainBlockContainer"]
    > div[data-testid="stVerticalBlock"]
    > *:not(:has(.route-transition)) {
        transition: none;
    }
    body:has(.route-transition) [data-testid="stToolbar"] {
        transition: none;
    }
    body:has(.route-transition) [data-testid="stDataFrame"] {
        animation: none;
    }
}
</style>
<div class="route-transition" role="status" aria-label="Loading page"></div>
"""

st.set_page_config(
    page_title="Cyber IDS",
    page_icon=":material/shield:",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_client() -> APIClient:
    """Create a shared APIClient instance across reruns."""
    return APIClient()


@st.cache_data(ttl=5)
def check_api_health(_client: APIClient):
    """Cached short-lived health check for the sidebar status badge."""
    return _client.get_health()


client = get_client()

pages = [
    st.Page(lambda: dashboard.render(client), title="Threat overview", icon=":material/dashboard:", url_path="overview", default=True),
    st.Page(lambda: analyze.render(client), title="Analyze flows", icon=":material/analytics:", url_path="analyze"),
    st.Page(lambda: alert_details.render(client), title="Alert details", icon=":material/bug_report:", url_path="alerts"),
    st.Page(lambda: performance.render(client), title="Model performance", icon=":material/speed:", url_path="performance"),
    st.Page(lambda: live_monitor.render(client), title="Live monitor", icon=":material/sensors:", url_path="live"),
    st.Page(lambda: threat_intel.render(client), title="Threat intelligence", icon=":material/security:", url_path="intel"),
    st.Page(lambda: settings.render(client), title="Settings", icon=":material/settings:", url_path="settings"),
]

with st.sidebar:
    st.markdown("### :material/shield: Cyber IDS")
    st.caption("Hybrid ML + Rule Intrusion Detection")

page = st.navigation(pages, position="sidebar")

route_loader = None
route_load_started = 0.0
route_changed = st.session_state.get("_active_page") != page.title
if route_changed:
    st.session_state["_active_page"] = page.title
    route_load_started = time.perf_counter()

with st.sidebar:
    health, _ = check_api_health(client)
    if health and health.get("status") == "ok":
        st.badge("API connected", icon=":material/check_circle:", color="green")
        if health.get("model_loaded"):
            st.caption("Engine status: models loaded")
        else:
            st.caption("Engine status: models not loaded")
    else:
        st.badge("API offline", icon=":material/error:", color="red")
        st.caption("Start backend: `uvicorn api.main:app --reload`")

    if route_changed:
        route_loader = st.empty()
        route_loader.markdown(_ROUTE_LOADER, unsafe_allow_html=True)

st.title(page.title, icon=page.icon)
page.run()

if route_loader is not None:
    time.sleep(max(0.0, 0.3 - (time.perf_counter() - route_load_started)))
    route_loader.markdown(
        _ROUTE_LOADER.replace(
            'class="route-transition"',
            'class="route-transition route-transition--leaving"',
        ),
        unsafe_allow_html=True,
    )
    time.sleep(0.3)
    route_loader.empty()
