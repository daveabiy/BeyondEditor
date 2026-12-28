# Thesis map | Design proposal

**Start at the scale of the entire thesis.** A writer should see what the thesis claims, which chapters develop each idea and what would change if an assumption failed. The abstract is an entry point. Its summary alone cannot establish a claim.

## Try the current example

Open [argument-map-example.html](argument-map-example.html) locally. Switch perspectives, inspect sources and export the example JSON. It is an offline design study with 13 nodes and 16 directed links. It covers one argument and has no live editor connection. The embedded JSON script with id graph records its own source revision. Check it before comparing quotes to a newer checkout.

```mermaid
flowchart LR
  A["Equal spacing and weights"] -->|assumed by| M["Three-point mean"]
  D["Observations 0, 2, 7, 3, 0"] -->|input| M
  M --> R["Sample 3 becomes 4"]
  R -->|shown in| T["Table and figure"]
  R -->|supports| C["Peak fell from 7 to 4"]
  C -.->|insufficient alone| I["Accuracy improved?"]
  L["No ground truth or noise model"] -->|qualifies| I
```

## Walkthrough: follow one claim across chapters

**Opening view (standalone prototype):** the [clickable walkthrough](argument-map-example.html) shows all four inputs of the [demo root](../demo/main.tex#L22) together. Conclusion is selected. Introduction and References remain visible even though neither supplies an excerpt on this path.

| 1. Introduction | 2. Body | 3. Conclusion | 4. References |
| --- | --- | --- | --- |
| Orientation | Observations, calculation, table, figure | **Selected: the observed peak fell from 7 to 4** | Background reading, not another measurement |

1. **Start at the claim.** Open the [conclusion](../demo/ch3_Conclusion/main.tex#L9). Keep its qualifier, *observed*, visible. In the standalone example select **The peak falls from 7 to 4**, not **A lower peak suggests better accuracy**. These are different claims.
2. **Trace backward: what supports it?** Follow the incoming `calculation supports peak` link to the [three-point mean in the Body](../demo/ch2_Body/main.tex#L86). The observations are $(0,2,7,3,0)$; only interior samples have two neighbors. At sample 3 the raw value is 7 and the smoothed value is $(2+7+3)/3=4$. The other two interior means are $3$ and $10/3$, both below 4. No smoothed value is assigned to either endpoint.
3. **Follow forward: where is it reported?** Return along `calculation supports peak`. From the peak, open the [table](../demo/ch2_Body/main.tex#L103) and inspect the raw and smoothed values. Then open the [figure caption](../demo/ch2_Body/main.tex#L132): its bar heights come from that table. Following `figure references table` takes the reader back to the same values. **One observation sequence, one calculation, two displays; no independent confirmation.**
4. **Return to the conclusion: what remains unknown?** The author already [identifies the missing reference](../demo/ch3_Conclusion/main.tex#L6). A smaller peak could be closer to the true signal or farther from it. Neither the table, its plot, nor the smoothing citation decides which. The question to take forward is: *What independent reference would let us compare accuracy before and after smoothing?*

Walkthrough acceptance: the writer can point to the calculation, trace the figure back to its table, and explain why the narrower claim holds without endorsing the stronger one. From Conclusion, follow **restates** to the Body result, then **supports** backward to its calculation. **Open passage preview** shows the stored excerpt; **Back to map** restores the selected node and keyboard focus. **Return to conclusion** returns to the narrower claim. The preview does not open or modify an editor, resolve current manuscript anchors, or index unrepresented text.

## First screen and navigation

1. Show all chapters under the selected root, a short author-editable thesis statement, counts and coverage. Include disconnected chapters. Report missing includes and unclassified text. Start with a stable chapter layout and aggregate cross-chapter links.
2. Select a chapter to reveal sections and claims. Switch to an argument view with foundations (definitions, citations, theories, formulas, assumptions), methods and contributions, results, interpretations and limitations. Let one statement serve multiple roles.
3. Select a claim to highlight its sources and downstream dependents. Explain each link with a verb, origin, status and quoted source. Make proposed links reviewable. Offer a keyboard-accessible list, search and a reduced-motion view.
4. Choose **Open passage** to resolve the current source, protect unsaved edits and jump to the exact block. **Back to map** restores viewport, filters, selection and perspective. Ambiguous or stale targets require review.

## Data and cost

Start with local, versioned JSON. The fixture has schema_version, fixture, root, revision, coverage, nodes and edges. Each node has id, kind, label and source with file, lines, quote and sha256. Each edge has id, subject, relation, object and status. Preserve the fixture's explicit, illustrative and proposed distinctions. For production add project identity, algorithm version, file fingerprints, occurrence anchors, evidence references, author decisions and stale flags. Keep the private cache outside the manuscript. Store reviewed decisions separately so rebuilding a cache cannot erase them.

Build on demand at project introduction. Traverse reachable files once, track repeated inclusion contexts and cycles, and reuse unchanged indexes. Refresh affected links when a file, definition or reference changes. Reattach only unambiguous matches. Invalidate by project and root. Keep an option to rebuild or delete generated data.

The existing percentage measures vocabulary overlap with a citation bonus. It uses IDF-weighted Jaccard, up to 0.15 extra for shared target citations, caps at 0.99 and returns up to eight hits above a minimum score of 0.08. The bonus can make scores directional. Display similarity separately from logical support. For scale, use inverted term and citation indexes, bounded candidates and deduplicated chapter links. Avoid a full scan per paragraph, continuous layout simulation and background model calls.

For AI questions, start with the thesis outline, selected claim, relevant evidence and strongest qualification. Deduplicate quotations, preserve source IDs, indicate omissions and preview exactly what would be sent. Keep generation optional. Measure actual billed tokens when available and compare question quality with existing review on the same passages. A compact graph can omit critical context.

## Suggested delivery order

1. Extend the standalone example to cover demo/main.tex and all four inputs. Demonstrate a cross-chapter round trip and an isolated chapter. Review the design with the writer.
2. Implement a read-only local index and test deterministic rebuilds, partial coverage, project switches, repeated text and stale targets.
3. Connect the map to editor navigation and test draft safety, browser and native parity, keyboard access and large projects.
4. Add author corrections and optional budgeted questions. Document relation meanings, deletion, privacy, screenshots, limitations and measured costs.

Decide with the writer whether the first overview should use an author-provided thesis statement or an extract from the abstract. Keep inferred summaries clearly labeled.
