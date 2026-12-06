import dash
from dash import callback, clientside_callback, dcc, html, Input, Output, State, page_container
import dash_mantine_components as dmc

from app import app
from components.layout import create_footer, create_header, create_mobile_nav, create_sidebar

app.layout = dmc.MantineProvider(
    html.Div(
        [
            dcc.Location(id="url", refresh=False),
            dcc.Store(id="analysis-store", storage_type="session"),
            dcc.Store(id="theme-store", storage_type="local", data="light"),
            dcc.Store(id="theme-applied"),
            dcc.Store(id="page-guard"),
            dcc.Store(
                id="valid-paths",
                data=sorted({page["path"] for page in dash.page_registry.values()}),
            ),
            html.A("İçeriğe atla", href="#main-content", className="fas-skip-link"),
            create_header(),
            html.Div(
                [
                    create_sidebar(),
                    html.Main(
                        html.Div(page_container, className="fas-page"),
                        id="main-content",
                        className="fas-main",
                    ),
                ],
                className="fas-shell",
            ),
            create_footer(),
            create_mobile_nav(),
        ],
        className="fas-app",
    ),
    id="mantine-provider",
)


@callback(
    Output("nav-drawer", "is_open"),
    Output("nav-toggle", "aria-expanded"),
    Input("nav-toggle", "n_clicks"),
    State("nav-drawer", "is_open"),
    prevent_initial_call=True,
)
def toggle_mobile_nav(n_clicks, is_open):
    new_state = not bool(is_open)
    return new_state, "true" if new_state else "false"


clientside_callback(
    """
    function(n_clicks, current) {
        if (!n_clicks) {
            return window.dash_clientside.no_update;
        }
        var next = current === 'dark' ? 'light' : 'dark';
        if (window.fasSetTheme) {
            window.fasSetTheme(next);
        }
        return next;
    }
    """,
    Output("theme-store", "data"),
    Input("theme-toggle", "n_clicks"),
    State("theme-store", "data"),
    prevent_initial_call=True,
)

clientside_callback(
    """
    function(pathname, validPaths) {
        if (!pathname || !validPaths) {
            return window.dash_clientside.no_update;
        }
        if (validPaths.indexOf(pathname) === -1) {
            window.location.assign('/404');
            return pathname;
        }
        return pathname;
    }
    """,
    Output("page-guard", "data"),
    Input("url", "pathname"),
    State("valid-paths", "data"),
)

clientside_callback(
    """
    function(theme) {
        if (!theme) {
            theme = document.documentElement.getAttribute('data-bs-theme') || 'light';
        }
        if (window.fasSetTheme) {
            window.fasSetTheme(theme);
        }
        var label = document.getElementById('theme-label');
        var icon = document.getElementById('theme-icon');
        var button = document.getElementById('theme-toggle');
        if (label) {
            label.textContent = theme === 'dark' ? 'Aydınlık' : 'Karanlık';
        }
        if (icon) {
            icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon-stars';
        }
        if (button) {
            button.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
            button.setAttribute(
                'aria-label',
                theme === 'dark' ? 'Aydınlık görünüme geç' : 'Karanlık görünüme geç'
            );
        }
        return theme;
    }
    """,
    Output("theme-applied", "data"),
    Input("theme-store", "data"),
)


if __name__ == "__main__":
    import os

    debug = os.getenv("DASH_DEBUG", "0") == "1"
    app.run(debug=debug, port=8050)
