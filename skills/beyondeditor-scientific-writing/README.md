# Preview a scientific-writing request

Select a passage and open **AI Review → Scientific writing skill**. Choose a
task and select **Preview local request**. Check the context and estimated
size before choosing **Run skill**, which can send the request to your provider.

| Goal | Registry ID |
| --- | --- |
| Plan the next step | `plan` |
| Check sources and citations | `evidence` |
| Question a scientific claim | `review` |
| Explain an argument | `explain` |
| Revise wording | `edit` |
| Review a figure or table | `visual` |
| Prepare an abstract or presentation | `communicate` |

Research integrity applies across all seven tasks. It has no separate provider
action. Review suggested changes yourself before editing the manuscript.

For routing rules and aliases, see the [runtime registry](../../beyondeditor/scientific_skills.py)
and [skill instructions](SKILL.md). The original implementation uses BeyondEditor-owned
rules and synthetic or authorized demo fixtures.
