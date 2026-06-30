from html.parser import HTMLParser


class AnchorLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        if tag.lower() != "a":
            return

        for name, value in attrs:
            if name.lower() == "href" and value:
                self.links.append(value)
                return


def extract_anchor_links(html: str) -> list[str]:
    parser = AnchorLinkParser()
    parser.feed(html)
    return parser.links
