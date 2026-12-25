"""An MCP server, so an AI assistant can ask the same question: site-clearance-mcp"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, tool

server = MCPServer(
    "site-clearance-check-england",
    version=__version__,
    instructions="Whether a site in England lost its green cover for good since 2020, in which season and between which dates, from satellite images in squares of 10 metres. Ask the user for the outline of the site. Never make one up. "
    "Give the answer in the words of 'says', with every warning, and with 'how_good' and 'note'. It is a loss of green cover, not proof that anyone cleared the site: never name or blame a person or firm, and never call it an offence, a breach or unlawful. "
    "'cannot tell' means exactly that, not 'no'. The answer says nothing about the type or condition of the habitat.",
)


@server.tool()
def check_site(site: str, hectares: float | None = None, application_date: str | None = None) -> dict:
    """Did this site lose its green cover, when, and how much of it? ``site`` is the outline as GeoJSON or WKT text or the path of a GeoJSON or KML file. It can also be a middle point ("51.20, -0.10", "easting, northing" or a full
    postcode) with ``hectares``, which looks at a square and not at the real site. ``application_date`` such as 2025-03-31 is optional. Takes one to three minutes, because it reads images from the internet."""
    try:
        return tool.check(site, hectares, application_date)
    except (tool.CannotAnswer, tool.NoAnswer, ConnectionError) as e:
        raise ToolError(str(e)) from e


def main():
    server.run()


if __name__ == "__main__":
    main()
