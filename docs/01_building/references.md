# References

External links consulted during research, design, and implementation. A reference here does
not imply adoption.

<!-- Add links below -->

## Data layer
- [SQLite](https://www.sqlite.org/). Single-file database chosen as the source of truth ([ADR-001](decisions.md)).

## Processing layer
- [Python](https://www.python.org/). Processing/scripting language.
- [uv](https://docs.astral.sh/uv/). Dependency and virtualenv management, pinned to Python 3.12 ([ADR-008](decisions.md)). [ruff](https://docs.astral.sh/ruff/) and [mypy](https://mypy-lang.org/) run over the package.
- [spaCy](https://spacy.io/). NER for the names pass, on the French [`fr_core_news_lg`](https://spacy.io/models/fr) model per [ADR-007](decisions.md). All four entity labels are collected, since the label is too unstable to route on ([ADR-021](decisions.md)).
- [Ollama](https://ollama.com/). The local inference server the theme and emotion classifier calls. One endpoint on localhost, so swapping the model is a one-line change.
- [Qwen 2.5 7B](https://qwenlm.github.io/blog/qwen2.5/). The model behind that endpoint, chosen for French comprehension against a closed tag list, and small enough to run CPU-only.
- [Hugging Face Transformers](https://huggingface.co/docs/transformers). Considered for theme and emotion classification and not adopted: a fine-tuned classifier needs labeled entries that do not exist, and the generative route already returns multi-label French output with an intensity and a citation.

## Curation app
- [React](https://react.dev/) + [TipTap](https://tiptap.dev/). Editor frontend ([ADR-006](decisions.md)).
- [FastAPI](https://fastapi.tiangolo.com/). Thin local backend over `life.db`.
- [Leaflet](https://leafletjs.com/) / [MapLibre](https://maplibre.org/). Candidate libs for the **map module** (location tagging + the map cartography). Geocoding (place search → lat/lng) is an implementation-time choice; prefer something that can run offline / self-hosted to keep with the local-first principle.

## Publication layer
- [Adobe InDesign](https://www.adobe.com/products/indesign.html). Print layout / render engine.
- [Affinity Publisher](https://affinity.serif.com/publisher/). Alternative layout / render engine.

## Editorial inspiration
- *Twilight* (book interior). Inspiration for the minimalist monthly separator pages (see [product.md](../00_briefing/product.md)).

## Backup targets
- [Google Drive](https://drive.google.com/), [Dropbox](https://www.dropbox.com/), [iCloud](https://www.icloud.com/). Candidate cloud copies for the 3-2-1 rule ([ADR-004](decisions.md)).
