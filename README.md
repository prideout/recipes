# Philip’s Recipes

Each recipe is an HTML file in `recipes/`. To add or update a recipe, edit its HTML and give it a comma-separated tag list in the `<head>`.

```html
<meta name="recipe-tags" content="beef, braise, meat, stovetop">
```

The index uses the recipe’s `<h1>` as its link text. To distinguish two versions with the same heading, set `recipe-index-title` in the same way. The search box matches recipe names and tags as you type. An exact tag such as `meat` shows recipes assigned that tag.

After adding, editing, or removing a recipe, regenerate the index from the repository root.

```sh
python3 scripts/build_index.py
```

Include the regenerated `index.html` with your recipe changes. Run `python3 scripts/build_index.py --check` to verify that the index is current. The generator uses Python’s standard library, and the published pages work on GitHub Pages with client-side search.
