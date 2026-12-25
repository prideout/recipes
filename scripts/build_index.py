#!/usr/bin/env python3
"""Build the recipe index from the headings and tags in recipes/*.html."""

import argparse
import re
import unicodedata
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from urllib.parse import quote


ROOT = Path(__file__).resolve().parent.parent


class RecipeMarkup(HTMLParser):
    def __init__(self, source: str):
        super().__init__()
        self.metadata: dict[str, str] = {}
        self.heading: list[str] = []
        self.in_heading = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "h1":
            self.in_heading = True
        elif tag == "br" and self.in_heading:
            self.heading.append(" ")
        elif tag == "meta":
            attributes = dict(attrs)
            name = attributes.get("name")
            if name in ("recipe-tags", "recipe-index-title"):
                if name in self.metadata:
                    raise ValueError(f"duplicate {name} metadata")
                self.metadata[name] = attributes.get("content") or ""

    def handle_endtag(self, tag):
        if tag == "h1":
            self.in_heading = False

    def handle_data(self, data):
        if self.in_heading:
            self.heading.append(data)


@dataclass(frozen=True)
class Recipe:
    title: str
    href: str
    tags: tuple[str, ...]


def read_recipe(path: Path) -> Recipe:
    relative_path = path.relative_to(ROOT).as_posix()
    try:
        markup = RecipeMarkup(path.read_text(encoding="utf-8"))
        title = " ".join(markup.metadata.get("recipe-index-title", "".join(markup.heading)).split())
        if not title:
            raise ValueError("missing a title. Set the h1 or recipe-index-title")

        raw_tags = markup.metadata.get("recipe-tags", "").split(",")
        tags = tuple(sorted({" ".join(tag.casefold().split()) for tag in raw_tags if tag.strip()}))
        if not tags:
            raise ValueError("missing tags. Set recipe-tags in the document head")

        return Recipe(title, quote(relative_path), tags)
    except (OSError, ValueError) as error:
        raise ValueError(f"{relative_path}: {error}") from error


def sort_title(recipe: Recipe) -> tuple[str, str]:
    decomposed = unicodedata.normalize("NFKD", recipe.title.casefold())
    letters = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"[^\w]+", " ", letters).strip(), recipe.href


def recipe_link(recipe: Recipe) -> str:
    return (
        f'          <li data-tags="{escape(", ".join(recipe.tags))}">\n'
        f'            <a href="{escape(recipe.href)}">\n'
        f'              {escape(recipe.title)}\n'
        '            </a>\n'
        '          </li>'
    )


def build_index() -> str:
    template = Template((ROOT / "scripts/index.html.in").read_text(encoding="utf-8"))
    recipes = sorted((read_recipe(path) for path in (ROOT / "recipes").glob("*.html")), key=sort_title)
    return template.substitute(recipe_links="\n".join(recipe_link(recipe) for recipe in recipes))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the published index is out of date")
    args = parser.parse_args()
    output = ROOT / "index.html"

    try:
        generated = build_index()
        current = output.read_text(encoding="utf-8") if output.exists() else None
        if current == generated:
            print("index.html is up to date.")
        elif args.check:
            parser.exit(1, "index.html is out of date. Run python3 scripts/build_index.py.\n")
        else:
            with TemporaryDirectory(prefix=".build-index-", dir=output.parent) as directory:
                staged = Path(directory) / output.name
                staged.write_text(generated, encoding="utf-8")
                staged.replace(output)
            print("Updated index.html.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
