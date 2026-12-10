# Local Apps page data

The Wayback snapshot preserved the page templates and JavaScript, but not the
`applications.json` or `applicationcategories.json` files requested by that
JavaScript. These files are a curated desktop-app catalogue, not recovered
2016 catalogue data or an objective popularity ranking.

The inferred format is a top-level `objects` array. Each application has an
`id`, `name`, `logo`, `summary`, `package`, `category`, `sources`, and
`pub_date`. The archived JavaScript treated `category` as a URL and extracted
the category ID from slash-separated segment 5 (index 4). Categories have an
`id`, `name`, and `slug`.

The local page reads both files on the host and embeds the JSON into its HTML,
so it makes no network requests. Source metadata is displayed read-only; it
cannot add package repositories or keys.

The catalogue currently contains 140 apps across Graphics, Multimedia,
Internet, Office, Utilities, Development, Games, Education, and System. The
Development category includes 25 IDEs and programming tools. App names,
summaries, and 138 icons were selected from the Ubuntu AppStream metadata and
64x64 icon cache available while preparing this catalogue.

The Visual Studio Code icon is bundled from the installed Microsoft `code`
package. Thunderbird is retained from the starter list with the official icon
from Mozilla's `releases-comm-central` repository
(`mail/branding/thunderbird/default64.png`). Mozilla's branding files are
under MPL-2.0; Mozilla retains all trademark rights. Attribution and license
texts for Thunderbird are included beside its icon.

PhpStorm is not listed because there is no apt package in the configured
sources, and this Apps page installs apt packages only. All icons are bundled
under `icons/`, so the page does not need an icon theme or a network connection.
