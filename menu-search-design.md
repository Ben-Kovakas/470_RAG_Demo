# Menu search demo design notes

Historical reference for the earlier prototype. The current demo is documented in the [README](README.md).

The demo shows a CSV-backed menu in a vertically scrolling tile grid. Users can search the same menu with lexical or semantic search and open a side-by-side comparison for two or three curated queries.

## Menu grid

**Frontend**

- Load the menu on page open and render one card per item in a responsive grid that scrolls vertically.
- Reuse the grid for search results. Order the cards by the rank returned for the selected search mode.
- Display the active mode's numerical score directly beneath every card during a search, using a label such as “Lexical score” or “Semantic score.” Before a search, show the menu in CSV order with no search score.

**Backend**

- Read and validate the menu CSV. Each row needs a stable item ID, a name, and a description. Include fields such as category or price if the cards will display them.
- Serve the parsed menu rows in CSV order for the initial grid. Use the same IDs in search responses so the frontend can pair scores and ranks with cards.
- Index searchable fields such as item name and description. Use the same menu data for both search modes and refresh both indexes when the CSV changes.

## Search bar and ranking

**Frontend**

- Place a search bar and a two-option mode selector above the grid. Label the options **Lexical** and **Semantic**.
- Send the query and selected mode when the user submits a search. If the user changes modes while a query is active, rerun that query and update the ordering and scores together. Clearing the query restores the initial grid.
- Render the backend's scores for the active query. The frontend sends the query and mode, and the backend computes and returns the numerical results.

**Backend**

- Lexical search ranks items by how well their terms match the query, using a scoring method such as BM25. Give items with no matching terms a lexical score of zero so they can still appear lower in the grid and comparison.
- Semantic search embeds each menu item and the submitted query with the same model, then ranks items by vector similarity. Precompute the menu embeddings when building the index.
- For this demo, score every menu item in the requested mode. Return its numeric score and a one-based rank. Use a stable tie-breaker, such as CSV order, so repeated searches give consistent ranks.
- Reciprocal Rank Fusion (RRF) is an option if the demo later needs a hybrid mode. It combines the lexical and semantic ranked lists. Keep the standalone semantic ranking available for the two-mode comparison.

## Curated keyword pop-up

**Frontend**

- After a search for one of the configured keywords, open a pop-up while keeping the selected mode's results in the grid. Let the user close the pop-up and return to those results.
- Display a small editable description box, prefilled with text written by the demo team. Keep edits for the current page session. Store the default text with the keyword configuration so the team can update it for future sessions.
- Show the lexical **before** rank and semantic **after** rank side by side for the same items. Include the item name and each mode's score so users can see which items moved and how far. Each rank is the item's position in the full ranking for that mode. Compare position changes across modes using ranks, since the scores come from different scoring methods.

**Backend**

- Configure two or three demo keywords that occur in the menu CSV. For each one, store the default description and the IDs of any items to highlight in the comparison.
- Match the submitted query against the configured keywords after trimming whitespace and ignoring case.
- For a matched keyword, score the same query in both modes and return the two scores and ranks matched by item ID. Include the highlighted items even when they rank low in one mode.

**Example**

For a menu with both **Shrimp Tacos** and **Garlic Prawns**, use **shrimp** as a demo keyword. If Garlic Prawns has no literal shrimp match, it may sit near the bottom of the lexical ranking and rise in the semantic ranking. The description box could say, “Garlic Prawns moves up because shrimp and prawns are closely related seafood terms.” Choose the remaining keywords and verify the rank movements once the menu CSV and search methods are in place.

## Proposed API contract

| Request | Frontend sends | Backend returns |
| --- | --- | --- |
| `GET /api/menu` | No search parameters | `items` in CSV order, each with `id`, `name`, `description`, and any additional card fields |
| `POST /api/search` | `query` and `mode` (`lexical` or `semantic`) | `query`, `mode`, and ranked `results`. Each result includes `item_id`, `score`, and `rank`. |
| Search for a curated keyword | Same search request | The normal search response plus a `comparison` with the default `description` and rows containing `item_id`, `lexical_score`, `lexical_rank`, `semantic_score`, and `semantic_rank`. |

Use the existing [frontend search form](../frontend/app.js), [Python API server](../backend/main.py), and [retrieval integration point](../backend/rag.py) as the starting points. Extend the current search route to provide the menu ranking fields.